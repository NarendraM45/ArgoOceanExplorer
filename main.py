import time
import asyncio
import uvicorn
from fastapi import FastAPI, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from fastapi.responses import StreamingResponse
from fastapi import HTTPException
import argopy
import pandas as pd
import numpy as np
import struct
import os
from typing import List,Any
import re
from datetime import datetime, date, timedelta
from dateutil.relativedelta import relativedelta
from dateutil import parser as _dateutil_parser
from zoneinfo import ZoneInfo
import uuid
import hashlib
import json
import psycopg2
import pyarrow as pa
import chroma
import ast 
import agents
import session as sessions
import ollama
from psycopg2 import sql,connect
import logging
# --- Configuration ---

qwen_model_name="qwen2.5:1.5B"
model=qwen_model_name
# gemini_api_key = os.getenv("gemini_api_key")

TZ_NAME = "Asia/Kolkata"
CHECK_INTERVAL_SECONDS = 60 * 60 * 24
LAST_FETCH_PATH = "last_fetch.txt"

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

# --- Argopy setup ---
argo_loader = argopy.DataFetcher()

# --------------------
# Utility helpers
# --------------------
def get_local_today(tz_name: str = TZ_NAME) -> date:
    try:
        tz = ZoneInfo(tz_name)
        return datetime.now(tz).date()
    except Exception:
        return datetime.now().date()

def read_last_fetch(path: str = LAST_FETCH_PATH) -> date | None:
    if not os.path.exists(path):
        return None
    try:
        s = open(path, "r", encoding="utf-8").read().strip()
        if not s:
            return None
        return datetime.fromisoformat(s).date()
    except Exception:
        return None

def write_last_fetch(d: date, path: str = LAST_FETCH_PATH):
    with open(path, "w", encoding="utf-8") as f:
        f.write(d.isoformat())



try:
    print("Initializing ChromaDB collection (no delete)...")
    db = chroma.initialize_chroma(DB_PATH, DB_NAME,get_local_today(TZ_NAME),  batch_size=BATCH_SIZE)
    print("ChromaDB initialized.")
except Exception as e:
    print(f"Error initializing ChromaDB: {e}")
    db = None
db_collection = db
# --- FastAPI application ---
app = FastAPI(title="Argo Data Dashboard API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

_bg_task = None
_stop_event = asyncio.Event()



def get_available_dates(db_collection):
    try:
        all_items = db_collection.get(include=["metadatas"])
        dates = set()
        for meta in all_items.get("metadatas", []):
            if "DATE" in meta:
                dates.add(meta["DATE"])
        return sorted(list(dates))
    except Exception as e:
        print(f"Error getting available dates: {e}")
        return []

# --------------------
# Data Fetching Logic
# --------------------


def fetch_and_append(start_date: date, end_date: date):
    ref = date(2025, 1, 1)
    delta = relativedelta(start_date, ref)
    y_delta=delta.years
    month=delta.months+(y_delta*12)+1
    print("month difference in function is ",month)

    #create database maybe here
    conn = psycopg2.connect(
    dbname=f"floatdata{month}",
    user="postgres",
    password="password",
    host="localhost",
    port="5432"
    )
    cur=conn.cursor()
    
    start_date_days=(start_date-ref).days
    end_date_days=(end_date-ref).days


    if end_date_days-start_date_days>2:
        for i in range(start_date_days, end_date_days+1,2):
            print("Day:", i)
            start_dt = datetime(2025,1,1) + timedelta(days=i)
            end_dt = start_dt + timedelta(days=2)
            start_str = start_dt.strftime("%Y-%m-%d")
            end_str = end_dt.strftime("%Y-%m-%d")
            print(f"start date is :{start_str} and end date is {end_str}")
            for j in range(len(cords_long) - 1):
                for k in range(len(cords_lat)-1):
                    try:
                        ds = argo_loader.region([
                                cords_long[j], cords_long[j+1],
                                cords_lat[k], cords_lat[k+1],
                                0, 2000,
                                start_str,
                                end_str
                            ]).to_xarray()

                            # Convert to DataFrame
                        df = ds[['TIME', 'LATITUDE', 'LONGITUDE', 'TEMP', 'PSAL',
                                     'PRES', 'CYCLE_NUMBER', 'PLATFORM_NUMBER', 'TIME_QC']
                                    ].to_dataframe().reset_index()

                        for _, row in df.iterrows():

                            cur.execute(f"""
                                    INSERT INTO Float_data_lat{k+1}_long{j+1} (
                                        time, latitude, cycle_number, platform_number,
                                        longitude, temp, psal, time_qc, pres
                                    ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                                """, (
                                    str(row['TIME']),
                                    float(row['LATITUDE']),
                                    float(row['CYCLE_NUMBER']) if not np.isnan(row['CYCLE_NUMBER']) else None,
                                    int(row['PLATFORM_NUMBER']) if not np.isnan(row['PLATFORM_NUMBER']) else None,
                                    float(row['LONGITUDE']),
                                    float(row['TEMP']) if not np.isnan(row['TEMP']) else None,
                                    float(row['PSAL']) if not np.isnan(row['PSAL']) else None,
                                    int(row['TIME_QC']) if not np.isnan(row['TIME_QC']) else None,
                                    float(row['PRES']) if not np.isnan(row['PRES']) else None
                                ))
                            
                        conn.commit()
                    except Exception as e:
                        print("error", e)
                        conn.commit()
                        continue
    else:
        start_dt = datetime(2025,1,1) + timedelta(days=start_date_days)
        end_dt = datetime(2025,1,1) + timedelta(days=end_date_days)
        start_str = start_dt.strftime("%Y-%m-%d")
        end_str = end_dt.strftime("%Y-%m-%d")
        print(start_str)
        print(end_str)
        for j in range(len(cords_long) - 1):
            for k in range(len(cords_lat)-1):
                try:
                    ds = argo_loader.region([
                            cords_long[j], cords_long[j+1],
                            cords_lat[k], cords_lat[k+1],
                            0, 2000,
                            start_str,
                            end_str
                        ]).to_xarray()

                        # Convert to DataFrame
                    df = ds[['TIME', 'LATITUDE', 'LONGITUDE', 'TEMP', 'PSAL',
                                 'PRES', 'CYCLE_NUMBER', 'PLATFORM_NUMBER', 'TIME_QC']
                                ].to_dataframe().reset_index()

                    for _, row in df.iterrows():

                        cur.execute(f"""
                                INSERT INTO Float_data_lat{k+1}_long{j+1} (
                                    time, latitude, cycle_number, platform_number,
                                    longitude, temp, psal, time_qc, pres
                                ) VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                            """, (
                                str(row['TIME']),
                                float(row['LATITUDE']),
                                float(row['CYCLE_NUMBER']) if not np.isnan(row['CYCLE_NUMBER']) else None,
                                int(row['PLATFORM_NUMBER']) if not np.isnan(row['PLATFORM_NUMBER']) else None,
                                float(row['LONGITUDE']),
                                float(row['TEMP']) if not np.isnan(row['TEMP']) else None,
                                float(row['PSAL']) if not np.isnan(row['PSAL']) else None,
                                int(row['TIME_QC']) if not np.isnan(row['TIME_QC']) else None,
                                float(row['PRES']) if not np.isnan(row['PRES']) else None
                            ))
                        
                    conn.commit()
                except Exception as e :
                    print("error",e)
                    conn.commit()
                    continue
    cur.close()
    conn.close()
    print("done")
    return {
        "status": "ok",
        "start": start_date.isoformat(),
        "end": end_date.isoformat()
    }





REF_DATE = date(2025, 1, 1)

def create_database_if_not_exists(db_index: int):
    """
    Blocking helper: check pg_database and create floatdata{db_index} if missing.
    Runs in a thread via asyncio.to_thread.
    """
    dbname = f"floatdata{db_index}"
    try:
        conn = psycopg2.connect(
            dbname="postgres",
            user="postgres",
            password="password",
            host="localhost",
            port="5432",
            connect_timeout=5
        )
        conn.autocommit = True
        with conn.cursor() as cur:
            cur.execute("SELECT 1 FROM pg_database WHERE datname = %s", (dbname,))
            found = cur.fetchone()
            if not found:
                # CREATE DATABASE cannot be executed inside a transaction block;
                # ensure autocommit True (we set it above).
                cur.execute(sql.SQL("CREATE DATABASE {}").format(sql.Identifier(dbname)))
        conn.close()
        return True
    except Exception as e:
        print(f"[create_database_if_not_exists] error for {dbname}: {e}")
        return False

def month_index_for_date(d: date) -> int:
    """Return the month index used previously (months since REF_DATE + 1)."""
    delta = relativedelta(d, REF_DATE)
    return delta.years * 12 + delta.months + 1

async def ensure_month_dbs(start_date: date, end_date: date):
    """
    Ensure DBs exist for all months between start_date and end_date (inclusive).
    Runs create_database_if_not_exists in threads.
    """
    start_idx = month_index_for_date(start_date)
    end_idx = month_index_for_date(end_date)
    tasks = []
    for idx in range(start_idx, end_idx + 1):
        tasks.append(asyncio.to_thread(create_database_if_not_exists, idx))
    # run in parallel in threadpool
    results = await asyncio.gather(*tasks, return_exceptions=True)
    return results

async def periodic_fetch_loop(interval_seconds: int = CHECK_INTERVAL_SECONDS):
    global _stop_event

    last_date = read_last_fetch()
    print("starting fetch loop from ", last_date)
    if last_date is None:
        # initialize to yesterday
        last_date = get_local_today() - timedelta(days=1)
        write_last_fetch(last_date)

    # loop until shutdown
    try:
        while not _stop_event.is_set():
            today = get_local_today()
            delta = relativedelta(today, last_date)
            months_diff = delta.years * 12 + delta.months
            print("month difference is ", months_diff)

            # If there are new months we may want to ensure DBs exist for those months
            if months_diff > 0:
                # ensure DBs for the whole range from last_date..today
                await ensure_month_dbs(last_date, today)

            print("=========================")
            print("today:", today, "last_date:", last_date)

            if today > last_date:
                next_start = last_date
                next_end = today
                # Run your blocking fetch_and_append in a thread to avoid blocking event loop
                try:
                    res = await asyncio.to_thread(fetch_and_append, next_start, next_end)
                except Exception as e_fetch:
                    print(f"[AutoFetch] fetch_and_append raised: {e_fetch}")
                    res = {"status": "error", "error": str(e_fetch)}

                print("fetch result:", res)

                if res.get("status") == "ok":
                    print("starting update (chroma)...")
                    # run chroma update in a thread as well
                    try:
                        await asyncio.to_thread(chroma.update_chroma_with_new_data, next_start, next_end, db)
                    except Exception as e_chroma:
                        print(f"[AutoFetch] chroma update failed: {e_chroma}")

                    last_date = next_end
                    write_last_fetch(last_date)
                    print(f"[AutoFetch] appended rows {res.get('rows')} for {next_start} -> {next_end}")
                elif res.get("status") == "no_data":
                    last_date = next_end
                    write_last_fetch(last_date)
                    print(f"[AutoFetch] no data for {next_start} -> {next_end}, updated last_date")
                else:
                    print(f"[AutoFetch] fetch error for {next_start}->{next_end}: {res.get('error')}")

            # Wait for either stop_event or the interval to pass.
            # We use asyncio.wait with timeout to be able to cancel quickly on shutdown.
            try:
                await asyncio.wait_for(_stop_event.wait(), timeout=interval_seconds)
            except asyncio.TimeoutError:
                # timeout expired -> loop continues
                continue

    except asyncio.CancelledError:
        print("[AutoFetch] cancelled")
    except Exception as ex:
        print(f"[AutoFetch] unexpected error in periodic loop: {ex}")
    finally:
        print("[AutoFetch] loop exiting")



'''def fetch_timeseries_from_postgres(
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
                "count": int(series.count()),
                "mean": (float(series.mean()) if not math.isnan(series.mean()) else None) if len(series) else None,
                "median": (float(series.median()) if not math.isnan(series.median()) else None) if len(series) else None,
                "std": (float(series.std()) if not math.isnan(series.std()) else None) if len(series) else None,
                "min": (float(series.min()) if not math.isnan(series.min()) else None) if len(series) else None,
                "max": (float(series.max()) if not math.isnan(series.max()) else None) if len(series) else None,
                "start": series.index[0].isoformat() if len(series) else None,
                "end": series.index[-1].isoformat() if len(series) else None,
            }

            col_result = {
                "series": series_list,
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

    return result'''

def arrow_streamer(min_long, max_long, min_lat, max_lat, min_depth, max_depth, start_date, end_date):
    # Arrow schema - includes all columns from your table
    schema = pa.schema([
        ('id', pa.int64()),
        ('time', pa.timestamp('us')),
        ('latitude', pa.float64()),
        ('longitude', pa.float64()),
        ('temp', pa.float64()),
        ('psal', pa.float64()),
        ('pres', pa.float64()),
        ('cycle_number', pa.float64()),
        ('platform_number', pa.int64()),
        ('time_qc', pa.int32()),
        ('pres_qc', pa.int32()),
        ('psal_qc', pa.int32()),
        ('temp_qc', pa.int32()),
        ('data_mode', pa.string())
    ])

    # date -> month index calculation (preserves your original approach)
    ref = date(2025, 1, 1)
    d1 = relativedelta(start_date, ref)
    months1 = d1.years * 12 + d1.months + 1

    d2 = relativedelta(end_date, ref)
    months2 = d2.years * 12 + d2.months + 1

    DB_FETCH_SIZE = 50000

    # Make sure SQL SELECT order matches this 'cols' list exactly
    cols = [
        'id', 'time', 'latitude', 'longitude', 'temp', 'psal', 'pres',
        'cycle_number', 'platform_number', 'time_qc', 'pres_qc', 'psal_qc',
        'temp_qc', 'data_mode'
    ]

    print(months1, months2)
    for i in range(months1, months2 + 1):
        if i<1:
            continue
        try:
            conn = psycopg2.connect(
                dbname=f"floatdata{i}",
                user="postgres",
                password="password",
                host="localhost",
                port="5432"
            )

            # iterate partitions; create a new named cursor per partition/table
            for k1 in range(len(cords_long) - 1):
                for k2 in range(len(cords_lat) - 1):
                    table = f"Float_data_lat{k2+1}_long{k1+1}"
                    cursor_name = f"fetcher_{i}_{k1}_{k2}"

                    try:
                        with conn.cursor(name=cursor_name) as cur:
                            query = f"""
                                SELECT id, time, latitude, longitude, temp, psal, pres,
                                       cycle_number, platform_number, time_qc, pres_qc, psal_qc,
                                       temp_qc, data_mode
                                  FROM {table}
                                 WHERE longitude BETWEEN %s AND %s
                                   AND latitude  BETWEEN %s AND %s
                                   AND pres BETWEEN %s AND %s
                                   AND time::timestamp BETWEEN %s AND %s
                            """
                            params = (min_long, max_long, min_lat, max_lat,
                                      min_depth, max_depth, start_date, end_date)

                            cur.execute(query, params)

                            while True:
                                rows = cur.fetchmany(DB_FETCH_SIZE)
                                if not rows:
                                    break

                                # Create DataFrame; column order must match SELECT
                                df_chunk = pd.DataFrame(rows, columns=cols)
                                print(df_chunk.shape)

                                # Safely convert 'time' (text in DB) to datetime; invalid -> NaT
                                df_chunk['time'] = pd.to_datetime(df_chunk['time'], errors='coerce')

                                # Note: some integer columns may contain NULLs and become float in pandas.
                                # pyarrow.from_pandas with an explicit schema will coerce types where possible.
                                # Create a fresh sink + writer per chunk (self-contained IPC stream)
                                sink = pa.BufferOutputStream()
                                with pa.ipc.new_stream(sink, schema) as writer:
                                    batch = pa.RecordBatch.from_pandas(df_chunk, schema=schema, preserve_index=False)
                                    writer.write_batch(batch)

                                # Get bytes and yield (header + batch). Safe: sink/writer already closed.
                                yield sink.getvalue().to_pybytes()

                    except Exception as e_table:
                        # log per-table error and continue to next partition
                        print(f"Error streaming table {table} (month {i}): {e_table}")
                        continue

            conn.close()

        except Exception as e_db:
            print(f"Error connecting/streaming month {i}: {e_db}")
            continue


def _parse_date_value(v):
    """Parses input into a datetime object (not just date)."""
    if v is None:
        return None
        
    # 1. If it's already a datetime, return it as is
    if isinstance(v, datetime):
        return v
        
    # 2. If it's a date object, convert to datetime (defaults to 00:00:00)
    if isinstance(v, date):
        return datetime(v.year, v.month, v.day)
        
    s = str(v).strip()
    
    # 3. Try ISO format (handles '2025-01-01' and '2025-01-01 12:00:00')
    try:
        return datetime.fromisoformat(s)
    except Exception:
        pass

    # 4. Regex: YYYY/MM/DD or YYYY-MM-DD
    m = re.search(r'(\d{4})[/-](\d{1,2})[/-](\d{1,2})', s)
    if m:
        y, mo, d = map(int, m.groups())
        try:
            return datetime(y, mo, d)  # Returns datetime
        except:
            pass

    # 5. Regex: DD/MM/YYYY or DD-MM-YYYY
    m2 = re.search(r'(\d{1,2})[/-](\d{1,2})[/-](\d{2,4})', s)
    if m2:
        d, mo, y = m2.groups()
        y = int(y) if len(y) == 4 else (2000 + int(y))
        try:
            return datetime(int(y), int(mo), int(d)) # Returns datetime
        except:
            pass

    # 6. Try pandas as last resort
    try:
        import pandas as pd
        dt = pd.to_datetime(s, errors="coerce")
        if not pd.isna(dt):
            return dt.to_pydatetime() # Converts pandas Timestamp to python datetime
    except Exception:
        pass
        
    return None


def _extract_dates_from_text(text):
    """Return (start_date, end_date) or (None, None). Tries: YYYY-MM-DD range, 'from X to Y', single date."""
    text = str(text)
    # ISO date occurrences
    iso_dates = re.findall(r'\d{4}-\d{2}-\d{2}', text)
    if len(iso_dates) >= 2:
        s = _parse_date_value(iso_dates[0])
        e = _parse_date_value(iso_dates[1])
        return s, e
    # "from X to Y"
    m = re.search(r'from\s+([^\s,;]+)\s+(?:to|-)\s+([^\s,;]+)', text, flags=re.IGNORECASE)
    if m:
        s = _parse_date_value(m.group(1))
        e = _parse_date_value(m.group(2))
        return s, e
    # "between X and Y"
    m2 = re.search(r'between\s+([^\s,;]+)\s+and\s+([^\s,;]+)', text, flags=re.IGNORECASE)
    if m2:
        s = _parse_date_value(m2.group(1))
        e = _parse_date_value(m2.group(2))
        return s, e
    # single ISO date
    if iso_dates:
        d = _parse_date_value(iso_dates[0])
        return d, d
    return None, None

def extract_sql_from_response(resp: Any) -> str:
    """
    Robustly extract SQL from a raw LLM response object or string.
    Tries, in order:
      1. Triple-backtick fenced block (```sql ... ``` or ``` ... ```).
      2. Quoted content following patterns like content='...' in object reprs.
      3. First SQL statement starting at SELECT or WITH up to the final semicolon.
      4. Fallback: remove markdown/backticks and return remainder trimmed.
    """
    # Normalize to string
    s = ""
    try:
        # If it's a dict with message.content as in ollama.chat
        if isinstance(resp, dict):
            msg = resp.get("message")
            if isinstance(msg, dict) and "content" in msg and msg["content"]:
                s = str(msg["content"])
            else:
                s = str(resp)
        else:
            # could be object with .message or .text
            if hasattr(resp, "message") and getattr(resp, "message") is not None:
                try:
                    s = str(getattr(resp, "message"))
                except Exception:
                    s = str(resp)
            elif hasattr(resp, "text"):
                s = str(getattr(resp, "text"))
            else:
                s = str(resp)
    except Exception:
        s = str(resp)

    s = s or ""
    s = s.strip()

    # 1) triple-backtick fenced SQL
    m = re.search(r"```(?:sql)?\s*(.*?)\s*```", s, flags=re.IGNORECASE | re.DOTALL)
    if m:
        candidate = m.group(1).strip()
        return _finalize_sql(candidate)

    # 2) quoted content after a 'content=' occurrence (common in reprs)
    m2 = re.search(r"content\s*=\s*([rR]?[\"'])(?P<inner>.*?)(\1)", s, flags=re.DOTALL)
    if m2:
        candidate = m2.group("inner").strip()
        # if fenced inside the quoted content, strip again
        m2b = re.search(r"```(?:sql)?\s*(.*?)\s*```", candidate, flags=re.IGNORECASE | re.DOTALL)
        if m2b:
            return _finalize_sql(m2b.group(1))
        return _finalize_sql(candidate)

    # 3) Find first SQL-like keyword (SELECT/ WITH) and take up to last semicolon
    sql_start = re.search(r"\b(select|with)\b", s, flags=re.IGNORECASE)
    if sql_start:
        start_idx = sql_start.start()
        # Find the last semicolon after start_idx
        after = s[start_idx:]
        last_semi = after.rfind(';')
        if last_semi != -1:
            candidate = after[: last_semi + 1 ]
        else:
            candidate = after
        return _finalize_sql(candidate)

    # 4) Fallback: strip triple ticks/backticks/markdown and return what's left
    s_clean = re.sub(r"```", "", s)
    s_clean = s_clean.strip("`\"' \n\r\t")
    return _finalize_sql(s_clean)


def _finalize_sql(candidate: str) -> str:
    """
    Final cleanup: remove surrounding quotes/backticks, normalize whitespace, remove
    stray leading/trailing non-SQL text if obvious, and return stripped string.
    """
    if candidate is None:
        return ""
    # remove surrounding triple quotes/backticks/extra quotes
    candidate = candidate.strip()
    candidate = candidate.strip("`\"'\n\r\t ")
    # collapse excessive internal whitespace to single spaces on each line, but keep newlines
    # keep line breaks but normalize trailing spaces
    lines = [ln.rstrip() for ln in candidate.splitlines()]
    # remove any leading non-SQL token noise (e.g., "Message(...)" left-over)
    # if first non-empty line doesn't start with common SQL keywords, try to find a line that does
    if lines:
        first = next((ln for ln in lines if ln.strip()), "")
        if not re.match(r"^\s*(select|with|insert|update|delete|create|drop)\b", first, flags=re.IGNORECASE):
            # search for a line that looks like SQL
            for i, ln in enumerate(lines):
                if re.match(r"^\s*(select|with)\b", ln, flags=re.IGNORECASE):
                    lines = lines[i:]
                    break
    candidate = "\n".join(lines).strip()
    # final whitespace normalization: ensure single trailing newline removed
    return candidate.strip()

# ----------------------
# Example usage in your code:
# ----------------------
# llm_resp = ... (what you get from ollama.chat or model.chat)
# raw_sql = extract_sql_from_response(llm_resp)
# print("RAW SQL:\n", raw_sql)
def normalize_column_names(sql_text: str) -> str:
    # map short names to actual names used in your DB
    # word-boundary replacements to avoid accidental partial matches
    mappings = {
        r'\bLAT\b': 'latitude',
        r'\blat\b': 'latitude',
        r'\bLNG\b': 'longitude',
        r'\blng\b': 'longitude',
        r'\bLON\b': 'longitude',
        r'\blon\b': 'longitude'
    }
    out = sql_text
    for pat, repl in mappings.items():
        out = re.sub(pat, repl, out, flags=re.IGNORECASE)
    return out

# --- helper: inclusive month list between two dates (handles year wrap) ---
def month_list_between(start_date: date, end_date: date):
    months = []
    y, m = start_date.year, start_date.month
    end_y, end_m = end_date.year, end_date.month
    while (y, m) <= (end_y, end_m):
        months.append((y, m))
        if m == 12:
            m = 1
            y += 1
        else:
            m += 1
    return months



def _extract_numeric_latlon(text):
    """
    Try to extract explicit numeric lat/lon pairs from text.
    Returns (min_lat, max_lat, min_lon, max_lon) or (None, None, None, None)
    If exact lat/lon found, expand by +/-5 degrees (same as your structured function).
    """
    text = str(text)
    # patterns like "15N 60E" or "15N,60E" or "lat 15 lon 60" or "15 60"
    # First try explicit lat/long keywords
    lat_pat = re.search(r'(?:lat(?:itude)?\s*[:=]?\s*)(-?\d+\.?\d*)', text, flags=re.IGNORECASE)
    lon_pat = re.search(r'(?:lon(?:gitude)?\s*[:=]?\s*)(-?\d+\.?\d*)', text, flags=re.IGNORECASE)
    if lat_pat and lon_pat:
        try:
            lat = float(lat_pat.group(1))
            lon = float(lon_pat.group(1))
            return lat - 5.0, lat + 5.0, lon - 5.0, lon + 5.0
        except:
            pass
    # fallback: two numbers that look like lat lon (heuristic)
    nums = re.findall(r'(-?\d{1,3}(?:\.\d+)?)', text)
    if len(nums) >= 2:
        try:
            lat = float(nums[0])
            lon = float(nums[1])
            if -90 <= lat <= 90 and -180 <= lon <= 180:
                return lat - 5.0, lat + 5.0, lon - 5.0, lon + 5.0
        except:
            pass
    return None, None, None, None


def rewrite_query_with_history(user_query, session_messages, model=None, qwen_model_name=model, max_history_turns=5):
    if not session_messages:
        return user_query

    # Build history_text similar to your original logic
    history_parts = []
    for msg in session_messages[-max_history_turns:]:
        role = "User" if msg.get('role') == 'user' else "Assistant"
        content = msg.get('content', '')
        if msg.get('role') == 'assistant' and isinstance(content, str) and content.strip().startswith('{'):
            content = "[Detailed JSON Response]"
        history_parts.append(f"{role}: {content}")
    history_text = "\n".join(history_parts)

    prompt_system = "You are a helpful assistant that rewrites follow-up questions into standalone queries."
    prompt_user = f"""
        Below is a conversation history and a follow-up question. Re-write the "Follow-up Question" to be a standalone sentence
        that explicitly contains all necessary context (dates, coordinates, float IDs, or other referents) from the history.
        If the follow-up question is already standalone, return it exactly as is.

        History:
        {history_text}

        Follow-up Question: {user_query}

        Standalone Query:
        """

    # Build messages (system + user) for chat-style API
    messages = [
        {"role": "system", "content": prompt_system},
        {"role": "user", "content": prompt_user},
    ]

    try:
        # If a model client object was passed and has chat(), use it
        if model is not None and hasattr(model, "chat"):
            resp = model.chat(model=qwen_model_name, messages=messages, stream=False)
            # Ollama client may return dict-like object
            text = resp.get("message", {}).get("content", "")
        else:
            # Use the top-level ollama helper
            resp = ollama.chat(model=qwen_model_name, messages=messages, stream=False)
            text = resp.get("message", {}).get("content", "")

        if not isinstance(text, str) or not text.strip():
            return user_query

        # Return the rewritten query trimmed and in one line
        return text.strip()
    except Exception as e:
        print(e)
        return user_query

    try:
        # Assuming 'model' is your genai.Client or GenerativeModel instance
        # You might need to adjust the call depending on if you pass the client or the model object
        resp = model.generate_content(prompt)
        return getattr(resp, "text", str(resp)).strip()
    except Exception as e:
        print(f"Error rewriting query: {e}")
        return user_query # Fallback to original if rewriting fails

@app.get("/")
def root():
    return {"message": "Welcome to the Argo Data Dashboard API"}

@app.post("/session")
def create_session_endpoint():
    """
    Create a new Redis-backed session and return session_id.
    """
    sid = sessions.create_session()
    return JSONResponse(content={"session_id": sid})


@app.get("/session/{sid}")
def get_session(sid: str):
    """
    Load an existing session by session_id.
    """
    sess = sessions.load_session(sid)
    if not sess:
        raise HTTPException(status_code=404, detail="Session not found")
    return JSONResponse(content=sess)


@app.get("/argo-data-stream")
def get_data_stream(
    min_long: float = -180,
    max_long: float = 180,
    min_lat: float = -90,
    max_lat: float = 90,
    min_depth: float = 0,
    max_depth: float = 2000,
    start_date: datetime = datetime(2025, 1, 1),
    end_date: datetime = datetime.now(),
):
    # Use the new Arrow streamer
    generator = arrow_streamer(
        min_long, max_long, min_lat, max_lat, min_depth, max_depth, start_date, end_date
    )
    print(generator)
    # Important: Change media_type to stream
    return StreamingResponse(
        generator, 
        media_type="application/vnd.apache.arrow.stream" 
    )    
@app.get("/map_data")
def map_data(min_long: float = -180,
    max_long: float = 180,
    min_lat: float = -90,
    max_lat: float = 90,
    date: datetime = get_local_today()):
    results=[]
    today=get_local_today()
    start_date=today-timedelta(days=7)
    start=month_index_for_date(date)
    '''end=month_index_for_date(today,REF_DATE)
                print(start,end)
                #if start!=end:
                dt=datetime.strptime(date_str, "%Y-%m-%d")
                day_dif=dt.days-monthrange(2025,start)
                for i in range(start,end):'''
    conn = psycopg2.connect(
            dbname=f"floatdata{start}",
            user="postgres",
            password="password",
            host="localhost",
            port="5432",
            connect_timeout=5
        )
    cur=conn.cursor()
    

    for j in range(len(cords_lat) - 1):
        for k in range(len(cords_long) - 1):
            sql = f"""
                SELECT DISTINCT ON (platform_number)
                    platform_number,
                    temp,
                    psal,
                    pres,
                    latitude,
                    longitude,
                    time
                FROM float_data_lat{j+1}_long{k+1}
                WHERE time::timestamp >= %s::timestamp
                  AND latitude BETWEEN %s AND %s
                  AND longitude BETWEEN %s AND %s
                ORDER BY platform_number, time DESC
            """
            cur.execute(
                sql,
                (
                    start_date,
                    min_lat,          # min_lat
                    max_lat,      # max_lat
                    min_long,         # min_long
                    max_long      # max_long
                )
            )
            rows = cur.fetchall()

            # convert each row → dictionary → append to results
            for row in rows:
                results.append({
                    "platform_number": row[0],
                    "temp": row[1],
                    "psal": row[2],
                    "pres": row[3],
                    "latitude": row[4],
                    "longitude": row[5],
                    "time": row[6].isoformat() if isinstance(row[6], datetime) else row[6]
                })
    print(len(results))
    return JSONResponse(content=results)
@app.get("/chatbot")
def chatbot(query: str = Query(..., description="Your question about Argo data"),session_id=None):
    sid = session_id
    if not sid:
        sid = sessions.create_session()
    else:
        if sessions.load_session(sid) is None:
            sid = sessions.create_session()
            
    # 1. Save the raw user message first
    try:
        sessions.add_message(sid, "user", query)
    except Exception as e:
        print(f"[session] failed to save user message: {e}")

    # 2. Load session to get history
    s = sessions.load_session(sid)
    history = s.get("messages", [])

    previous_history = history[:-1] 
    
    # This turns "summarize data for same timeframe" into "summarize Argo data for Jan 1-15"
    query = rewrite_query_with_history(query, previous_history, model)
    
    try:
        classify_res = agents._classify_query(query, model=model)
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Query classification failed: {e}")
    print("classification is ",classify_res)
    
    mode = (classify_res.get("mode") or "general").lower()
    # ROUTING
    if mode == "raw":
        params = classify_res.get("params") or {}
        # Try to read any provided params first (robust keys)
        raw_start = params.get("start_date") or params.get("start")
        raw_end = params.get("end_date") or params.get("end")
        start_date = _parse_date_value(raw_start)
        end_date = _parse_date_value(raw_end)
        print(start_date,end_date)
        # lat/lon numbers from params (if present)
        min_lat = params.get("min_latitude") or params.get("min_lat") or params.get("minLatitude")
        max_lat = params.get("max_latitude") or params.get("max_lat") or params.get("maxLatitude")
        min_lon = params.get("min_longitude") or params.get("min_lon") or params.get("minLongitude")
        max_lon = params.get("max_longitude") or params.get("max_lon") or params.get("maxLongitude")

        # coerce numeric if possible
        def _to_float_or_none(x):
            try:
                return float(x) if x is not None else None
            except:
                return None

        min_lat = _to_float_or_none(min_lat)
        max_lat = _to_float_or_none(max_lat)
        min_lon = _to_float_or_none(min_lon)
        max_lon = _to_float_or_none(max_lon)
        print(min_lat,max_lat,min_lon,max_lon)
        # if any lat/lon missing, try to extract explicit numeric lat/lon from text
        if any(v is None for v in (min_lat, max_lat, min_lon, max_lon)):
            m_min_lat, m_max_lat, m_min_lon, m_max_lon = _extract_numeric_latlon(query)
            if m_min_lat is not None:
                min_lat, max_lat, min_lon, max_lon = m_min_lat, m_max_lat, m_min_lon, m_max_lon

        # if still missing, call the structured extractor tool
        structured = None
        if any(v is None for v in (min_lat, max_lat, min_lon, max_lon)):
            try:
                structured = agents._extract_location_filter_structured(query)
                print(structured)
                if structured:
                    lat_block = structured.get("latitude", {})
                    lon_block = structured.get("longitude", {})
                    if min_lat is None:
                        min_lat = _to_float_or_none(lat_block.get("min") or lat_block.get("min"))
                    if max_lat is None:
                        max_lat = _to_float_or_none(lat_block.get("max") or lat_block.get("max"))
                    if min_lon is None:
                        min_lon = _to_float_or_none(lon_block.get("min") or lon_block.get("min"))
                    if max_lon is None:
                        max_lon = _to_float_or_none(lon_block.get("max") or lon_block.get("max"))
            except Exception:
                structured = None

        # if dates still missing, try to extract from text
        if start_date is None or end_date is None:
            s, e = _extract_dates_from_text(query)
            if s:
                start_date = s
            if e:
                end_date = e

        # final defaults if anything still missing
        if min_lat is None or max_lat is None:
            min_lat, max_lat = -90, 90
        if min_lon is None or max_lon is None:
            min_lon, max_lon = -180, 180
        if start_date is None:
            start_date = REF_DATE
        if end_date is None:
            end_date = get_local_today()

        # normalize / iso
        start_date_iso = start_date.isoformat()
        end_date_iso = end_date.isoformat()

        computed_payload = {
            "start_date": start_date_iso,
            "end_date": end_date_iso,
            "min_latitude": float(min_lat),
            "max_latitude": float(max_lat),
            "min_longitude": float(min_lon),
            "max_longitude": float(max_lon),
            "structured_filters": structured
        }
        print(computed_payload)
        # now ask Qwen to generate a Postgres query using computed_payload
        system_msg = {
            "role": "system",
            "content": (
                "You are an assistant that outputs ONLY valid PostgreSQL SQL.\n"
                "Never explain. Never add markdown. Never add comments.\n"
                "\n"
                "You MUST use the placeholder {table} exactly where the table name should appear.\n"
                "NEVER write an actual table name.\n"
                "\n"
                "IMPORTANT — The 'time' column in all tables is stored as TEXT.\n"
                "Convert it safely into a timestamp using the following expression:\n"
                "  CASE\n"
                "    WHEN time ~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}' THEN time::timestamp\n"
                "    WHEN time ~ '^[0-9]{4}/[0-9]{2}/[0-9]{2}' THEN to_timestamp(time, 'YYYY/MM/DD HH24:MI:SS')\n"
                "    WHEN time ~ '^[0-9]{2}-[0-9]{2}-[0-9]{4}' THEN to_timestamp(time, 'DD-MM-YYYY HH24:MI:SS')\n"
                "    ELSE NULL\n"
                "  END\n"
                "\n"
                "ALWAYS use the above expression instead of time::timestamp.\n"
                "\n"
                "All filtering MUST use the following exact placeholders:\n"
                "   CASE...END BETWEEN %(start_date)s AND %(end_date)s\n"
                "   latitude BETWEEN %(min_latitude)s AND %(max_latitude)s\n"
                "   longitude BETWEEN %(min_longitude)s AND %(max_longitude)s\n"
                "\n"
                "You may generate:\n"
                " - SELECT *\n"
                " - SELECT count(*)\n"
                " - JOIN queries\n"
                " - Subqueries\n"
                " - Aggregations\n"
                "\n"
                "But ALWAYS ensure:\n"
                "  • {table} stays exactly as {table}\n"
                "  • Column names: time, latitude, longitude\n"
                "  • No markdown, no comments, only pure SQL\n"
            )
        }

                

        user_msg = {"role": "user", "content": f"User original: {query}"}
        tool_msg = {
            "role": "tool",
            "name": "computed_params",
            "content": json.dumps(computed_payload)
        }

        sql_prompt = {
            "role": "user",
            "content": (
                "Generate ONE valid PostgreSQL SQL query.\n"
                "1. Table name must be {table}.\n"
                "2. Do NOT use `time::timestamp` directly.\n"
                "3. You MUST use this EXACT code for the time filter:\n"
                "\n"
                "   AND (\n"
                "     CASE\n"
                "       WHEN time ~ '^[0-9]{4}-[0-9]{2}-[0-9]{2}' THEN time::timestamp\n"
                "       WHEN time ~ '^[0-9]{4}/[0-9]{2}/[0-9]{2}' THEN to_timestamp(time, 'YYYY/MM/DD HH24:MI:SS')\n"
                "       ELSE NULL\n"
                "     END\n"
                "   ) BETWEEN %(start_date)s AND %(end_date)s\n"
                "\n"
                "4. Filter latitude and longitude using standard BETWEEN clauses.\n"
                "5. Output ONLY the SQL string."
            )
        }


        messages = [system_msg, user_msg, tool_msg, sql_prompt]
        if model is not None and hasattr(model, "chat"):
            llm_resp = model.chat(model=qwen_model_name, messages=messages, stream=False)
        else:
            llm_resp = ollama.chat(model=qwen_model_name, messages=messages, stream=False)
        sql_text = ""
        sql_text = extract_sql_from_response(llm_resp)
        sql_text = sql_text.encode('utf-8').decode('unicode_escape')  # converts \n → real newline
        sql_text = sql_text.lstrip()  # remove leading whitespace or stray characters
        raw_sql = sql_text.strip()  # sql_text from your LLM extraction
        print(raw_sql)
        if "{table}" not in raw_sql:
            # fallback: try to replace the specific table name if LLM used one literal:
            # (optional) or raise/log an error
            raise ValueError("LLM SQL must include the placeholder {table} where the table name goes.")

        # Normalize common short column names the LLM might have used
        raw_sql = normalize_column_names(raw_sql)

        p_min_lat, p_max_lat = sorted([float(min_lat), float(max_lat)])
        p_min_lon, p_max_lon = sorted([float(min_lon), float(max_lon)])

        params = {
            # Force conversion to datetime.datetime
            "start_date": datetime(start_date.year, start_date.month, start_date.day) if start_date else None,
            "end_date": datetime(end_date.year, end_date.month, end_date.day) if end_date else None,
            
            # Coordinates
            "min_latitude": float(p_min_lat),
            "max_latitude": float(p_max_lat),
            "min_longitude": float(p_min_lon),
            "max_longitude": float(p_max_lon)
        }
        print(params)
        results = []  # collect non-empty results

        # derive months (year-aware) between start_date and end_date inclusive
        months = month_list_between(start_date, end_date)

        # connection cache per (year,month) or just per month (adjust to your DB naming)
        conn_cache = {}

        import time
        start_time=time.time()
        print(months)
        for i in range(1,2):#for (yr, mon) in months:
            # If your DB naming is floatdata{month} only (no year), use mon.
            # Otherwise adapt to f"floatdata{yr}_{mon:02d}" etc.
            dbname = f"floatdata{i}"  # adjust if your naming includes year

            # reuse connection per dbname
            if dbname not in conn_cache:
                conn = connect(dbname=dbname, user="postgres", password="password", host="localhost", port=5432)
                cur = conn.cursor()
                conn_cache[dbname] = (conn, cur)
            else:
                conn, cur = conn_cache[dbname]
            # iterate shards — use 1-based indices to match your table names
            for k in range(len(cords_lat) - 1):
                for j in range(len(cords_long) -1):

                    table_name = f"float_data_lat{k+1}_long{j+1}"
                    try:
                        safe_sql = re.sub(r'\{(\d+(?:,\d*)?)\}', r'{{\1}}', raw_sql)

                        # Now it is safe to format
                        composed = sql.SQL(safe_sql).format(table=sql.Identifier(table_name))
                        print(composed)
                        # Optional: debug print the actual final SQL (mogrify)
                        # print(cur.mogrify(composed.as_string(conn), params).decode())

                        # Execute the composed SQL (psycopg2 accepts Composed objects)
                        cur.execute(composed, params)
                        rows = cur.fetchall()
                        if rows:
                            results.append({"dbname": dbname, "table": table_name, "rows": rows})
                    except Exception as e:
                        print(f"Skipping {dbname}.{table_name}: {e}")
                        continue
            end_time=time.time()
            print(end_time-start_time)
        for conn, cur in conn_cache.values():
            try:
                cur.close()
            except:
                pass
            try:
                conn.close()
            except:
                pass

        # results now contains all non-empty rows grouped by db/table
        final_result = {
            "computed_params": computed_payload,
            "sql_template": raw_sql,
            "results": results
        }
        first_10 = rows[:10] if rows else []
        system_summary = f"""
        Database: {dbname}
        Table: {table_name}
        Total rows fetched: {len(rows) if rows else 0}
        Showing first 10 rows:
        {first_10}
        """

        system_msg = {
            "role": "system",
            "content": system_summary.strip()
        }

        # 2) USER MESSAGE (as required)
        user_msg = {
            "role": "user",
            "content": f"User original: {query}"
        }

        # 3) TOOL MESSAGE (include first 10 rows)
        tool_msg = {
            "role": "tool",
            "content": json.dumps({
                "dbname": dbname,
                "table": table_name,
                "first_10_rows": first_10
            }, default=str)  # default=str prevents errors with datetime objects
        }

        # Final list
        messages = [system_msg, user_msg, tool_msg]
        llm_resp = ollama.chat(model=qwen_model_name, messages=messages, stream=False)
        text = llm_resp["message"]["content"].strip()
        return {"answer":text,"results":results}


    # usage: send final_result back to caller, or execute the SQL with a DB cursor using parameter binding
    # e.g. cur.execute(sql_text, {
    #    "start_date": start_date_iso, "end_date": end_date_iso,
    #    "min_lat": min_lat, "max_lat": max_lat, "min_lon": min_lon, "max_lon": max_lon
    # })
    elif mode == "closest":
        TOOLS = [
            {
                "type": "function",
                "function": {
                    "name": "nearest_point",
                    "description": (
                        "Find the nearest float measurement based on latitude and longitude "
                        "using Haversine distance. Searches across dynamic monthly databases."
                    ),
                    "parameters": {
                        "type": "object",
                        "properties": {
                            "lat": {
                                "type": "number",
                                "description": "Latitude of the target location."
                            },
                            "lon": {
                                "type": "number",
                                "description": "Longitude of the target location."
                            }
                        },
                        "required": ["lat", "lon"]
                    }
                }
            }
        ]

        messages = [
            {
                "role": "system",
                "content": (
                    "you are an agent expert in extracting data from query. "
                    "your job is to extract latitude and longitude from the query "
                    "and give out only the latitude and longitude in json format"
                )
            },
            {
                "role": "system",
                "content": query
            }
        ]

        resp = ollama.chat(
            model=qwen_model_name,
            messages=messages,
            tools=TOOLS
        )
        print(resp)
        #sessions.add_message(sid,"assistant",resp)
        if "tool_calls" in resp["message"]:
            for call in resp["message"]["tool_calls"]:
                tool_name = call["function"]["name"]
                args = call["function"]["arguments"]

                if tool_name == "nearest_point":
                    result = agents.nearest(**args)
                print(result)
                return {"result": result}

    elif mode == "summary":
        if db_collection is None:
            raise HTTPException(status_code=500, detail="Chroma db_collection is not configured.")
        
        try:
            result = agents.summary_agent( 
                query=query,
                db_collection=db_collection,
                llm_model=qwen_model_name,
                classify_result=classify_res,
                n_passages=50  # Fewer passages for summary
            )
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"summary_agent failed: {e}")
        try:
            assistant_text = None
            if isinstance(result, dict) and "answer" in result:
                assistant_text = json.dumps(result["answer"], default=str)
            else:
                assistant_text = str(result)
            sessions.add_message(sid, "assistant", assistant_text)
        except Exception as e:
            print(f"[session] failed to save assistant summary reply: {e}")

        if isinstance(result, dict) and "answer" in result:
            resp = result["answer"]
            if isinstance(resp, dict):
                resp = dict(resp)
                resp["session_id"] = sid
                return JSONResponse(content=resp)
            # Wrap string answer in a dict
            return JSONResponse(content={"answer": resp, "session_id": sid})
        return JSONResponse(content={"session_id": sid, "result": result})


    else:  # general
        # Existing general handler remains the same
        prompt = f"""
        You are an expert oceanographer and data scientist specializing in Argo float data.
        The user is asking a general question about ocean data, Argo floats, or related topics.
        
        Question: {query}
        
        Provide a helpful, informative answer based on your knowledge of:
        - Argo float program and its purpose
        - Oceanographic measurements (temperature, salinity, pressure, biogeochemical parameters)
        - Ocean data analysis techniques
        - Any relevant ocean science concepts
        
        If appropriate, suggest how they could query specific data using this system.
        """

        if model is not None:
            messages = [
                {"role": "system", "content": prompt},
                {"role": "user", "content": query},
            ]
            #try:
            resp = ollama.chat(model=model, messages=messages, stream=False)
            text = resp["message"]["content"].strip()

            # Save assistant reply to session
            try:
                sessions.add_message(sid, "assistant", text)
            except Exception as e:
                print(f"[session] failed to save assistant general reply: {e}")

            return JSONResponse(content={"mode": "general", "result": text, "session_id": sid})
            
        # fallback
        fallback_msg = {
            "mode": "general",
            "message": "No data operation requested. You can ask for nearest floats or data analysis.",
            "session_id": sid
        }

        return JSONResponse(content=fallback_msg)

    
@app.get("/fetch-now")
async def fetch_now(force: bool = False):
    t = get_local_today()
    if force:
        
        start = t - timedelta(days=1)
        end = t
        res = fetch_and_append(start, end)
        print(res)
        if res.get("status") == "ok":
            write_last_fetch(end)
            # Update ChromaDB with the new data
            chroma.update_chroma_with_new_data(start,end,db)
        return JSONResponse(content=res)

    last_date = read_last_fetch()
    if last_date is None:
        last_date = get_local_today() - timedelta(days=1)

        ref = date(2025, 1, 1)
        delta = relativedelta(start_date, ref)
        y_delta=delta.years
        month=delta.months+(y_delta*12)+1

        if month>0:
            conn = psycopg2.connect(
            dbname="postgres",
            user="postgres",
            password="password",
            host="localhost",
            port="5432"
            )
            cur = conn.cursor()
            ref = date(2025, 1, 1)
            delta = relativedelta(start_date, ref)
            y_delta=delta.years
            month=delta.months+(y_delta*12)+1
            
            cur.execute(f"CREATE DATABASE floatdata{month} IF NOT EXISTS")
            cur.close()
            conn.close()
    res = fetch_and_append(last_date, t)
    if res.get("status") == "ok":
        chroma.update_chroma_with_new_data(last_date,t,db)
        write_last_fetch(t)
    return JSONResponse(content=res)

@app.get("/fetch-status")
async def fetch_status():
    last = read_last_fetch()
    return JSONResponse(content={
        "last_fetch_date": last.isoformat() if last else None,
        "csv_exists": os.path.exists(CSV_PATH),
        "chroma_count": db.count() if db else 0
    })

@app.on_event("startup")
async def startup_event():
    global _bg_task, _stop_event
    _stop_event = asyncio.Event()
    _bg_task = asyncio.create_task(periodic_fetch_loop())

@app.on_event("shutdown")
async def shutdown_event():
    global _bg_task, _stop_event
    if _bg_task:
        _stop_event.set()
        await _bg_task
        _bg_task = None

if __name__ == "__main__":
    uvicorn.run("main:app", host="0.0.0.0", port=8000)
