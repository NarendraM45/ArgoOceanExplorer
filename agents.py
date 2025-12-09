import re
import json
import ast
import traceback
from datetime import datetime, date, timedelta
from dateutil.relativedelta import relativedelta
import psycopg2
from datetime import datetime, date ,timedelta
from typing import Optional, List, Dict, Any
from fastapi import HTTPException
import calendar
from zoneinfo import ZoneInfo
import math
import pandas as pd
import pyarrow as pa
import ollama
import logging
# The code checks "if _dateutil_parser:", so we import it conditionally 
# or set it to None if the library isn't installed.

try:
    from dateutil import parser as _dateutil_parser
except ImportError:
    _dateutil_parser = None

cords_long = [-180, -90,-45, 0,45, 90, 180]
cords_lat=[-90,0,90]
DEPTH_MIN=0
DEPTH_MAX=2000
model = "qwen2.5:1.5B"
min_long: float = -180
max_long: float = 180
min_lat: float = -90
max_lat: float = 90
min_depth: float = 0
max_depth: float = 2000
start_date: datetime = datetime(2025, 1, 1)
end_date: datetime = datetime.now()


def _extract_location_filter_structured(query: str):
    """Extract location filters from query and return structured ranges."""
    query_lower = query.lower()
    
    # Initialize with no bounds
    lat_range = (-90, 90)  # Default full range
    lon_range = (-180, 180)  # Default full range
    
    found_filter = False
    
    # --- Region-based filters ---

    # Global/Major Oceans
    if "equator" in query_lower or "equatorial" in query_lower:
        lat_range = (-5, 5)
        found_filter = True
    
    if "atlantic" in query_lower:
        lon_range = (-70, 20)
        found_filter = True
    
    if "pacific" in query_lower:
        if "north" in query_lower:
            lat_range = (0, 90)
            lon_range = (120, 240)  # Pacific spans the anti-meridian
        elif "south" in query_lower:
            lat_range = (-90, 0)
            lon_range = (120, 240)
        else:
            lon_range = (120, 240)
        found_filter = True
    
    if "indian ocean" in query_lower:
        lat_range = (-60, 30)
        lon_range = (20, 120)
        found_filter = True

    # --- Seas near India ---
    
    # Arabian Sea (Western side of India)
    if "arabian sea" in query_lower:
        lat_range = (8, 25)   # Expanded slightly south to cover full basin
        lon_range = (50, 77)  # bounded by Somali coast and India West Coast
        found_filter = True

    # Bay of Bengal (Eastern side of India)
    if "bay of bengal" in query_lower or "bengal" in query_lower:
        lat_range = (5, 23)   # From Sri Lanka up to Bangladesh/West Bengal
        lon_range = (80, 95)  # From India East Coast to Andaman/Myanmar
        found_filter = True

    # Andaman Sea (Southeast of Bay of Bengal)
    if "andaman" in query_lower:
        lat_range = (6, 15)
        lon_range = (92, 98)
        found_filter = True

    # Laccadive Sea (Lakshadweep Sea - Southwest India)
    if "lakshadweep" in query_lower or "laccadive" in query_lower:
        lat_range = (8, 14)
        lon_range = (71, 77)
        found_filter = True
    
    # --- Hemisphere filters ---
    if "northern hemisphere" in query_lower or "north of" in query_lower:
        lat_range = (0, 90)
        found_filter = True
    
    if "southern hemisphere" in query_lower or "south of" in query_lower:
        lat_range = (-90, 0)
        found_filter = True
    
    # --- Coordinate patterns ---
    coord_patterns = [
        r'lat\s*(-?\d+\.?\d*)',
        r'latitude\s*(-?\d+\.?\d*)',
        r'lon\s*(-?\d+\.?\d*)',
        r'longitude\s*(-?\d+\.?\d*)',
    ]
    
    lat_matches = []
    lon_matches = []
    
    for pattern in coord_patterns[:2]:
        lat_matches.extend(re.findall(pattern, query_lower, re.IGNORECASE))
    
    for pattern in coord_patterns[2:]:
        lon_matches.extend(re.findall(pattern, query_lower, re.IGNORECASE))
    
    if lat_matches and lon_matches:
        try:
            lat = float(lat_matches[0])
            lon = float(lon_matches[0])
            lat_range = (lat - 5, lat + 5)
            lon_range = (lon - 5, lon + 5)
            found_filter = True
        except:
            pass
    
    if not found_filter:
        return None
    
    return {
        'latitude': {
            'min': lat_range[0],
            'max': lat_range[1],
            'range': lat_range
        },
        'longitude': {
            'min': lon_range[0],
            'max': lon_range[1],
            'range': lon_range
        }
    }


def nearest(lat,lon):
    date=datetime.now(ZoneInfo("Asia/Kolkata")).date()
    month=date.month
    print(month)
    for i in range (50,2001,50):
        latdif=i/111
        longdif=i/(111/math.cos(math.radians(latdif)))
        print(latdif,longdif)
        print(lat)
        print(float(lat)+latdif,float(lat)-latdif)
        print(float(lon)+longdif,float(lon)-longdif)
        conn = psycopg2.connect(
                    dbname=f"floatdata{month}",
                    user="postgres",
                    password="password",
                    host="localhost",
                    port="5432"
                )
        cur=conn.cursor()
        for j in range(len(cords_long)-1):
            for k in range(len(cords_lat)-1):
                cur.execute(
                    f"""
                    SELECT latitude,longitude,pres,temp,psal,time,
                    (
                        6371 * 2 * ASIN(
                            SQRT(
                                POWER(SIN(RADIANS((latitude - %s) / 2)), 2) +
                                COS(RADIANS(%s)) * COS(RADIANS(latitude)) *
                                POWER(SIN(RADIANS((longitude - %s) / 2)), 2)
                            )
                        )
                    ) AS distance_km
                    FROM float_data_lat{k+1}_long{j+1}
                    WHERE latitude > %s AND latitude < %s
                      AND longitude > %s AND longitude < %s
                    ORDER BY distance_km ASC
                    LIMIT 1;
                    """,
                    (float(lat),float(lat),float(lon),float(lat)-latdif, float(lat)+latdif, float(lon)-longdif, float(lon)+longdif)
                )
                row=cur.fetchall()
                print(row)
                if row!=[]:
                    return {"row":row,"distance":i}                
    return {"row":row,"distance":i}
'''
def fetch_timeseries_from_postgres(
    columns: List[str],
    start_date: date,
    end_date: date,
    min_long=-180, max_long=180,
    min_lat=-90, max_lat=90,
    min_depth=0, max_depth=2000,
    partitions_long=None, partitions_lat=None,
    chunk_size=50000
) -> pd.DataFrame:
    """
    Fetch time series across monthly DBs and partitions.
    - `columns`: list of column names (e.g. ['temp','psal','pres']).
    - Returns a DataFrame with time + requested columns (column names lowercased).
    """
    if partitions_long is None:
        partitions_long = cords_long
    if partitions_lat is None:
        partitions_lat = cords_lat

    # ensure 'time' is included (we want it always)
    wanted = [c for c in columns]
    if "time" not in [c.lower() for c in wanted]:
        wanted = ["time"] + wanted

    months = month_indices_inclusive(start_date, end_date)
    frames = []
    cols_lower = None

    for m in months:
        dbname = f"floatdata{m}"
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
            print(f"[fetch] cannot connect to {dbname}: {e}")
            continue

        try:
            for i in range(len(partitions_long)-1):
                for j in range(len(partitions_lat)-1):
                    table = f"float_data_lat{j+1}_long{i+1}"
                    cur_name = f"cur_{m}_{i}_{j}"
                    try:
                        with conn.cursor(name=cur_name) as cur:
                            # Build safe SELECT list (leave columns as-is; DB may be case-insensitive)
                            select_cols = ", ".join(wanted)
                            query = f"""
                                SELECT {select_cols}
                                  FROM {table}
                                 WHERE longitude BETWEEN %s AND %s
                                   AND latitude BETWEEN %s AND %s
                                   AND pres BETWEEN %s AND %s
                                   AND time::timestamp BETWEEN %s AND %s
                            """
                            params = (min_long, max_long, min_lat, max_lat,
                                      min_depth, max_depth, start_date, end_date)
                            cur.execute(query, params)

                            # Use cursor.description to obtain the returned columns exactly
                            while True:
                                rows = cur.fetchmany(chunk_size)
                                if not rows:
                                    break
                                # get column names from description (preserve DB names, lowercase them)
                                if cols_lower is None:
                                    cols = [d[0] for d in cur.description]
                                    cols_lower = [c.lower() for c in cols]
                                df_chunk = pd.DataFrame(rows, columns=cols_lower)
                                # Ensure time column exists and is datetime
                                # find time column case-insensitively
                                time_col = None
                                for tc in ["time", "time_qc", "timestamp"]:
                                    if tc in df_chunk.columns:
                                        time_col = "time" if "time" in df_chunk.columns else tc
                                        break
                                if "time" not in df_chunk.columns and time_col:
                                    df_chunk = df_chunk.rename(columns={time_col: "time"})
                                if "time" in df_chunk.columns:
                                    df_chunk['time'] = pd.to_datetime(df_chunk['time'])
                                frames.append(df_chunk)
                    except Exception as e_tab:
                        print(f"[fetch] table error {table} ({dbname}): {e_tab}")
                        continue
        finally:
            conn.close()

    if not frames:
        # return empty df with requested cols (lowercased) + time
        cols_out = ["time"] + [c.lower() for c in columns if c.lower() != "time"]
        return pd.DataFrame(columns=cols_out)

    df = pd.concat(frames, ignore_index=True)
    # normalize: ensure requested columns exist (lowercase)
    requested_lower = ["time"] + [c.lower() for c in columns if c.lower() != "time"]
    for c in requested_lower:
        if c not in df.columns:
            df[c] = pd.NA

    df = df[requested_lower]
    df = df.dropna(subset=['time'])
    df = df.sort_values('time').reset_index(drop=True)
    return df


# ---------- Time series processing & forecasting ----------
def time_series_aggregate_and_forecast_multi(
    df: pd.DataFrame,
    columns: List[str],
    freq: str = "D",
    agg: str = "mean",
    forecast_steps: int = 0,
):
    
    result = {"columns": {}, "meta": {}}

    if df is None or df.empty:
        result["meta"]["rows"] = 0
        return result

    # normalize column names
    cols = [c.lower() for c in columns]
    if "time" not in df.columns:
        return {"error": "dataframe missing 'time' column"}

    # ensure datetime index
    df = df.copy()
    df['time'] = pd.to_datetime(df['time'])
    df = df.set_index('time').sort_index()

    # Convert requested columns to numeric where possible
    for c in cols:
        if c not in df.columns:
            df[c] = pd.NA
        else:
            df[c] = pd.to_numeric(df[c], errors='coerce')

    result["meta"]["start"] = df.index.min().isoformat() if len(df.index) else None
    result["meta"]["end"] = df.index.max().isoformat() if len(df.index) else None
    result["meta"]["original_points"] = int(len(df))

    # Resample & compute per-column outputs
    for c in cols:
        try:
            series = None
            if agg == "mean":
                series = df[c].resample(freq).mean()
            elif agg == "median":
                series = df[c].resample(freq).median()
            elif agg == "sum":
                series = df[c].resample(freq).sum()
            else:
                series = df[c].resample(freq).mean()
            
            series = series.dropna()
            # build series list
            series_list = [[idx.isoformat(), (None if pd.isna(val) else float(val))] for idx, val in series.items()]
            # summary stats
            summary = {
                "count": int(len(df)),
                "mean": (float(df[c].mean()) if not math.isnan(df.mean()) else None) if len(df) else None,
                "median": (float(df[c].median()) if not math.isnan(df.median()) else None) if len(df) else None,
                "std": (float(df[c].std()) if not math.isnan(df.std()) else None) if len(df) else None,
                "min": (float(df[c].min()) if not math.isnan(df.min()) else None) if len(df) else None,
                "max": (float(df[c].max()) if not math.isnan(df.max()) else None) if len(df) else None,
                "start": df.index[0].isoformat() if len(df) else None,
                "end": df.index[-1].isoformat() if len(df) else None,
            }

            col_result = {
                #"series": series_list,
                "summary": summary,
                "forecast": [],
            }

            # Forecast (simple SARIMAX) — only if requested and enough data points
            if forecast_steps and len(series) >= 10:
                                                    try:
                                                        # Fit a tiny model — SARIMAX(1,0,0) to keep it fast and robust
                                                        model = SARIMAX(series, order=(1,0,0), enforce_stationarity=False, enforce_invertibility=False)
                                                        fitted = model.fit(disp=False, maxiter=50)
                                                        pred = fitted.get_forecast(steps=forecast_steps)
                                                        pred_mean = pred.predicted_mean
                                    
                                                        # build forecast times using pandas offset inferred from freq
                                                        offset = pd.tseries.frequencies.to_offset(freq)
                                                        last_ts = series.index[-1]
                                                        forecast_list = []
                                                        for i, v in enumerate(pred_mean):
                                                            ts = (last_ts + offset * (i+1)).isoformat()
                                                            forecast_list.append([ts, float(v)])
                                                        col_result["forecast"] = forecast_list
                                                    except Exception as e_fore:
                                                        col_result["forecast_error"] = str(e_fore)
                                                        col_result["forecast"] = []
                                    
                                                result["columns"][c] = col_result

        except Exception as e_col:
            result["columns"][c] = {"error": str(e_col)}

    return result
'''


def _parse_date(s: Optional[str]) -> Optional[datetime]:
    """Try to parse a date-like string into a datetime, otherwise return None."""
    if s is None:
        return None
    s = str(s).strip().strip('"').strip("'")
    if not s or s.lower() in ("null", "none", "n/a", "nil", "-"):
        return None

    # Direct ISO-like try
    try:
        return datetime.fromisoformat(s)
    except Exception:
        pass

    # Use dateutil if available
    if _dateutil_parser:
        try:
            return _dateutil_parser.parse(s)
        except Exception:
            pass

    # month-year like "March 2025" -> first day of month
    m = re.match(r"^\s*([A-Za-z]+)\s+(\d{4})\s*$", s)
    if m:
        month_str, year_str = m.group(1), m.group(2)
        try:
            month = datetime.strptime(month_str[:3], "%b").month
            return datetime(int(year_str), month, 1)
        except Exception:
            pass

    # Try common formats
    for fmt in ("%Y-%m-%d", "%Y/%m/%d", "%d-%m-%Y", "%d/%m/%Y", "%Y-%m", "%b %Y", "%B %Y"):
        try:
            dt = datetime.strptime(s, fmt)
            # if format was YYYY-MM, treat as first of month
            if fmt in ("%Y-%m", "%b %Y", "%B %Y"):
                return datetime(dt.year, dt.month, 1)
            return dt
        except Exception:
            continue

    # Try to extract an ISO date inside the string
    m = re.search(r"(\d{4}-\d{2}-\d{2})", s)
    if m:
        try:
            return datetime.fromisoformat(m.group(1))
        except Exception:
            pass

    return None


def _parse_number(s: Optional[str]) -> Optional[float]:
    """Parse number-like string into float (or int-looking float). Return None if not found."""
    if s is None:
        return None
    s = str(s).strip().strip('"').strip("'")
    if not s or s.lower() in ("null", "none", "n/a", "nil", "-"):
        return None
    # direct numeric
    try:
        if "." in s:
            return float(s)
        return int(s)  # type: ignore
    except Exception:
        pass
    # extract first numeric token (handles "-112.16927", ">= -90", etc.)
    m = re.search(r"-?\d+(\.\d+)?", s)
    if m:
        val = m.group(0)
        return float(val) if "." in val else int(val)  # type: ignore
    return None


def _extract_with_regex(text: str, key: str) -> Optional[str]:
    """
    Generic extractor: finds 'key : value' or 'key: value' or key=value or key value forms.
    Returns the raw matched value string (may still need parsing).
    """
    # try forms like "min_latitude": 12.3  or min_latitude: 12.3 or min_latitude -90
    patterns = [
        rf'"{key}"\s*:\s*("[^"]+"|\'[^\']+\'|[^,\}}\n]+)',
        rf"{key}\s*:\s*([^\n,}}]+)",
        rf"{key}\s*=\s*([^\n,}}]+)",
        rf"{key}\s+([^\n,}}]+)",
    ]
    for p in patterns:
        m = re.search(p, text, flags=re.IGNORECASE)
        if m:
            return m.group(1).strip().strip(',').strip()
    return None

def _classify_query(q: str, model=None, qwen_model_name="qwen2.5:1.5B") -> dict:
    """
    Classify the user query into a mode using Ollama (Qwen).
    Now returns only 'mode' and 'general_type', without extracting parameters.
    """
    # 1. Simplified Prompt: No longer asks for 'params' extraction
    prompt = f"""
    Classify the following user query into ONE of the following modes.

    1. "raw": user wants raw data (e.g., "give me data", "show me temp", "download csv").
    2. "general": user wants to talk generally (e.g., "hello", "what can you do").
    3. "closest": user is asking for the nearest float or platform (e.g., "nearest float at lat 20").

    Respond in JSON only with these keys:
    - "mode": (string) one of "raw", "summary", "general", "closest"
    - "general_type": (optional string) sub-category if applicable

    Query: {q}
    """.strip()

    raw_text = None
    try:
        # Prefer passed-in client if it exposes chat()
        if model is not None and hasattr(model, "chat"):
            resp = model.chat(model=qwen_model_name, messages=[
                {"role":"system","content":"You are a JSON-output classifier. Answer only with JSON."},
                {"role":"user","content": prompt}
            ], stream=False)
        else:
            resp = ollama.chat(model=qwen_model_name, messages=[
                {"role":"system","content":"You are a JSON-output classifier. Answer only with JSON."},
                {"role":"user","content": prompt}
            ], stream=False)

        # Ollama chat returns a dict with message.content
        raw_text = resp.get("message", {}).get("content", "")
        raw_text = str(raw_text).strip()

    except Exception:
        logging.exception("LLM classification failed. Falling back to heuristics.")
        raw_text = None

    # Result template (No params)
    result = {
        "mode": "general",
        "general_type": None
    }

    # 2. Logic: Parse the JSON or fall back to keywords
    if raw_text:
        # Clean common markdown artifacts
        cleaned = re.sub(r"^```(?:json)?\s*|\s*```$", "", raw_text, flags=re.IGNORECASE)
        
        try:
            parsed = json.loads(cleaned)
            
            # Extract Mode
            mode = parsed.get("mode") or parsed.get("Mode")
            if isinstance(mode, str):
                mode = mode.lower().strip()
                if mode in ("raw", "summary", "general", "closest"):
                    result["mode"] = mode
                # Handle potential LLM typos or variations
                elif "raw" in mode: result["mode"] = "raw"
                elif "sum" in mode: result["mode"] = "summary"
                elif "clos" in mode or "near" in mode: result["mode"] = "closest"
                else: result["mode"] = "general"

            # Extract General Type
            gen = parsed.get("general_type")
            if isinstance(gen, str):
                result["general_type"] = gen.strip()
                
        except json.JSONDecodeError:
            # If JSON parsing fails, fallback to simple keyword check on the raw text
            lower_text = cleaned.lower()
            if "raw" in lower_text: result["mode"] = "raw"
            elif "closest" in lower_text: result["mode"] = "closest"
            elif "summary" in lower_text: result["mode"] = "summary"
            else: result["mode"] = "general"

    else:
        # 3. Fallback Heuristics (if LLM completely failed)
        s = q.lower()
        if any(tok in s for tok in ("nearest", "closest", "distance", "nearby")):
            result["mode"] = "closest"
        elif any(tok in s for tok in ("csv", "json", "rows", "raw", "download", "export")):
            result["mode"] = "raw"
        elif any(tok in s for tok in ("summary", "overview", "explain", "trend", "plot")):
            result["mode"] = "summary"
        else:
            result["mode"] = "general"

    return result

def get_relevant_passage(start_date,end_date,min_lat,min_lon,max_lat,max_lon,query: str, db_collection, n_results: int = 5, fetch_rows: bool = False):
    """
    Improved retrieval from Chroma using profile-level metadata.
    Supports:
      - date extraction (single or range)
      - lat/lon / equator
      - platform number
      - cycle number
      - safe Chroma where clause (single operator per field)
    """
    try:
        and_filters = []   # we will build THIS (Chroma requires $and for multi-conditions)

        # ============================================================
        # 1) Date extraction (supports date ranges) — numeric-safe
        # ============================================================

        start_iso, end_iso = start_date.isoformat(),end_date.isoformat()

        if start_iso and end_iso:
            try:
                # parse as datetimes
                dt_start = pd.to_datetime(start_iso)
                dt_end   = pd.to_datetime(end_iso)

                # convert to epoch seconds. Use start-of-day and end-of-day to cover whole days.
                start_epoch = int(dt_start.normalize().timestamp())
                # set end to end-of-day inclusive (23:59:59)
                end_epoch = int((dt_end.normalize() + pd.Timedelta(days=1) - pd.Timedelta(seconds=1)).timestamp())

                if start_epoch == end_epoch:
                    and_filters.append({"date": {"$eq": start_epoch}})
                else:
                    and_filters.append({"date": {"$gte": start_epoch}})
                    and_filters.append({"date": {"$lte": end_epoch}})

            except Exception:
                # Fallback: if parsing to epoch fails, fall back to string comparisons
                if start_iso == end_iso:
                    and_filters.append({"date": {"$eq": start_iso}})
                else:
                    and_filters.append({"date": {"$gte": start_iso}})
                    and_filters.append({"date": {"$lte": end_iso}})


        # ============================================================
        # 2) Latitude / Longitude extraction
        # ============================================================
        '''and_filters.append({"latitude": {"$gte": min_lat}})
                                and_filters.append({"latitude": {"$lte": max_lat}})
                                and_filters.append({"longitude": {"$gte": min_lon}})
                                and_filters.append({"longitude": {"$lte": max_long}})'''

        # ============================================================
        # 3) PLATFORM number extraction
        # ============================================================
        m_pf = re.search(r'platform\s*(?:#|number)?\s*(\d+)', query, flags=re.IGNORECASE)
        if m_pf:
            try:
                pf = int(m_pf.group(1))
                and_filters.append({"platform_number": {"$eq": pf}})
            except:
                pass

        # ============================================================
        # 4) CYCLE number extraction
        # ============================================================
        m_cy = re.search(r'cycle\s*(\d+)', query, flags=re.IGNORECASE)
        if m_cy:
            try:
                cy = int(m_cy.group(1))
                and_filters.append({"cycle_number": {"$eq": cy}})
            except:
                pass

        # ============================================================
        # Build final WHERE clause
        # ============================================================
        print(and_filters)
        where_clause = {"$and": and_filters} if and_filters else None
        
        # Debug: print the where clause to see what's being sent to ChromaDB
        print(f"[DEBUG] ChromaDB where clause: {where_clause}")

        # Chroma query
        include = ["documents", "metadatas", "distances"]

        try:
            results = db_collection.query(
                query_texts=[query],
                n_results=n_results,
                where=where_clause,
                include=include
            )
        except Exception as query_error:
            print(f"[DEBUG] ChromaDB query error: {query_error}")
            # Try without filters as fallback
            results = db_collection.query(
                query_texts=[query],
                n_results=n_results,
                include=include
            )

        # Chroma returns arrays shaped as lists-of-lists
        docs = results.get("documents", [[]])[0]
        metas = results.get("metadatas", [[]])[0]
        ids = results.get("ids", [[]])[0]
        dists = results.get("distances", [[]])[0]

        output = []

        # ============================================================
        # Format final output
        # ============================================================
        for i in range(len(docs)):
            meta = metas[i] if i < len(metas) else {}
            rid = ids[i] if i < len(ids) else None
            dist = dists[i] if i < len(dists) else None
            doc = docs[i] if i < len(docs) else None

            entry = {
                "id": rid,
                "document": doc,
                "metadata": meta,
                "distance": dist
            }

            # Optional: fetch raw rows from Postgres
            if fetch_rows and meta:
                try:
                    entry["rows"] = _fetch_rows_from_metadata(meta)
                except Exception as e:
                    print(f"[get_relevant_passage] fetch rows failed for {rid}: {e}")
                    entry["rows"] = []

            output.append(entry)
        print(output)
        return output

    except Exception as e:
        print(f"Error in get_relevant_passage: {e}")
        import traceback
        traceback.print_exc()
        return []





REF_DATE = date(2025, 1, 1)


def month_index_for_date(d: date) -> int:
    d = d.date() if isinstance(d, datetime) else d
    delta = relativedelta(d, REF_DATE)
    return delta.years * 12 + delta.months + 1

def month_indices_inclusive(start_date: date, end_date: date) -> List[int]:
    s = start_date.date() if isinstance(start_date, datetime) else start_date
    e = end_date.date() if isinstance(end_date, datetime) else end_date
    if e < s:
        return []
    s_idx = month_index_for_date(s)
    e_idx = month_index_for_date(e)
    return list(range(s_idx, e_idx + 1))

def summary_agent(start_date,end_date,min_lat,min_lon,max_lat,max_lon,query: str,db_collection,llm_model = "qwen2.5:1.5B",classify_result: Optional[Dict] = None,n_passages: int = 10,qwen_model_name: str = "qwen2.5:1.5B",gpu_options: dict = None) -> Dict[str, Any]:
    """
    Agent that retrieves relevant passages from vector DB and uses Ollama Qwen for summarization.
    No time series analysis is performed. Uses ollama.chat to call the model.
    """
    ''' 
    if gpu_options is None:
        # sensible default (set to None or adjust to your GPU VRAM)
        gpu_options = {"num_gpu": 1, "gpu_layers": 60}
    '''
    try:
        # 1) classify if needed
        if classify_result is None:
            try:
                classify_result = _classify_query(query, model=llm_model)
            except Exception:
                classify_result = {"mode": "summary", "params": {}}

        # 2) fetch relevant passages from vector DB
        passages = []
        passages_error = None
        try:
            passages = get_relevant_passage(
                start_date, end_date, min_lat, min_lon, max_lat, max_lon,
                query=query,
                db_collection=db_collection,
                n_results=n_passages
            )
        except Exception as e_get:
            passages_error = str(e_get)
            passages = []

        # 3) build summary using LLM (Ollama Qwen)
        summary_text = None
        if llm_model is not None and passages:
            try:
                # Prepare context from top passages (limit length)
                passages_context = []
                for i, p in enumerate(passages[:5], 1):  # top 5
                    doc = p.get("document", "") or ""
                    # limit each passage to e.g. 1000 chars to avoid huge prompts
                    passages_context.append(f"Passage {i}:\n{doc[:1000]}")

                passages_text = "\n\n".join(passages_context)
                print(passages_text)

                system_msg = (
                    "You are an expert oceanographer and data scientist specializing in Argo float data. "
                    "Answer concisely using only the provided passages when possible."
                )

                user_prompt = f"""
                USER QUESTION: {query}

                RELEVANT PASSAGES:
                {passages_text}

                Task:
                1. Provide a well-structured summary (3-5 short paragraphs) that directly answers the user's question using facts from the passages.
                2. Cite specific passages (e.g. "Passage 1") when you reference a fact.
                3. Highlight any gaps or limitations in the passages.
                4. If more precise data would help, suggest how to query the system (fields, date ranges, floats).
                Return the answer as plain text (no JSON).
                """.strip()

                messages = [
                    {"role": "system", "content": system_msg},
                    {"role": "user", "content": user_prompt},
                ]

                # Use provided llm_model if it exposes chat(), else fall back to ollama.chat
                if hasattr(llm_model, "chat"):
                    resp = llm_model.chat(
                        model=qwen_model_name,
                        messages=messages,
                        stream=False,
                        options=gpu_options
                    )
                else:
                    resp = ollama.chat(
                        model=qwen_model_name,
                        messages=messages,
                        stream=False,
                        options=gpu_options
                    )

                # Extract text safely from Ollama response shape
                summary_text = ""
                if isinstance(resp, dict):
                    summary_text = resp.get("message", {}).get("content", "")
                else:
                    # some clients may return an object with attrs
                    summary_text = getattr(resp, "text", str(resp))

                if isinstance(summary_text, str):
                    summary_text = summary_text.strip()
                else:
                    summary_text = str(summary_text).strip()

                # If empty, set None to trigger fallback below
                if not summary_text:
                    summary_text = None

            except Exception as e:
                # LLM failed: keep a printed trace for debugging and fall back
                print("LLM summarization failed:", e)
                traceback.print_exc()
                summary_text = None

        # 4) fallback if no LLM or LLM failed
        if not summary_text:
            s_lines = []
            s_lines.append(f"Query: {query}")
            s_lines.append(f"Retrieved {len(passages)} relevant passage(s) from the Argo database.")

            if passages:
                s_lines.append("Top passages contain information about:")
                for i, p in enumerate(passages[:3], 1):
                    metadata = p.get('metadata', {}) or {}
                    doc = p.get('document', '') or ''
                    doc_preview = (doc[:200] + "...") if len(doc) > 200 else doc
                    s_lines.append(f"  {i}. {metadata.get('source', 'Unknown')}: {doc_preview}")
            else:
                s_lines.append("No relevant passages found for this query.")

            summary_text = "\n".join(s_lines)

        # 5) package results (same shape as before)
        answer = {
            "summary": summary_text,
            "passages": [
                {
                    "text": p.get("document", "")[:500],
                    "metadata": p.get("metadata", {}),
                    "score": p.get("distance", 0.0),
                    "has_more": len(p.get("document", "")) > 500
                }
                for p in passages[:10]
            ],
            "passage_count": len(passages),
            "query": query
        }

        raw = {
            "classify_result": classify_result,
            "passages_error": passages_error,
            "total_passages": len(passages)
        }

        return {"answer": answer, "raw": raw}

    except Exception as e:
        traceback.print_exc()
        return {"error": f"summary_agent failed: {e}"}


