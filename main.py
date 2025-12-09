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
from typing import List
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
    # Arrow schema - only include columns that exist in your tables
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
        'cycle_number', 'platform_number', 'time_qc'
    ]

    print(months1, months2)
    for i in range(months1, months2 + 1):
        if i < 1:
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
                                       cycle_number, platform_number, time_qc
                                  FROM {table}
                                 WHERE longitude BETWEEN %s AND %s
                                   AND latitude BETWEEN %s AND %s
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

                                # Add missing QC columns as defaults
                                df_chunk['pres_qc'] = 1
                                df_chunk['psal_qc'] = 1
                                df_chunk['temp_qc'] = 1
                                df_chunk['data_mode'] = 'R'  # or whatever default you want

                                # Create a fresh sink + writer per chunk (self-contained IPC stream)
                                sink = pa.BufferOutputStream()
                                with pa.ipc.new_stream(sink, schema) as writer:
                                    batch = pa.RecordBatch.from_pandas(df_chunk, schema=schema, preserve_index=False)
                                    writer.write_batch(batch)

                                # Get bytes and yield (header + batch). Safe: sink/writer already closed.
                                yield sink.getvalue().to_pybytes()

                    except Exception as e_table:
                        print(f"Error streaming table {table} (month {i}): {e_table}")
                        continue

            conn.close()

        except Exception as e_db:
            print(f"Error connecting/streaming month {i}: {e_db}")
            continue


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
    results = []
    today = get_local_today()
    start_date = today - timedelta(days=7)
    start = month_index_for_date(date)
    conn = None
    cur = None

    try:
        conn = psycopg2.connect(
            dbname=f"floatdata{start}",
            user="postgres",
            password="password",
            host="localhost",
            port="5432",
            connect_timeout=5
        )
        cur = conn.cursor()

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
                cur.execute(sql, (start_date, min_lat, max_lat, min_long, max_long))
                rows = cur.fetchall()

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
    except Exception as e:
        print(f"Database error: {e}")
        return JSONResponse(content=[], status_code=500)
    finally:
        if cur:
            cur.close()
        if conn:
            conn.close()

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
        generator = arrow_streamer(
        min_long, max_long, min_lat, max_lat, min_depth, max_depth, start_date, end_date
        )
        print(generator)
        # Important: Change media_type to stream
        return StreamingResponse(
            generator, 
            media_type="application/vnd.apache.arrow.stream" 
        )
    elif mode == "closest":
        TOOLS=[
            {
                "type": "function",
                "function": {
                    "name": "nearest_point",
                    "description": "Find the nearest float measurement based on latitude and longitude using Haversine distance. Searches across dynamic monthly databases.",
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
        messages=[
        {"role":"system","content":"you are an agent expert in extracting data from query. your job is to extract latitude and longitude from the query and give out only the latitutde and longitude in json format"},
        {"role":"system","content":query}
        ] 
        resp=ollama.chat(
            model=qwen_model_name,
            messages=messages,
            tools=TOOLS
        )

        if "tool_calls" in resp["message"]:
            for call in resp["message"]["tool_calls"]:
                tool_name = call["function"]["name"]
                args = call["function"]["arguments"]
                
                if tool_name == "nearest_point":
                    result = agents.nearest(**args)
        return {"result":result}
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
