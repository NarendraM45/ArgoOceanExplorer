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





def get_relevant_passage(query: str, db_collection, n_results: int = 10):
    """
    Enhanced query function for Argo float data that can handle:
    1. Location queries (equator, specific regions, coordinates)
    2. Time range queries (March 2023, last 6 months, etc.)
    3. Parameter-specific queries (salinity, temperature, BGC parameters)
    4. Location proximity queries (nearest floats to a location)
    
    Returns: List of dictionaries with document text, metadata, and distance scores
    """
    try:
        # Initialize filter conditions
        where_conditions = {}
        
        # --- 1. Extract date information from query ---
        date_filter = _extract_date_filter(query)
        if date_filter:
            where_conditions.update(date_filter)
        
        # --- 2. Extract location information from query ---
        location_filter = _extract_location_filter(query)
        if location_filter:
            where_conditions.update(location_filter)
        
        # --- 3. Extract parameter information ---
        parameter_filter = _extract_parameter_filter(query)
        
        # --- 4. Handle location proximity queries ---
        location_coords = _extract_coordinates(query)
        
        # --- 5. Build query ---
        if location_coords:
            # For "nearest to location" queries, use distance-based search
            lat, lon = location_coords
            # Create a location embedding or use metadata filtering
            # Chroma doesn't support geo-spatial queries natively, so we approximate
            # by filtering to a bounding box and letting semantic search rank
            bbox = _create_bounding_box(lat, lon, radius_km=500)
            if "latitude" not in where_conditions:
                where_conditions["latitude"] = {"$gte": bbox["lat_min"], "$lte": bbox["lat_max"]}
            if "longitude" not in where_conditions:
                where_conditions["longitude"] = {"$gte": bbox["lon_min"], "$lte": bbox["lon_max"]}
            
            # Add location context to query for better semantic matching
            enhanced_query = f"{query} near latitude {lat:.2f} longitude {lon:.2f}"
            results = db_collection.query(
                query_texts=[enhanced_query],
                n_results=n_results,
                where=where_conditions if where_conditions else None
            )
        else:
            # Regular semantic search
            results = db_collection.query(
                query_texts=[query],
                n_results=n_results,
                where=where_conditions if where_conditions else None
            )
        
        # --- 6. Post-process results for parameter filtering ---
        filtered_results = _filter_by_parameters(results, parameter_filter) if parameter_filter else results
        
        # --- 7. Format and return results ---
        if filtered_results and "documents" in filtered_results and filtered_results["documents"]:
            formatted_results = []
            documents = filtered_results["documents"][0]
            metadatas = filtered_results.get("metadatas", [[]])[0] or []
            distances = filtered_results.get("distances", [[]])[0] or []
            ids = filtered_results.get("ids", [[]])[0] or []
            
            for i, (doc, meta, dist, doc_id) in enumerate(zip(
                documents, 
                metadatas, 
                distances, 
                ids
            )):
                # Calculate approximate distance if we have coordinates
                approx_distance_km = None
                if location_coords and meta and "latitude" in meta and "longitude" in meta:
                    try:
                        approx_distance_km = _calculate_distance(
                            location_coords[0], location_coords[1],
                            float(meta["latitude"]), float(meta["longitude"])
                        )
                    except:
                        pass
                
                formatted_results.append({
                    "text": doc,
                    "metadata": meta,
                    "distance_score": dist,
                    "id": doc_id,
                    "approx_distance_km": approx_distance_km
                })
            
            # Sort by approximate distance for location queries
            if location_coords:
                formatted_results.sort(key=lambda x: x["approx_distance_km"] or float('inf'))
            
            return formatted_results
            
        return []
        
    except Exception as e:
        print(f"Error in get_relevant_passage: {e}")
        import traceback
        traceback.print_exc()
        return []


# Helper functions for the main query function

def _extract_date_filter(query: str):
    """Extract date filters from natural language queries."""
    query_lower = query.lower()
    today = datetime.now().date()
    
    # Patterns for relative dates
    if "last 6 months" in query_lower:
        six_months_ago = today - timedelta(days=180)
        return {"date": {"$gte": six_months_ago.isoformat()}}
    
    if "last year" in query_lower:
        last_year = today - timedelta(days=365)
        return {"date": {"$gte": last_year.isoformat()}}
    
    if "last month" in query_lower:
        last_month = today - timedelta(days=30)
        return {"date": {"$gte": last_month.isoformat()}}
    
    # Month-year patterns
    month_patterns = {
        "january": "01", "february": "02", "march": "03", "april": "04",
        "may": "05", "june": "06", "july": "07", "august": "08",
        "september": "09", "october": "10", "november": "11", "december": "12"
    }
    
    for month_name, month_num in month_patterns.items():
        if month_name in query_lower:
            # Look for year pattern
            year_match = re.search(r'20\d{2}', query)
            year = year_match.group() if year_match else str(today.year)
            start_date = f"{year}-{month_num}-01"
            
            # Calculate end date (last day of month)
            if month_num == "12":
                end_date = f"{year}-12-31"
            else:
                next_month = int(month_num) + 1
                end_date = f"{year}-{next_month:02d}-01"
                # Get last day of month by subtracting 1 day from next month
                end_dt = datetime.strptime(end_date, "%Y-%m-%d") - timedelta(days=1)
                end_date = end_dt.strftime("%Y-%m-%d")
            
            return {"date": {"$gte": start_date, "$lte": end_date}}
    
    # Specific date patterns
    date_patterns = [
        r'\d{2}-\d{2}-20\d{2}',
        r'20\d{2}-\d{2}-\d{2}',
        r'\d{1,2}/\d{1,2}/20\d{2}',
    ]
    
    for pattern in date_patterns:
        matches = re.findall(pattern, query)
        if matches:
            try:
                dates = [pd.to_datetime(match).strftime('%Y-%m-%d') for match in matches]
                if len(dates) == 1:
                    return {"date": {"$eq": dates[0]}}
                elif len(dates) == 2:
                    return {"date": {"$gte": dates[0], "$lte": dates[1]}}
            except:
                pass
    
    return None


def _extract_location_filter(query: str):
    """Extract location filters from query."""
    query_lower = query.lower()
    conditions = {}
    
    # Region-based filters
    if "equator" in query_lower or "equatorial" in query_lower:
        conditions["latitude"] = {"$gte": -5, "$lte": 5}
    
    if "arabian sea" in query_lower:
        conditions["latitude"] = {"$gte": 10, "$lte": 25}
        conditions["longitude"] = {"$gte": 50, "$lte": 70}
    
    if "atlantic" in query_lower:
        conditions["longitude"] = {"$gte": -70, "$lte": 20}
    
    if "pacific" in query_lower:
        if "north" in query_lower:
            conditions["latitude"] = {"$gte": 0, "$lte": 90}
            conditions["longitude"] = {"$gte": 120, "$lte": -120}
        elif "south" in query_lower:
            conditions["latitude"] = {"$gte": -90, "$lte": 0}
            conditions["longitude"] = {"$gte": 120, "$lte": -120}
        else:
            conditions["longitude"] = {"$gte": 120, "$lte": -120}
    
    if "indian ocean" in query_lower:
        conditions["latitude"] = {"$gte": -60, "$lte": 30}
        conditions["longitude"] = {"$gte": 20, "$lte": 120}
    
    # Hemisphere filters
    if "northern hemisphere" in query_lower or "north of" in query_lower:
        conditions["latitude"] = {"$gte": 0, "$lte": 90}
    
    if "southern hemisphere" in query_lower or "south of" in query_lower:
        conditions["latitude"] = {"$gte": -90, "$lte": 0}
    
    # Coordinate patterns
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
            conditions["latitude"] = {"$gte": lat - 5, "$lte": lat + 5}
            conditions["longitude"] = {"$gte": lon - 5, "$lte": lon + 5}
        except:
            pass
    
    return conditions if conditions else None


def _extract_parameter_filter(query: str):
    """Extract which parameters are being queried."""
    query_lower = query.lower()
    parameters = {
        "salinity": ["salinity", "psal"],
        "temperature": ["temperature", "temp"],
        "pressure": ["pressure", "pres", "depth"],
        "bgc": ["bgc", "biogeochemical", "oxygen", "nitrate", "chlorophyll", "ph"],
        "profile": ["profile", "vertical"],
    }
    
    found_params = []
    for param_name, keywords in parameters.items():
        if any(keyword in query_lower for keyword in keywords):
            found_params.append(param_name)
    
    return found_params if found_params else None


def _extract_coordinates(query: str):
    """Extract specific coordinates from query for proximity search."""
    # Look for coordinate pairs
    coord_patterns = [
        r'(-?\d+\.?\d*)[°\s]*[NSns]?\s*[,;]\s*(-?\d+\.?\d*)[°\s]*[EWew]?',
        r'lat\s*(-?\d+\.?\d*)\s*lon\s*(-?\d+\.?\d*)',
        r'latitude\s*(-?\d+\.?\d*)\s*longitude\s*(-?\d+\.?\d*)',
    ]
    
    for pattern in coord_patterns:
        match = re.search(pattern, query, re.IGNORECASE)
        if match:
            try:
                lat = float(match.group(1))
                lon = float(match.group(2))
                return (lat, lon)
            except:
                pass
    
    return None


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
def split_date_ranges_by_month(start_date: date, end_date: date):
    """
    Split inclusive [start_date, end_date] across months.
    Returns a list of dicts with year, month, start_day, end_day and the first-of-month date.
    """
    if start_date > end_date:
        start_date, end_date = end_date, start_date

    results = []
    cur = date(start_date.year, start_date.month, 1)
    while cur <= end_date:
        y, m = cur.year, cur.month
        last_day = calendar.monthrange(y, m)[1]

        s_day = start_date.day if (y == start_date.year and m == start_date.month) else 1
        e_day = end_date.day if (y == end_date.year and m == end_date.month) else last_day

        results.append({
            "year": y,
            "month": m,
            "start_day": s_day,
            "end_day": e_day,
            "month_first_date": date(y, m, 1)
        })

        # advance to next month
        if m == 12:
            cur = date(y + 1, 1, 1)
        else:
            cur = date(y, m + 1, 1)

    return results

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
@app.get("/nearest")
def nearest(lat: float, lon: float):
    
    return {"nearest": result}    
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
    print()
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
    params = classify_res.get("params", {}) if isinstance(classify_res, dict) else {}
    min_long = params.get("min_longitude",-180)
    max_long = params.get("max_longitude",180)
    min_lat = params.get("min_latitude",-90)
    max_lat = params.get("max_latitude",90)
    min_depth = params.get("min_depth", 0)
    max_depth = params.get("max_depth", 2000)
    start_date = params.get("start_date")
    end_date = params.get("end_date")
    # ROUTING
    if mode == "raw":
        print(min_long,min_lat,max_depth,start_date)
        generator = arrow_streamer(
        min_long, max_long, min_lat, max_lat, min_depth, max_depth, start_date, end_date
        )
        print(generator)
        # Important: Change media_type to stream
        return StreamingResponse(
            generator, 
            media_type="application/vnd.apache.arrow.stream" 
        )


    elif mode == "analysis":
        # Run the time series analysis agent
        try:
            result = agents.analysis_agent(
                query=query,
                llm_model=model,
                classify_result=classify_res,
            )
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"analysis_agent failed: {e}")

        try:
            assistant_text = None
            if isinstance(result, dict) and "answer" in result:
                assistant_text = json.dumps(result["answer"], default=str)
            else:
                assistant_text = str(result)
            sessions.add_message(sid, "assistant", assistant_text)
        except Exception as e:
            print(f"[session] failed to save assistant analysis reply: {e}")


        # Return the 'answer' block (includes analysis and timeseries_analysis)
        if isinstance(result, dict) and "answer" in result:
            resp = result["answer"]
            if isinstance(resp, dict):
                resp = dict(resp)  # make mutable copy
                resp["session_id"] = sid
            return JSONResponse(content=resp)
        return JSONResponse(content={"session_id": sid, "result": result})

    elif mode == "summary":
        # For summary, use the vector DB summary agent
        if db_collection is None:
            raise HTTPException(status_code=500, detail="Chroma db_collection is not configured.")
        
        try:
            result = agents.summary_agent(start_date, end_date, min_lat, min_long,max_lat, max_long, 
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

            return JSONResponse(content={"mode": "general", "reply": text, "session_id": sid})
            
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
        write_last_fetch(end)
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
