import re
import json
import ast
import traceback
from dateutil.relativedelta import relativedelta
import psycopg2
from datetime import datetime, date ,timedelta
from typing import Optional, List, Dict, Any
from fastapi import HTTPException
import google.generativeai as genai
import calendar
import math
import pandas as pd
import pyarrow as pa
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
model = genai.GenerativeModel('gemini-2.0-flash')
min_long: float = -180
max_long: float = 180
min_lat: float = -90
max_lat: float = 90
min_depth: float = 0
max_depth: float = 2000
start_date: datetime = datetime(2025, 1, 1)
end_date: datetime = datetime.now()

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

    return result

def arrow_streamer(min_long, max_long, min_lat, max_lat, min_depth, max_depth, start_date, end_date):
    # Define schema
    schema = pa.schema([
        ('time', pa.timestamp('us')),
        ('latitude', pa.float64()),
        ('longitude', pa.float64()),
        ('temp', pa.float64()),
        ('psal', pa.float64()),
        ('pres', pa.float64()),
        ('cycle_number', pa.float64()),
        ('platform_number', pa.int64()),
        ('time_qc', pa.int32())
    ])

    # date -> month index calculation (your original approach)
    ref = date(2025, 1, 1)
    d1 = relativedelta(start_date, ref)
    months1 = d1.years * 12 + d1.months + 1

    d2 = relativedelta(end_date, ref)
    months2 = d2.years * 12 + d2.months + 1

    # DB batch fetch size
    DB_FETCH_SIZE = 50000

    cols = ['time', 'latitude', 'longitude', 'temp', 'psal', 'pres',
            'cycle_number', 'platform_number', 'time_qc']
    print(months1,months2)
    for i in range(months1, months2 + 1):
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
                                SELECT time, latitude, longitude, temp, psal, pres, cycle_number, platform_number, time_qc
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

                                # Create DataFrame
                                df_chunk = pd.DataFrame(rows, columns=cols)
                                print(df_chunk)
                                # ensure proper time dtype for Arrow
                                df_chunk['time'] = pd.to_datetime(df_chunk['time'])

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


def _to_date_obj(val: Optional[Any], fallback_date: date) -> date:
    """
    Convert val (datetime/date/string/None) to a `date` object.
    If conversion fails or val is None -> return fallback_date.
    """
    if val is None:
        return fallback_date
    if isinstance(val, date) and not isinstance(val, datetime):
        return val
    if isinstance(val, datetime):
        return val.date()
    s = str(val).strip()
    if not s:
        return fallback_date
    try:
        # isoformat -> datetime -> date
        return datetime.fromisoformat(s).date()
    except Exception:
        pass
    # try common yyyy-mm-dd inside string
    import re
    m = re.search(r"(\d{4}-\d{2}-\d{2})", s)
    if m:
        try:
            return datetime.fromisoformat(m.group(1)).date()
        except Exception:
            pass
    # final fallback
    return fallback_date

# ---------- main raw-mode wrapper that returns a bytes-generator ----------
def raw_agent_stream(
    query: str,
    model = None,
    arrow_streamer_func = None):
    """
    Produce a bytes-stream (Apache Arrow IPC chunks) for a user query.
    - query: natural-language query (passed to _classify_query for extraction)
    - model: optional LLM model passed to _classify_query
    - arrow_streamer_func: your arrow_streamer function (default to global arrow_streamer)
    
    Yields bytes (Arrow IPC streams) that can be directly streamed to a client.
    """
    # pick arrow_streamer from argument or globals
    if arrow_streamer_func is None:
        try:
            arrow_streamer_func = globals()["arrow_streamer"]
        except KeyError:
            # if arrow_streamer missing, yield an error JSON (small) and stop
            err = json.dumps({"error": "arrow_streamer is not available in globals"}).encode("utf-8")
            yield err
            return

    # 1) classify the query (extract params)
    try:
        classify_res = _classify_query(query, model=model)
    except Exception:
        classify_res = {"mode": "raw", "params": {}}

    params = classify_res.get("params", {}) if isinstance(classify_res, dict) else {}

    # 2) determine numeric bounds (use global defaults when None)
    G = globals()
    min_long = params.get("min_longitude")
    if min_long is None:
        min_long = G.get("min_long", -180)
    max_long = params.get("max_longitude")
    if max_long is None:
        max_long = G.get("max_long", 180)
    min_lat = params.get("min_latitude")
    if min_lat is None:
        min_lat = G.get("min_lat", -90)
    max_lat = params.get("max_latitude")
    if max_lat is None:
        max_lat = G.get("max_lat", 90)
    min_depth = params.get("min_depth")
    if min_depth is None:
        min_depth = G.get("min_depth", 0)
    max_depth = params.get("max_depth")
    if max_depth is None:
        max_depth = G.get("max_depth", 2000)

    # try to coerce to numeric -- otherwise fallback to defaults
    try:
        min_long = float(min_long)
        max_long = float(max_long)
        min_lat = float(min_lat)
        max_lat = float(max_lat)
        min_depth = float(min_depth)
        max_depth = float(max_depth)
    except Exception:
        min_long = float(G.get("min_long", -180))
        max_long = float(G.get("max_long", 180))
        min_lat = float(G.get("min_lat", -90))
        max_lat = float(G.get("max_lat", 90))
        min_depth = float(G.get("min_depth", 0))
        max_depth = float(G.get("max_depth", 2000))

    # 3) start/end dates -> convert to date objects
    start_date_fallback = G.get("start_date", datetime(2025,1,1)).date()
    end_date_fallback = G.get("end_date", datetime.now()).date()

    start_date_raw = params.get("start_date") or params.get("start")
    end_date_raw = params.get("end_date") or params.get("end")

    start_date = _to_date_obj(start_date_raw, start_date_fallback)
    end_date = _to_date_obj(end_date_raw, end_date_fallback)

    # Defensive: ensure start_date <= end_date
    if start_date > end_date:
        # swap or fix: swap to be safe
        tmp = start_date
        start_date = end_date
        end_date = tmp

    # 4) Call arrow_streamer and yield whatever it yields
    try:
        # arrow_streamer yields bytes
        for chunk in arrow_streamer_func(
            min_long=min_long,
            max_long=max_long,
            min_lat=min_lat,
            max_lat=max_lat,
            min_depth=min_depth,
            max_depth=max_depth,
            start_date=start_date,
            end_date=end_date
        ):
            # Expecting bytes; if not bytes convert (defensive)
            if isinstance(chunk, bytes):
                yield chunk
            else:
                try:
                    yield bytes(chunk)
                except Exception:
                    # last-resort: stringify and yield as utf-8 bytes
                    yield str(chunk).encode("utf-8")
    except Exception as e:
        # If streaming fails partway, yield a compact JSON error chunk (so client knows)
        err = json.dumps({"error": "streaming failed", "detail": str(e)}).encode("utf-8")
        yield err
        return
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


def _classify_query(q: str, model=None) -> dict:
 
    prompt = f"""
            Classify the following user query into the following categories and extract necessary information from it:

            1. mode: choose ONE of:
               - "raw": user wants raw data, rows, csv, or json
               - "analysis": user wants numerical analysis, plotting, comparisons, 
                             nearest float lookup, trends, or detailed time-series
               - "summary": user wants short semantic answer or overview
               - "general": user wants to talk in general and does not want any data related response.
            2. extract: extract following parameters:
               - "min_latitude" : the minimum latitude if mentioned
               - "max_latitude" : the maximum latitude if mentioned
               - "min_longitude" : the minimum longitude if mentioned
               - "max_longitude" : the maximum longitude if mentioned
               - "min_depth" :  minimum depth if mentioned
               - "max_depth" : max depth if mentioned
               -  "start_date" : start date for search eg march 2025 to june 2025. here 2025-03-01 would be the start date make sure this is in yyyy-mm-dd format and the minimum start date is 2025-01-01
               -  "end_date : end_date for search eg march 2025 to june 2025. here 2025-06-01 would be the end date make sure this is in yyyy-mm-dd format
                if a value is not metioned return null for the respective value

            Respond in JSON only.
            Query: {q}
            """.strip()

    raw_text = None
    try:
        if model is not None:
            resp = model.generate_content(prompt)
            raw_text = getattr(resp, "text", str(resp)).strip()
        else:
            # no model -> fall back to heuristic: treat as general
            raw_text = None
    except Exception:
        raw_text = None

    # defaults (pull from globals if present)
    G = globals()
    defaults = {
        "min_longitude": G.get("min_long", -180),
        "max_longitude": G.get("max_long", 180),
        "min_latitude": G.get("min_lat", -90),
        "max_latitude": G.get("max_lat", 90),
        "min_depth": G.get("min_depth", 0),
        "max_depth": G.get("max_depth", 2000),
        "start_date": G.get("start_date", datetime(2025, 1, 1)),
        "end_date": G.get("end_date", datetime.now()),
    }

    # prepare an empty result shape
    result = {
        "mode": "general",
        "general_type": None,
        "params": {
            "min_latitude": None,
            "max_latitude": None,
            "min_longitude": None,
            "max_longitude": None,
            "min_depth": None,
            "max_depth": None,
            "start_date": None,
            "end_date": None,
        },
    }

    # If we got no LLM output, try some quick local heuristics from the query string itself
    if not raw_text:
        s = q.lower()
        if any(tok in s for tok in ("csv", "json", "rows", "raw data", "download")):
            result["mode"] = "raw"
        elif any(tok in s for tok in ("plot", "trend", "compare", "analysis", "nearest", "time-series", "statistics", "aggregate")):
            result["mode"] = "analysis"
        elif any(tok in s for tok in ("summary", "overview", "short", "explain")):
            result["mode"] = "summary"
        else:
            result["mode"] = "general"
        # attempt to extract bounding numbers/dates directly from q
        for key in result["params"].keys():
            candidate = _extract_with_regex(q, key)
            if candidate is not None:
                if "date" in key:
                    result["params"][key] = _parse_date(candidate)
                else:
                    result["params"][key] = _parse_number(candidate)
    else:
        # Try to parse returned text as JSON
        parsed = None
        # Several attempts because LLMs sometimes return slightly invalid JSON
        try:
            parsed = json.loads(raw_text)
        except Exception:
            try:
                parsed = ast.literal_eval(raw_text)
            except Exception:
                # fallback: try to individually extract keys with regex
                parsed = {}
                # try to extract a free-text general_type (if present)
                gen_match = re.search(r'"?general_type"?\s*[:=]\s*(".*?"|\'.*?\'|[^\n,}]+)', raw_text, flags=re.IGNORECASE)
                if gen_match:
                    parsed["general_type"] = gen_match.group(1).strip().strip('"').strip("'")
                # try mode
                m = re.search(r'mode["\']?\s*[:=]\s*(".*?"|\'.*?\'|\w+)', raw_text, flags=re.IGNORECASE)
                if m:
                    parsed["mode"] = m.group(1).strip().strip('"').strip("'")
                # try to capture "params" block (if exists)
                params_block = None
                m_params = re.search(r'params\s*[:=]\s*(\{[^\}]*\}|[^\n]+)', raw_text, flags=re.IGNORECASE)
                if m_params:
                    params_block = m_params.group(1)
                # whether or not we found a params block, look for individual keys
                for k in result["params"].keys():
                    v = _extract_with_regex(raw_text if params_block is None else params_block, k)
                    if v is not None:
                        parsed.setdefault("params", {})[k] = v

        # fill result from parsed structure (normalize)
        if isinstance(parsed, dict):
            # mode
            mode = parsed.get("mode") or parsed.get("Mode") or parsed.get("MODE")
            if isinstance(mode, str):
                mode = mode.strip().strip('"').strip("'").lower()
                if mode in ("raw", "analysis", "summary", "general"):
                    result["mode"] = mode
                else:
                    # be permissive: map common words
                    if "raw" in mode:
                        result["mode"] = "raw"
                    elif "anal" in mode:
                        result["mode"] = "analysis"
                    elif "summ" in mode:
                        result["mode"] = "summary"
                    else:
                        result["mode"] = "general"

            # general_type free text
            gen = parsed.get("general_type") or parsed.get("general-type") or parsed.get("type")
            if isinstance(gen, str):
                result["general_type"] = gen.strip().strip('"').strip("'")

            # params block
            pblock = parsed.get("params") or parsed.get("parameters") or {}
            if isinstance(pblock, dict):
                for k in result["params"].keys():
                    raw_val = pblock.get(k)
                    if raw_val is None:
                        # maybe the LLM returned strings or other keys
                        # continue to next
                        continue
                    if "date" in k:
                        result["params"][k] = _parse_date(raw_val)
                    else:
                        result["params"][k] = _parse_number(raw_val)
            else:
                # If pblock isn't a dict, it might be a string; try to extract tokens from raw_text above
                for k in result["params"].keys():
                    v = _extract_with_regex(raw_text, k)
                    if v is not None:
                        if "date" in k:
                            result["params"][k] = _parse_date(v)
                        else:
                            result["params"][k] = _parse_number(v)

    # Apply defaults for missing values (use your globals if present)
    apply_defaults_map = {
        "min_longitude": ("min_long", -180),
        "max_longitude": ("max_long", 180),
        "min_latitude": ("min_lat", -90),
        "max_latitude": ("max_lat", 90),
        "min_depth": ("min_depth", 0),
        "max_depth": ("max_depth", 2000),
        "start_date": ("start_date", datetime(2025, 1, 1)),
        "end_date": ("end_date", datetime.now()),
    }

    for p_key, (global_name, fallback) in apply_defaults_map.items():
        val = result["params"].get(p_key)
        if val is None:
            # take from globals if present
            if global_name in G:
                result["params"][p_key] = G[global_name]
            else:
                result["params"][p_key] = fallback

    return result

def _extract_columns_from_query(q: str) -> List[str]:
    ql = q.lower()
    candidates = []
    # common Argo parameters (extend as needed)
    known = ["temp", "temperature", "psal", "salinity", "pres", "pressure", "oxy", "oxygen", "chl", "chlorophyll", "bgc"]
    map_to = {
        "temperature": "temp",
        "temp": "temp",
        "psal": "psal",
        "salinity": "psal",
        "pres": "pres",
        "pressure": "pres",
        "oxy": "oxy",
        "oxygen": "oxy",
        "chl": "chl",
        "chlorophyll": "chl",
        "bgc": "bgc"
    }
    for k in known:
        if re.search(r"\b" + re.escape(k) + r"\b", ql):
            mapped = map_to.get(k, k)
            if mapped not in candidates:
                candidates.append(mapped)
    # default fallback if none found
    if not candidates:
        # pick a sensible default set
        candidates = ["temp", "psal", "pres"]
    return candidates

def _to_date_safe(val: Any) -> Optional[date]:
    if val is None:
        return None
    if isinstance(val, date) and not isinstance(val, datetime):
        return val
    if isinstance(val, datetime):
        return val.date()
    s = str(val)
    try:
        # ISO or common formats
        return datetime.fromisoformat(s).date()
    except Exception:
        try:
            return datetime.strptime(s, "%Y-%m-%d").datstart_date,end_date,min_lat,min_lon,e()
        except Exception:
            # try to extract yyyy-mm-dd inside string
            m = re.search(r"(\d{4}-\d{2}-\d{2})", s)
            if m:
                return datetime.fromisoformat(m.group(1)).date()
    return None

def _small_df_preview(df: pd.DataFrame, n: int = 5) -> List[Dict[str, Any]]:
    if df is None or df.empty:
        return []
    preview = df.head(n).copy()
    # convert datetimes to iso strings
    if "time" in preview.columns:
        preview['time'] = pd.to_datetime(preview['time']).dt.strftime('%Y-%m-%dT%H:%M:%S')
    return preview.to_dict(orient="records")


def _parse_date_from_query(q: str):
    """Return a tuple (start_iso, end_iso) or (None, None). Supports exact dates and 'Month YYYY'."""
    q = q.strip()
    # exact date formats
    date_patterns = [
        r'(\d{4}-\d{2}-\d{2})',       # 2023-03-15
        r'(\d{2}-\d{2}-\d{4})',       # 15-03-2023
        r'(\d{1,2}/\d{1,2}/\d{4})',   # 3/15/2023 or 15/3/2023
    ]
    for p in date_patterns:
        m = re.search(p, q)
        if m:
            try:
                dt = pd.to_datetime(m.group(1), dayfirst=False)
                iso = dt.strftime('%Y-%m-%d')
                return iso, iso
            except Exception:
                try:
                    dt = pd.to_datetime(m.group(1), dayfirst=True)
                    iso = dt.strftime('%Y-%m-%d')
                    return iso, iso
                except Exception:
                    pass

    # Month Year like "March 2023"
    month_name_re = r'\b(' + '|'.join(calendar.month_name[1:]) + r')\s+(\d{4})\b'
    m = re.search(month_name_re, q, flags=re.IGNORECASE)
    if m:
        try:
            month = list(calendar.month_name).index(m.group(1).capitalize())
            year = int(m.group(2))
            start = date(year, month, 1)
            # end = last day of month
            next_month = start + relativedelta(months=1)
            end = next_month - timedelta(days=1)
            return start.isoformat(), end.isoformat()
        except Exception:
            pass

    return None, None


def _parse_latlon_from_query(q: str):
    """
    Try to find a lat,lon pair in the query (decimal degrees).
    Returns (lat, lon) or (None, None).
    Understands patterns like: 'lat 12.34 lon 56.78' or '12.34,56.78'.
    Also handles keyword 'equator' -> return special flag ('equator', None)
    """
    q = q.lower()
    if "equator" in q:
        return ("equator", None)

    # look for two decimal numbers separated by comma or space
    m = re.search(r'(-?\d+(?:\.\d+)?)\s*[, ]\s*(-?\d+(?:\.\d+)?)', q)
    if m:
        try:
            lat = float(m.group(1))
            lon = float(m.group(2))
            # some queries might give lon,lat order; do simple heuristics:
            if abs(lat) > 90 and abs(lon) <= 90:
                # likely swapped
                lat, lon = lon, lat
            return lat, lon
        except Exception:
            pass

    # explicit lat/long labels
    m2 = re.search(r'lat(?:itude)?\s*[:=]?\s*(-?\d+(?:\.\d+)?)', q)
    m3 = re.search(r'lon(?:g(?:itude)?)?\s*[:=]?\s*(-?\d+(?:\.\d+)?)', q)
    if m2 and m3:
        try:
            return float(m2.group(1)), float(m3.group(1))
        except Exception:
            pass

    return None, None


def _fetch_rows_from_metadata(meta: dict, limit: int = 1000):
    """
    Given a profile metadata dict (with db_name, table, row_ids, platform_number, cycle_number),
    fetch raw rows from Postgres and return list[dict].
    """
    try:
        dbname = meta.get("db_name")
        table = meta.get("table")
        if not dbname or not table:
            return []

        conn = psycopg2.connect(
            dbname=dbname,
            user="postgres",
            password="password",
            host="localhost",
            port="5432",
            connect_timeout=5
        )
    except Exception as e:
        print(f"[_fetch_rows] cannot connect to {meta.get('db_name')}: {e}")
        return []

    try:
        with conn.cursor() as cur:
            # prefer row_ids pointer
            row_ids = meta.get("row_ids")
            if isinstance(row_ids, dict) and "min" in row_ids and "max" in row_ids:
                cur.execute(f"SELECT * FROM {table} WHERE id BETWEEN %s AND %s ORDER BY time LIMIT %s", (row_ids["min"], row_ids["max"], limit))
                rows = cur.fetchall()
                cols = [d[0] for d in cur.description]
                return [dict(zip(cols, r)) for r in rows]

            if isinstance(row_ids, list) and row_ids:
                # if list large, limit
                ids = row_ids[:1000]
                cur.execute(f"SELECT * FROM {table} WHERE id = ANY(%s) ORDER BY time LIMIT %s", (ids, limit))
                rows = cur.fetchall()
                cols = [d[0] for d in cur.description]
                return [dict(zip(cols, r)) for r in rows]

            # fallback to platform+cycle
            platform = meta.get("platform_number") or meta.get("platform")
            cycle = meta.get("cycle_number") or meta.get("cycle")
            if platform is not None and cycle is not None:
                cur.execute(f"SELECT * FROM {table} WHERE platform_number=%s AND cycle_number=%s ORDER BY time LIMIT %s", (platform, cycle, limit))
                rows = cur.fetchall()
                cols = [d[0] for d in cur.description]
                return [dict(zip(cols, r)) for r in rows]

            # last resort: return nothing (avoid full table scan)
            return []
    except Exception as e:
        print(f"[_fetch_rows] error querying table {table} in {meta.get('db_name')}: {e}")
        return []
    finally:
        conn.close()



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
        and_filters.append({"latitude": {"$gte": min_lat}})
        and_filters.append({"latitude": {"$lte": max_lat}})
        and_filters.append({"longitude": {"$gte": min_lon}})
        and_filters.append({"longitude": {"$lte": max_long}})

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

        return output

    except Exception as e:
        print(f"Error in get_relevant_passage: {e}")
        import traceback
        traceback.print_exc()
        return []



def _create_bounding_box(lat: float, lon: float, radius_km: float = 500):
    """Create a bounding box around a point for approximate geo-filtering."""
    # Approximate conversion: 1 degree ≈ 111 km
    lat_delta = radius_km / 111
    lon_delta = radius_km / (111 * abs(math.cos(math.radians(lat))))
    
    return {
        "lat_min": lat - lat_delta,
        "lat_max": lat + lat_delta,
        "lon_min": lon - lon_delta,
        "lon_max": lon + lon_delta
    }


def _filter_by_parameters(results, parameter_filter):
    """Post-filter results based on parameter mentions."""
    if not results or not results.get("documents"):
        return results
    
    filtered_docs = []
    filtered_metas = []
    filtered_ids = []
    filtered_dists = []
    
    for i, doc in enumerate(results["documents"][0]):
        doc_lower = doc.lower()
        
        # Check if document mentions any of the requested parameters
        param_matched = False
        if "salinity" in parameter_filter and ("salinity" in doc_lower or "psal" in doc_lower):
            param_matched = True
        elif "temperature" in parameter_filter and ("temperature" in doc_lower or "temp" in doc_lower):
            param_matched = True
        elif "pressure" in parameter_filter and ("pressure" in doc_lower or "pres" in doc_lower or "dbar" in doc_lower):
            param_matched = True
        elif "bgc" in parameter_filter:
            bgc_keywords = ["oxygen", "nitrate", "chlorophyll", "ph", "bgc"]
            if any(keyword in doc_lower for keyword in bgc_keywords):
                param_matched = True
        elif "profile" in parameter_filter:
            # For profile queries, all documents are relevant
            param_matched = True
        
        if param_matched:
            filtered_docs.append(doc)
            if results.get("metadatas"):
                filtered_metas.append(results["metadatas"][0][i])
            if results.get("ids"):
                filtered_ids.append(results["ids"][0][i])
            if results.get("distances"):
                filtered_dists.append(results["distances"][0][i])
    
    # Reconstruct results dict
    filtered_results = {"documents": [filtered_docs]}
    if filtered_metas:
        filtered_results["metadatas"] = [filtered_metas]
    if filtered_ids:
        filtered_results["ids"] = [filtered_ids]
    if filtered_dists:
        filtered_results["distances"] = [filtered_dists]
    
    return filtered_results


def _calculate_distance(lat1: float, lon1: float, lat2: float, lon2: float):
    """Calculate approximate distance between two coordinates in km."""
    # Haversine formula
    R = 6371  # Earth's radius in km
    
    lat1_rad = math.radians(lat1)
    lon1_rad = math.radians(lon1)
    lat2_rad = math.radians(lat2)
    lon2_rad = math.radians(lon2)
    
    dlat = lat2_rad - lat1_rad
    dlon = lon2_rad - lon1_rad
    
    a = math.sin(dlat/2)**2 + math.cos(lat1_rad) * math.cos(lat2_rad) * math.sin(dlon/2)**2
    c = 2 * math.atan2(math.sqrt(a), math.sqrt(1-a))
    
    return R * c


# You'll also need to add this function that's referenced in your code:
def _make_json_safe(val):
    """Make a value JSON safe - handle NaN, Infinity, etc."""
    if val is None:
        return None
    if isinstance(val, (int, float)):
        if math.isnan(val):
            return None
        if math.isinf(val):
            return None
    if isinstance(val, (pd.Timestamp, datetime, date)):
        return val.isoformat()
    if hasattr(val, 'isoformat'):
        return val.isoformat()
    return val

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


def summary_agent(start_date,end_date,min_lat,min_lon,max_lat,max_lon,query: str,db_collection,llm_model = None,classify_result: Optional[Dict] = None,n_passages: int = 10) -> Dict[str, Any]:
    """
    Agent that retrieves relevant passages from vector DB and uses LLM for summarization.
    No time series analysis is performed.
    """
    try:
        if classify_result is None:
            try:
                classify_result = _classify_query(query, model=llm_model)
            except Exception:
                classify_result = {"mode": "summary", "params": {}}

        # --- Fetch relevant passages from Chroma ---
        passages = []
        try:
            passages = get_relevant_passage(start_date,end_date,min_lat,min_lon,max_lat,max_lon,
                query=query, 
                db_collection=db_collection, 
                n_results=n_passages
            )
        except Exception as e_get:
            passages_error = str(e_get)
            passages = []
        else:
            passages_error = None

        # --- Generate summary using LLM ---
        summary_text = None
        if llm_model is not None and passages:
            try:
                # Prepare context from passages
                passages_context = []
                for i, p in enumerate(passages[:5], 1):  # Limit to top 5 for context
                    passages_context.append(
                        f"Passage {i}:\n{p.get('document', '')[:1000]}"
                    )
                
                passages_text = "\n\n".join(passages_context)
                
                prompt = f"""
                You are an expert oceanographer and data scientist specializing in Argo float data.
                Based on the following relevant passages retrieved from the Argo database, 
                provide a comprehensive summary answering the user's question.
                
                USER QUESTION: {query}
                
                RELEVANT PASSAGES:
                {passages_text}
                
                Provide a well-structured summary that:
                1. Directly answers the user's question using information from the passages
                2. Cites specific facts or data points from the passages
                3. Highlights any limitations or gaps in the information available
                4. Suggests how to get more specific data if needed
                
                Keep the summary concise but informative (3-5 paragraphs).
                """
                
                resp = llm_model.generate_content(prompt)
                summary_text = getattr(resp, "text", str(resp)).strip()
            except Exception as e:
                summary_text = None
                print(f"LLM summarization failed: {e}")

        # Fallback template summary if LLM fails
        if not summary_text:
            s_lines = []
            s_lines.append(f"Query: {query}")
            s_lines.append(f"Retrieved {len(passages)} relevant passage(s) from the Argo database.")
            
            if passages:
                s_lines.append("Top passages contain information about:")
                for i, p in enumerate(passages[:3], 1):
                    metadata = p.get('metadata', {})
                    doc_preview = p.get('document', '')[:200] + "..." if len(p.get('document', '')) > 200 else p.get('document', '')
                    s_lines.append(f"  {i}. {metadata.get('source', 'Unknown')}: {doc_preview}")
            else:
                s_lines.append("No relevant passages found for this query.")
            
            summary_text = "\n".join(s_lines)

        # --- Package results ---
        answer = {
            "summary": summary_text,
            "passages": [
                {
                    "text": p.get("document", "")[:500],
                    "metadata": p.get("metadata", {}),
                    "score": p.get("distance", 0.0),
                    "has_more": len(p.get("document", "")) > 500
                }
                for p in passages[:10]  # Return all passages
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
        import traceback
        traceback.print_exc()
        return {"error": f"summary_agent failed: {e}"}


def analysis_agent(
    query: str,
    llm_model = None,
    classify_result: Optional[Dict] = None,
    columns: Optional[List[str]] = None,
    timeseries_chunk_size: int = 50000,
    forecast_steps: int = 0,
    freq: str = "D",
    agg: str = "mean") -> Dict[str, Any]:
    """
    Agent that performs time series analysis and forecasting on Argo data.
    No vector DB retrieval is performed.
    """
    try:
        if classify_result is None:
            try:
                classify_result = _classify_query(query, model=llm_model)
            except Exception:
                classify_result = {"mode": "analysis", "params": {}}

        params = classify_result.get("params", {}) if isinstance(classify_result, dict) else {}
        
        # Normalize parameters
        start_date_val = params.get("start_date") or params.get("start")
        end_date_val = params.get("end_date") or params.get("end")

        start_date_parsed = _to_date_safe(start_date_val) or globals().get("start_date", datetime(2025,1,1)).date()
        end_date_parsed = _to_date_safe(end_date_val) or globals().get("end_date", datetime.now()).date()

        # Bounding box defaults
        G = globals()
        min_long = params.get("min_longitude") or G.get("min_long", -180)
        max_long = params.get("max_longitude") or G.get("max_long", 180)
        min_lat = params.get("min_latitude") or G.get("min_lat", -90)
        max_lat = params.get("max_latitude") or G.get("max_lat", 90)
        min_depth = params.get("min_depth") if params.get("min_depth") is not None else G.get("min_depth", 0)
        max_depth = params.get("max_depth") if params.get("max_depth") is not None else G.get("max_depth", 2000)

        # Ensure numeric types
        try:
            min_long = float(min_long)
            max_long = float(max_long)
            min_lat = float(min_lat)
            max_lat = float(max_lat)
            min_depth = float(min_depth)
            max_depth = float(max_depth)
        except Exception:
            min_long, max_long = G.get("min_long", -180), G.get("max_long", 180)
            min_lat, max_lat = G.get("min_lat", -90), G.get("max_lat", 90)
            min_depth, max_depth = G.get("min_depth", 0), G.get("max_depth", 2000)

        # --- Decide which timeseries columns to fetch ---
        if columns is None:
            columns = _extract_columns_from_query(query)

        # --- Fetch timeseries data from Postgres ---
        df = None
        df = fetch_timeseries_from_postgres(
            columns=columns,
            start_date=start_date_parsed,
            end_date=end_date_parsed,
            min_long=min_long, max_long=max_long,
            min_lat=min_lat, max_lat=max_lat,
            min_depth=min_depth, max_depth=max_depth,
            chunk_size=timeseries_chunk_size
        )

        # --- Run timeseries aggregation & forecasting ---
        print(df.head())
        timeseries_analysis = {}
        if df is not None and not df.empty:
            timeseries_analysis = time_series_aggregate_and_forecast_multi(
                df=df,
                columns=columns,
                freq=freq,
                agg=agg,
                forecast_steps=forecast_steps
            )
        else:
            timeseries_analysis = {
                "error": "No data found for the given parameters",
                "meta": {
                    "original_points": 0,
                    "start": None,
                    "end": None
                },
                "columns": {}
            }

        # --- Generate analysis using LLM ---
        analysis_text = None
        if llm_model is not None and timeseries_analysis and 'error' not in timeseries_analysis:
            try:
                # Prepare context from timeseries analysis
                meta = timeseries_analysis.get("meta", {})
                column_analyses = timeseries_analysis.get("columns", {})
                
                analysis_context = {
                    "query": query,
                    "time_range": f"{meta.get('start')} to {meta.get('end')}",
                    "data_points": meta.get("original_points", 0),
                    "aggregated_points": meta.get("aggregated_points", 0),
                    "columns_analyzed": list(column_analyses.keys()),
                }
                
                # Add specific column statistics
                for col_name, col_data in column_analyses.items():
                    if isinstance(col_data, dict):
                        stats = col_data.get("stats", {})
                        analysis_context[f"{col_name}_stats"] = {
                            "mean": stats.get("mean"),
                            "min": stats.get("min"),
                            "max": stats.get("max"),
                            "trend": stats.get("trend_direction", "stable"),
                            "has_forecast": bool(col_data.get("forecast")),
                            "forecast_steps": forecast_steps
                        }
                
                prompt = f"""
                You are an expert oceanographer and data scientist analyzing Argo float time series data.
                Based on the following time series analysis results, provide an expert interpretation
                that directly answers the user's question.
                
                USER QUESTION: {query}
                
                TIME SERIES ANALYSIS RESULTS:
                {json.dumps(analysis_context, default=str, indent=2)}
                
                Provide a detailed analysis that:
                1. Summarizes the key patterns and trends in the data
                2. Highlights any significant changes or anomalies
                3. Relates the findings to oceanographic processes
                4. Discusses the implications of any forecasts made
                5. Notes limitations of the analysis (e.g., data gaps, spatial coverage)
                
                If forecasting was performed, discuss the reliability and implications of the forecasts.
                """
                
                resp = llm_model.generate_content(prompt)
                analysis_text = getattr(resp, "text", str(resp)).strip()
            except Exception as e:
                analysis_text = None
                print(f"LLM analysis failed: {e}")

        # Fallback template analysis if LLM fails
        if not analysis_text:
            s_lines = []
            s_lines.append(f"Query: {query}")
            s_lines.append(f"Time series analysis for parameters:")
            s_lines.append(f"  - Time range: {start_date_parsed} to {end_date_parsed}")
            s_lines.append(f"  - Region: Longitude [{min_long}, {max_long}], Latitude [{min_lat}, {max_lat}]")
            s_lines.append(f"  - Depth: [{min_depth}m, {max_depth}m]")
            
            meta = timeseries_analysis.get("meta", {})
            if 'error' in timeseries_analysis:
                s_lines.append(f"Error: {timeseries_analysis['error']}")
            else:
                s_lines.append(f"Data points: {meta.get('original_points', 0)} raw, {meta.get('aggregated_points', 0)} aggregated")
                
                for col_name, col_data in timeseries_analysis.get("columns", {}).items():
                    if isinstance(col_data, dict):
                        stats = col_data.get("stats", {})
                        s_lines.append(f"Column '{col_name}': Mean={stats.get('mean', 'N/A')}, Min={stats.get('min', 'N/A')}, Max={stats.get('max', 'N/A')}")
            
            analysis_text = "\n".join(s_lines)

        # --- Package results ---
        answer = {
            "analysis": analysis_text,
            "timeseries_analysis": timeseries_analysis,
            "parameters": {
                "time_range": {"start": str(start_date_parsed), "end": str(end_date_parsed)},
                "region": {
                    "longitude": [min_long, max_long],
                    "latitude": [min_lat, max_lat],
                    "depth": [min_depth, max_depth]
                },
                "forecast_steps": forecast_steps,
                "aggregation": {"frequency": freq, "method": agg}
            }
        }

        raw = {
            "classify_result": classify_result,
            "timeseries_preview": _small_df_preview(df, n=5) if df is not None else [],
            "dataframe_shape": df.shape if df is not None else "No data"
        }

        return {"answer": answer, "raw": raw}

    except Exception as e:
        import traceback
        traceback.print_exc()
        return {"error": f"analysis_agent failed: {e}"}
