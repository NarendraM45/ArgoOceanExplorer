from uuid import uuid4
import pandas as pd
import math
import chromadb
from chromadb.utils.embedding_functions import SentenceTransformerEmbeddingFunction
import time
import re
from datetime import datetime, date, timedelta
from dateutil.relativedelta import relativedelta
import json
import psycopg2
import os

cords_long = [-180, -90,-45, 0,45, 90, 180]
cords_lat=[-90,0,90]
DEPTH_MIN=0
DEPTH_MAX=2000
# Columns to keep

fetch_up_to_today = False

# Chroma settings
DB_NAME = "argo_db"
DB_FOLDER = "chroma_db"
DB_PATH = os.path.join(os.getcwd(), DB_FOLDER)
BATCH_SIZE = 4000

# --- Chroma embedding function ---
default_ef = SentenceTransformerEmbeddingFunction(
    model_name="all-MiniLM-L6-v2", 
    device="cpu" 
)
def _safe_fmt(val, fmt="{:.4f}"):
    """Try to format numeric values, fall back to str() if not numeric."""
    try:
        if val is None or (isinstance(val, float) and math.isnan(val)):
            raise ValueError
        return fmt.format(float(val))
    except Exception:
        return str(val)

def create_text_from_row(row):
    """
    Produce a concise, readable text summary from a DB row (Series or dict).
    - Normalizes column names to lowercase.
    - Safely formats numerical fields (lat/lon/pres/temp/psal).
    - Returns a fallback "Argo data point" when nothing useful is present.
    """
    try:
        # Normalize to dict with lowercase keys
        if hasattr(row, "to_dict"):
            r = {k.lower(): v for k, v in row.to_dict().items()}
        elif isinstance(row, dict):
            r = {k.lower(): v for k, v in row.items()}
        else:
            # Best-effort conversion
            r = {k.lower(): v for k, v in dict(row).items()}

        parts = []

        # platform / cycle
        if r.get("platform_number") is not None and not pd.isna(r.get("platform_number")):
            try:
                parts.append(f"Platform {int(r['platform_number'])}")
            except Exception:
                parts.append(f"Platform {r['platform_number']}")

        if r.get("cycle_number") is not None and not pd.isna(r.get("cycle_number")):
            try:
                parts.append(f"cycle {int(r['cycle_number'])}")
            except Exception:
                parts.append(f"cycle {r['cycle_number']}")

        # time
        if r.get("time") is not None and not pd.isna(r.get("time")):
            try:
                t = pd.to_datetime(r["time"])
                parts.append(f"on {t.strftime('%Y-%m-%d %H:%M')}")
            except Exception:
                parts.append(f"on {str(r['time'])}")

        # lat / lon
        if r.get("latitude") is not None and not pd.isna(r.get("latitude")):
            parts.append(f"lat {_safe_fmt(r['latitude'], '{:.4f}')}")
        if r.get("longitude") is not None and not pd.isna(r.get("longitude")):
            parts.append(f"lon {_safe_fmt(r['longitude'], '{:.4f}')}")

        # pressure / temperature / salinity
        if r.get("pres") is not None and not pd.isna(r.get("pres")):
            parts.append(f"pressure {_safe_fmt(r['pres'], '{:.2f}')} dbar")
        if r.get("temp") is not None and not pd.isna(r.get("temp")):
            parts.append(f"temperature {_safe_fmt(r['temp'], '{:.3f}')} °C")
        if r.get("psal") is not None and not pd.isna(r.get("psal")):
            parts.append(f"salinity {_safe_fmt(r['psal'], '{:.4f}')} PSU")

        # data_mode and QC fields as raw strings (safe)
        for fld in ("data_mode", "psal_qc", "temp_qc", "pres_qc"):
            if fld in r and r.get(fld) is not None and not pd.isna(r.get(fld)):
                parts.append(f"{fld} {str(r[fld])}")

        return " ".join(parts) if parts else "Argo data point"

    except Exception as e:
        # Fallback (avoid crashing ingestion); still return a reasonable summary
        try:
            # last-resort: try to return platform/time if available
            if hasattr(row, "get"):
                pf = row.get("platform_number") or row.get("PLATFORM_NUMBER") or row.get("platform")
                tm = row.get("time") or row.get("TIME")
                if pf or tm:
                    return f"Platform {pf} on {tm}"
        except Exception:
            pass
        return "Argo data point"


_MAX_META_STR_LEN = 10000  # truncate very long metadata strings

def _sanitize_metadata(meta: dict) -> dict:
    """
    Ensure all metadata values are primitives (str, int, float, bool).
    - Converts datetimes to ISO strings.
    - Converts lists/dicts to compact JSON strings (truncated if too long).
    - Keeps numeric/str/bool as-is.
    """
    safe = {}
    for k, v in (meta or {}).items():
        try:
            # keep primitives
            if isinstance(v, (str, int, float, bool)):
                safe[k] = v
                continue

            # pandas NaT or NaN -> skip
            if v is None or (isinstance(v, float) and pd.isna(v)):
                continue

            # datetimes -> ISO string
            if hasattr(v, "isoformat"):
                try:
                    safe[k] = v.isoformat()
                    continue
                except Exception:
                    pass

            # pandas Timestamp -> iso
            try:
                if isinstance(v, pd.Timestamp):
                    safe[k] = v.isoformat()
                    continue
            except Exception:
                pass

            # lists -> JSON string (but truncate if large)
            if isinstance(v, (list, tuple, set)):
                try:
                    js = json.dumps(list(v))
                except Exception:
                    js = str(list(v))
                if len(js) > _MAX_META_STR_LEN:
                    js = js[:_MAX_META_STR_LEN] + "..."
                safe[k] = js
                continue

            # dict -> JSON string (truncate if large)
            if isinstance(v, dict):
                try:
                    js = json.dumps(v)
                except Exception:
                    js = str(v)
                if len(js) > _MAX_META_STR_LEN:
                    js = js[:_MAX_META_STR_LEN] + "..."
                safe[k] = js
                continue

            # fallback: stringify (and truncate)
            s = str(v)
            if len(s) > _MAX_META_STR_LEN:
                s = s[:_MAX_META_STR_LEN] + "..."
            safe[k] = s

        except Exception:
            # if all else fails, stringify and continue
            try:
                s = str(v)
                if len(s) > _MAX_META_STR_LEN:
                    s = s[:_MAX_META_STR_LEN] + "..."
                safe[k] = s
            except Exception:
                # skip un-serializable value
                continue

    return safe


def _get_best_value(row: dict, keys: list):
    """Helper to find the first non-null value from a list of possible keys."""
    # Normalize row keys to lower case for comparison
    row_lower = {k.lower(): v for k, v in row.items()}
    
    for k in keys:
        if k.lower() in row_lower:
            val = row_lower[k.lower()]
            if val is not None and not pd.isna(val):
                return val
    return None

def make_metadata_from_row(row):
    """
    Build a JSON-safe metadata dict.
    Updated for your specific schema (handling double precision cycle_number).
    """
    try:
        # Convert row to dict
        if hasattr(row, "to_dict"):
            r = {k.lower(): v for k, v in row.to_dict().items()}
        elif isinstance(row, dict):
            r = {k.lower(): v for k, v in row.items()}
        else:
            r = {k.lower(): v for k, v in dict(row).items()}

        meta = {}
        for k, v in r.items():
            safe_v = _make_json_safe(v)
            if safe_v is None:
                continue
            
            # Numeric coercions
            if k in ("latitude", "longitude", "pres", "temp", "psal"):
                try: meta[k] = float(safe_v); continue
                except: pass
            
            # ID coercions (Handle the double precision cycle_number here)
            if k in ("platform_number", "platform", "cycle_number", "cycle", "id"):
                try: 
                    # Convert to float first to handle 123.0, then int
                    meta[k] = int(float(safe_v))
                except: 
                    meta[k] = str(safe_v)
                continue

            meta[k] = safe_v

        # Date handling
        # Date handling — store both ISO string and numeric epoch (seconds)
        if "time" in meta:
            try:
                dt = pd.to_datetime(meta["time"])
                # readable day string
                meta["date_iso"] = dt.date().isoformat()
                # numeric epoch seconds (int) for numeric comparisons in Chroma
                # (use seconds; change to milliseconds if you prefer)
                meta["date"] = int(dt.timestamp())
            except Exception:
                pass

                
        return meta

    except Exception:
        return {}

def _flush_profile_group_to_chroma(col, rows_for_profile, db_name, table_name):
    """
    Profile-level upsert into Chroma.
    """
    if not rows_for_profile:
        return

    # Normalize rows to list of dicts
    if hasattr(rows_for_profile, "to_dict") and not isinstance(rows_for_profile, list):
        rows_list = rows_for_profile.to_dict(orient="records")
    else:
        rows_list = rows_for_profile if isinstance(rows_for_profile, list) else list(rows_for_profile)

    if not rows_list:
        return

    first = rows_list[0]
    last = rows_list[-1]

    # --- 1. Robustly Identify Platform & Cycle ---
    # Look specifically for your column names
    platform_val = _get_best_value(first, ["platform_number", "platform"])
    cycle_val = _get_best_value(first, ["cycle_number", "cycle"])

    # Convert to clean strings for ID generation
    # Handle the case where cycle_number is 12.0 (float) -> "12"
    try:
        pf_str = str(int(float(platform_val)))
    except (ValueError, TypeError):
        pf_str = str(platform_val) if platform_val is not None else "unk"

    try:
        cy_str = str(int(float(cycle_val)))
    except (ValueError, TypeError):
        cy_str = str(cycle_val) if cycle_val is not None else "unk"

    # --- 2. Build Summary Text ---
    try:
        summary = create_text_from_row(first)
    except Exception:
        summary = "Argo profile"

    try:
        tmin = pd.to_datetime(first.get("time") if isinstance(first, dict) else first["time"])
        tmax = pd.to_datetime(last.get("time") if isinstance(last, dict) else last["time"])
        summary += f" — profile {tmin.date().isoformat()} to {tmax.date().isoformat()} ({len(rows_list)} points)"
        date_iso = tmin.date().isoformat()
    except Exception:
        date_iso = None
        summary += f" — {len(rows_list)} points"

    # --- 3. Build Metadata ---
    try:
        base_meta = make_metadata_from_row(first)
    except Exception:
        base_meta = {}

    meta = dict(base_meta or {})
    
    # Force the identified platform/cycle into metadata as proper integers
    if platform_val is not None:
        try: meta["platform_number"] = int(float(platform_val))
        except: meta["platform_number"] = platform_val
            
    if cycle_val is not None:
        try: meta["cycle_number"] = int(float(cycle_val))
        except: meta["cycle_number"] = cycle_val
        
    meta["db_name"] = db_name
    meta["table"] = table_name
    meta["profile_count"] = len(rows_list)

    # Lat/Lon Means
    try:
        lat_vals = [r.get("latitude") for r in rows_list if r.get("latitude") is not None]
        lon_vals = [r.get("longitude") for r in rows_list if r.get("longitude") is not None]
        if lat_vals: meta["latitude"] = float(pd.to_numeric(lat_vals).mean())
        if lon_vals: meta["longitude"] = float(pd.to_numeric(lon_vals).mean())
    except: pass
    
    if "date" not in meta:
        if date_iso:
            # derive epoch from date_iso
            meta["date"] = int(pd.to_datetime(date_iso).timestamp())

    # Handle Row IDs
    row_ids = []
    for r in rows_list:
        rid = r.get("id") or r.get("ID")
        if rid: row_ids.append(rid)
        
    # Add ID range to metadata if numeric
    if row_ids and isinstance(row_ids[0], (int, float)):
         meta["row_id_min"] = int(min(row_ids))
         meta["row_id_max"] = int(max(row_ids))

    safe_meta = _sanitize_metadata(meta)

    # --- 4. Generate Stable Doc ID ---
    # doc_id example: 5906970_243_2025-01-21_a1b2c3d4
    doc_id = f"{pf_str}_{cy_str}_{safe_meta.get('date', 'nodate')}_{uuid4().hex[:8]}"

    # --- 5. Upsert ---
    try:
        if hasattr(col, "upsert"):
            col.upsert(documents=[summary], metadatas=[safe_meta], ids=[doc_id])
        else:
            col.add(documents=[summary], metadatas=[safe_meta], ids=[doc_id])
        print(f"  Upserted profile doc: {doc_id} (rows: {len(rows_list)})")
    except Exception as e:
        print(f"Error upserting profile doc {doc_id}: {e}")



def initialize_chroma(db_path: str, collection_name: str, start_date, batch_size: int = BATCH_SIZE):
    print("started initialization")
    chroma_client = chromadb.PersistentClient(path=db_path)
    try:    
        col = chroma_client.get_or_create_collection(name=collection_name, embedding_function=default_ef)
    except Exception:
        try:
            col = chroma_client.get_collection(name=collection_name)
        except Exception:
            col = chroma_client.create_collection(name=collection_name, embedding_function=default_ef)

    try:
        count = col.count()
    except Exception:
        try:
            peek = col.peek()
            count = len(peek["ids"]) if peek and "ids" in peek else 0
        except Exception:
            count = 0

    if count > 0:
        print(f"Chroma collection '{collection_name}' already has {count} items")
        return col

    # iterate your monthly DBs exactly as before
    for k in range(1, 13):
        dbname = f"floatdata{k}"
        try:
            conn = psycopg2.connect(
                dbname=dbname,
                user="postgres",
                password="password",
                host="localhost",
                port="5432",
                connect_timeout=5
            )
        except Exception as e:
            print(f"[initialize] cannot connect to {dbname}: {e}")
            continue

        try:
            cur = conn.cursor()
            for i in range(len(cords_long) - 1):
                for j in range(len(cords_lat) - 1):
                    table = f"float_data_lat{j+1}_long{i+1}"
                    try:
                        cur.execute(f"SELECT * FROM {table}")
                        rows = cur.fetchall()
                        if not rows:
                            continue
                        df = pd.DataFrame(rows, columns=[d[0] for d in cur.description])

                        # --- group-by profile (platform+cycle) and flush profile-level docs ---
                        df.columns = [c.lower() for c in df.columns]

                        if "time" in df.columns:
                            try:
                                df["time"] = pd.to_datetime(df["time"])
                                df = df.sort_values("time")
                            except Exception:
                                pass

                        group_cols = []
                        if "platform_number" in df.columns:
                            group_cols.append("platform_number")
                        elif "platform" in df.columns:
                            group_cols.append("platform")

                        if "cycle_number" in df.columns:
                            group_cols.append("cycle_number")
                        elif "cycle" in df.columns and "cycle" not in group_cols:
                            group_cols.append("cycle")

                        if group_cols:
                            for _, grp_df in df.groupby(group_cols):
                                rows_list = grp_df.to_dict(orient="records")
                                _flush_profile_group_to_chroma(col, rows_list, db_name=dbname, table_name=table)
                        else:
                            rows_list = df.to_dict(orient="records")
                            _flush_profile_group_to_chroma(col, rows_list, db_name=dbname, table_name=table)
                        # --- end group-by flush ---

                    except Exception as e_table:
                        print(f"[initialize] table error {table} ({dbname}): {e_table}")
                        continue
            cur.close()
        finally:
            conn.close()

    print("Seeding complete.")
    return col


def update_chroma_with_new_data(start, fetch_date,db):
    # compute month index exactly as you had it
    ref = date(2025, 1, 1)
    delta = relativedelta(start, ref)
    y_delta = delta.years
    month = delta.months + (y_delta * 12) + 1
    print(month)

    dbname = f"floatdata{month}"
    try:
        conn = psycopg2.connect(
            dbname=dbname,
            user="postgres",
            password="password",
            host="localhost",
            port="5432",
            connect_timeout=5
        )
    except Exception as e:
        print(f"[update] cannot connect to {dbname}: {e}")
        return

    if db is None:
        print("ChromaDB not initialized, skipping update")
        conn.close()
        return

    start_dt = pd.to_datetime(start)

    try:
        cur = conn.cursor()
        all_dfs = []
        all_columns = None

        for i in range(len(cords_long) - 1):
            for j in range(len(cords_lat) - 1):
                table = f"float_data_lat{j+1}_long{i+1}"
                try:
                    cur.execute(
                        f"SELECT * FROM {table} WHERE time::timestamp >= %s::timestamp",
                        (start_dt,)
                    )
                    rows = cur.fetchall()
                    if not rows:
                        continue
                    if all_columns is None:
                        all_columns = [d[0] for d in cur.description]
                    temp_df = pd.DataFrame(rows, columns=all_columns)
                    temp_df["DATE"] = pd.to_datetime(temp_df["time"])
                    all_dfs.append((table, temp_df))
                except Exception as e:
                    print(f"[update] table error {table} ({dbname}): {e}")
                    continue

        if not all_dfs:
            print(f"No new rows found for date {fetch_date.isoformat()}")
            cur.close()
            conn.close()
            return

        # Process each table's df and group-by profile, flush profile-level docs
        total_new = 0
        for table, df in all_dfs:
            # filter strictly greater than start (you already did DATE column conversion)
            df = df[df["DATE"] > start_dt]
            if df.empty:
                continue
            total_new += len(df)

            df.columns = [c.lower() for c in df.columns]
            if "time" in df.columns:
                try:
                    df["time"] = pd.to_datetime(df["time"])
                    df = df.sort_values("time")
                except Exception:
                    pass

            group_cols = []
            if "platform_number" in df.columns:
                group_cols.append("platform_number")
            elif "platform" in df.columns:
                group_cols.append("platform")

            if "cycle_number" in df.columns:
                group_cols.append("cycle_number")
            elif "cycle" in df.columns and "cycle" not in group_cols:
                group_cols.append("cycle")

            if group_cols:
                for _, grp_df in df.groupby(group_cols):
                    rows_list = grp_df.to_dict(orient="records")
                    _flush_profile_group_to_chroma(db, rows_list, db_name=dbname, table_name=table)
            else:
                rows_list = df.to_dict(orient="records")
                _flush_profile_group_to_chroma(db, rows_list, db_name=dbname, table_name=table)

        if total_new == 0:
            print(f"No new rows found for date {fetch_date.isoformat()}")
        else:
            print(f"Successfully updated ChromaDB with {total_new} new rows (grouped into profiles)")

        cur.close()
    finally:
        conn.close()
