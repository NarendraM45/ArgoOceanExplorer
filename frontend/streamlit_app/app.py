"use client"

import streamlit as st
import pandas as pd
import numpy as np
import plotly.express as px
import plotly.graph_objects as go
from datetime import datetime, timedelta


# ============================================================================
# PERFORMANCE OPTIMIZATIONS FOR 300K+ RECORDS
# ============================================================================

st.set_page_config(
    page_title="Argo Daily Data Dashboard",
    layout="wide",
    initial_sidebar_state="collapsed",
    page_icon="📊"
)

# CSS optimizations
st.markdown(
    """
    <style>
    * { margin: 0; padding: 0; }
    section[data-testid="stSidebar"] {
        background: #0a0a0a;
        border-right: 1px solid rgba(255,255,255,0.08);
    }
    section[data-testid="stSidebar"] input,
    section[data-testid="stSidebar"] select {
        background-color: #1a1a1a !important;
        color: #ffffff !important;
        border-radius: 0.5rem !important;
        border: 1px solid #3a3a3a !important;
        padding: 0.35rem 0.6rem !important;
    }
    section[data-testid="stSidebar"] button[kind="primary"] {
        border-radius: 0.5rem;
        background: #00aaff;
        color: #ffffff;
        border: 0;
        font-weight: 500;
        width: 100%;
    }
    .metric-card {
        background: #1a1a1a;
        border: 1px solid #3a3a3a;
        border-radius: 0.5rem;
        padding: 1rem;
        margin-bottom: 0.5rem;
    }
    [data-testid="stMetricValue"] {
        font-size: 1.5rem;
    }
    </style>
    """,
    unsafe_allow_html=True,
)



@st.cache_data(ttl=3600)
def generate_optimized_dummy_data(n_days: int = 30, records_per_day: int = 10000):
    """
    Generate optimized dummy data for 30 days (300k records)
    From 30 days ago to today
    """
    rng = np.random.default_rng(42)
    
    # Generate data from 30 days ago to today
    end_date = pd.Timestamp.now()
    start_date = end_date - timedelta(days=n_days)
    
    n_records = n_days * records_per_day
    times = pd.date_range(start_date, end=end_date, periods=n_records)
    
    # Realistic ocean data
    day_of_year = times.dayofyear
    seasonal_temp = 15 + 8 * np.sin(2 * np.pi * day_of_year / 365)
    temp = seasonal_temp + 2 * rng.normal(0, 1, n_records)
    
    psal = 34.5 + 1.5 * rng.normal(0, 1, n_records)
    cycle = rng.integers(1, 200, size=n_records)
    depth = np.abs(rng.normal(500, 400, n_records)).astype(int)
    depth = np.clip(depth, 0, 6000)
    
    lon = rng.uniform(-80, -70, size=n_records)
    lat = rng.uniform(20, 35, size=n_records)
    
    df = pd.DataFrame({
        "TIME": times,
        "TEMP": temp.astype(np.float32),
        "PSAL": psal.astype(np.float32),
        "CYCLE_NUMBER": cycle.astype(np.int16),
        "PRES": depth.astype(np.int16),
        "LONGITUDE": lon.astype(np.float32),
        "LATITUDE": lat.astype(np.float32),
    })
    
    return df


# ============================================================================
# DAILY AGGREGATION - Optimized for 300k records with per-day breakdowns
# ============================================================================

@st.cache_data
def aggregate_by_day(df: pd.DataFrame) -> pd.DataFrame:
    """
    Aggregate data by day for faster processing with detailed per-day stats
    """
    df['DATE'] = df['TIME'].dt.date
    
    # Only convert numeric columns to float32
    numeric_cols = ['TEMP', 'PSAL', 'PRES', 'CYCLE_NUMBER', 'LONGITUDE', 'LATITUDE']
    for col in numeric_cols:
        if col in df.columns:
            df[col] = df[col].astype(np.float32)
    
    daily_agg = df.groupby('DATE', as_index=False).agg({
        'TEMP': ['mean', 'min', 'max', 'std', 'count'],
        'PSAL': ['mean', 'min', 'max', 'std'],
        'PRES': ['mean', 'min', 'max'],
        'CYCLE_NUMBER': ['max', 'min'],
        'LONGITUDE': 'mean',
        'LATITUDE': 'mean',
    })
    
    # Flatten column names
    daily_agg.columns = ['_'.join(col).strip('_') for col in daily_agg.columns]
    daily_agg = daily_agg.rename(columns={'DATE': 'DATE'})
    
    # Only convert numeric columns to float32
    numeric_agg_cols = [col for col in daily_agg.columns if col != 'DATE']
    for col in numeric_agg_cols:
        daily_agg[col] = daily_agg[col].astype(np.float32)
    
    return daily_agg


# ============================================================================
# EFFICIENT FILTERING - Uses boolean indexing
# ============================================================================

def apply_optimized_filters(df: pd.DataFrame, filters: dict) -> pd.DataFrame:
    """
    Apply filters using efficient boolean indexing (pandas native)
    """
    mask = pd.Series([True] * len(df), index=df.index)
    
    if filters['lon_min'] is not None:
        mask &= (df['LONGITUDE'] >= filters['lon_min'])
    if filters['lon_max'] is not None:
        mask &= (df['LONGITUDE'] <= filters['lon_max'])
    if filters['lat_min'] is not None:
        mask &= (df['LATITUDE'] >= filters['lat_min'])
    if filters['lat_max'] is not None:
        mask &= (df['LATITUDE'] <= filters['lat_max'])
    if filters['depth_min'] is not None:
        mask &= (df['PRES'] >= filters['depth_min'])
    if filters['depth_max'] is not None:
        mask &= (df['PRES'] <= filters['depth_max'])
    if filters['start_date'] is not None:
        mask &= (df['TIME'].dt.date >= filters['start_date'])
    if filters['end_date'] is not None:
        mask &= (df['TIME'].dt.date <= filters['end_date'])
    
    return df[mask]


# ============================================================================
# LOAD DATA (Simulating 300k records)
# ============================================================================

with st.spinner("🔄 Loading optimized data..."):
    df = generate_optimized_dummy_data(n_days=30, records_per_day=10000)  # 30 days, 10k/day = 300k

st.info(f"✅ Loaded {len(df):,} total records ({df['TIME'].min().date()} to {df['TIME'].max().date()})")


# ============================================================================
# SIDEBAR FILTERS
# ============================================================================

with st.sidebar:
    st.header("⚙️ Filters")
    
    col1, col2 = st.columns(2)
    with col1:
        lon_min = st.number_input("Lon Min", value=-80.0, format="%.2f")
        lat_min = st.number_input("Lat Min", value=20.0, format="%.2f")
        depth_min = st.number_input("Depth Min (m)", value=0.0, format="%.0f")
    
    with col2:
        lon_max = st.number_input("Lon Max", value=-70.0, format="%.2f")
        lat_max = st.number_input("Lat Max", value=35.0, format="%.2f")
        depth_max = st.number_input("Depth Max (m)", value=6000.0, format="%.0f")
    
    # Use actual data date range with TODAY as default end date
    start_date = st.date_input("Start Date", value=df["TIME"].min().date())
    end_date = st.date_input("End Date", value=pd.Timestamp.now().date())
    
    columns_str = st.text_input("Columns (comma-separated)", value="TEMP,PSAL")
    columns = [c.strip() for c in columns_str.split(",") if c.strip()]
    
    st.divider()
    
    # View option
    view_mode = st.radio("Data View", ["Daily Summary", "Per-Day Details", "Raw Data"], index=0)
    
    fetch_button = st.button("🔍 Apply Filters", use_container_width=True)


# ============================================================================
# FILTER & PREPARE DATA
# ============================================================================

filters = {
    'lon_min': lon_min,
    'lon_max': lon_max,
    'lat_min': lat_min,
    'lat_max': lat_max,
    'depth_min': depth_min,
    'depth_max': depth_max,
    'start_date': start_date,
    'end_date': end_date,
}

df_filtered = apply_optimized_filters(df, filters)

if df_filtered.empty:
    st.warning("⚠️ No data matches these filters. Try widening ranges.")
else:
    # ====================================================================
    # KEY METRICS (Fast calculations on filtered data)
    # ====================================================================
    st.markdown("### 📊 Quick Stats")
    
    metric_cols = st.columns(6)
    with metric_cols[0]:
        st.metric("Records", f"{len(df_filtered):,}", delta=f"-{len(df) - len(df_filtered):,}")
    with metric_cols[1]:
        st.metric("Avg Temp", f"{df_filtered['TEMP'].mean():.2f}°C", delta=f"±{df_filtered['TEMP'].std():.2f}")
    with metric_cols[2]:
        st.metric("Max Temp", f"{df_filtered['TEMP'].max():.2f}°C")
    with metric_cols[3]:
        st.metric("Avg Salinity", f"{df_filtered['PSAL'].mean():.2f}", delta=f"±{df_filtered['PSAL'].std():.2f}")
    with metric_cols[4]:
        st.metric("Avg Depth", f"{df_filtered['PRES'].mean():.0f}m", delta=f"±{df_filtered['PRES'].std():.0f}")
    with metric_cols[5]:
        st.metric("Days Covered", f"{df_filtered['TIME'].dt.date.nunique()}")
    
    st.divider()
    
    # ====================================================================
    # DAILY SUMMARY VIEW
    # ====================================================================
    
    if view_mode == "Daily Summary":
        st.markdown("### 📈 Daily Summary (30-Day Overview)")
        
        with st.spinner("Aggregating by day..."):
            df_daily = aggregate_by_day(df_filtered)
        
        st.success(f"✅ Aggregated to {len(df_daily)} daily records")
        
        # Daily trend
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Daily TEMP & PSAL Trend")
            fig_daily = go.Figure()
            
            if "TEMP" in columns:
                fig_daily.add_trace(go.Scatter(
                    x=df_daily['DATE'],
                    y=df_daily['TEMP_mean'],
                    name='TEMP (mean)',
                    mode='lines+markers',
                    line=dict(color='#ff6b6b', width=2),
                    fill='tozeroy',
                    fillcolor='rgba(255, 107, 107, 0.2)'
                ))
                
                fig_daily.add_trace(go.Scatter(
                    x=df_daily['DATE'],
                    y=df_daily['TEMP_max'],
                    name='TEMP (max)',
                    mode='lines',
                    line=dict(color='#ff6b6b', dash='dash', width=1),
                ))
                
                fig_daily.add_trace(go.Scatter(
                    x=df_daily['DATE'],
                    y=df_daily['TEMP_min'],
                    name='TEMP (min)',
                    mode='lines',
                    line=dict(color='#3b82f6', dash='dash', width=1),
                ))
            
            if "PSAL" in columns:
                fig_daily.add_trace(go.Scatter(
                    x=df_daily['DATE'],
                    y=df_daily['PSAL_mean'],
                    name='PSAL (mean)',
                    mode='lines+markers',
                    line=dict(color='#4ecdc4', width=2),
                    yaxis='y2'
                ))
            
            fig_daily.update_layout(
                template='plotly_dark',
                xaxis_title='Date',
                yaxis_title='Temperature (°C)',
                yaxis2=dict(title='Salinity (PSU)', overlaying='y', side='right'),
                height=450,
                hovermode='x unified',
                margin=dict(l=10, r=10, t=30, b=40)
            )
            
            st.plotly_chart(fig_daily, use_container_width=True)
        
        with col2:
            st.subheader("Daily TEMP Distribution")
            
            temp_bins = {
                "Cold (<10°C)": (df_daily['TEMP_mean'] < 10).sum(),
                "Cool (10-15°C)": ((df_daily['TEMP_mean'] >= 10) & (df_daily['TEMP_mean'] < 15)).sum(),
                "Moderate (15-20°C)": ((df_daily['TEMP_mean'] >= 15) & (df_daily['TEMP_mean'] < 20)).sum(),
                "Warm (20-25°C)": ((df_daily['TEMP_mean'] >= 20) & (df_daily['TEMP_mean'] < 25)).sum(),
                "Hot (>25°C)": (df_daily['TEMP_mean'] >= 25).sum(),
            }
            
            temp_df = pd.DataFrame({
                "Range": list(temp_bins.keys()),
                "Days": list(temp_bins.values())
            }).sort_values("Days", ascending=False)
            
            fig_bar = px.bar(
                temp_df,
                x='Range',
                y='Days',
                color='Range',
                color_discrete_sequence=['#3b82f6', '#10b981', '#f97316', '#e11d48', '#d946ef'],
                labels={'Days': 'Number of Days', 'Range': 'Temperature Range'}
            )
            
            fig_bar.update_layout(
                template='plotly_dark',
                height=450,
                showlegend=False,
                margin=dict(l=10, r=10, t=30, b=40)
            )
            
            st.plotly_chart(fig_bar, use_container_width=True)
        
        # Temperature vs Salinity by day
        st.subheader("Daily TEMP vs PSAL Correlation")
        fig_corr = px.scatter(
            df_daily,
            x='TEMP_mean',
            y='PSAL_mean',
            size='TEMP_count',
            hover_data=['DATE', 'TEMP_std', 'PSAL_std', 'PRES_mean'],
            color='TEMP_mean',
            color_continuous_scale='RdYlBu_r',
            labels={'TEMP_mean': 'Avg Temperature (°C)', 'PSAL_mean': 'Avg Salinity (PSU)', 'TEMP_count': 'Records'}
        )
        
        fig_corr.update_layout(
            template='plotly_dark',
            height=400,
            margin=dict(l=10, r=10, t=30, b=40)
        )
        
        st.plotly_chart(fig_corr, use_container_width=True)
        
        # Daily statistics table
        st.subheader("📋 All Days Summary")
        display_daily = df_daily[['DATE', 'TEMP_mean', 'TEMP_min', 'TEMP_max', 'TEMP_count', 'PSAL_mean', 'PRES_mean']].copy()
        display_daily.columns = ['Date', 'Avg Temp (°C)', 'Min Temp (°C)', 'Max Temp (°C)', 'Records', 'Avg Salinity', 'Avg Depth (m)']
        
        st.dataframe(display_daily, use_container_width=True, height=400)
    
    # ====================================================================
    # PER-DAY DETAILED VIEW
    # ====================================================================
    
    elif view_mode == "Per-Day Details":
        st.markdown("### 📅 Per-Day Detailed Statistics")
        
        with st.spinner("Aggregating by day..."):
            df_daily = aggregate_by_day(df_filtered)
        
        # Day selector
        selected_day = st.selectbox(
            "Select a Day",
            options=sorted(df_daily['DATE'].unique()),
            format_func=lambda x: f"{x.strftime('%A, %B %d, %Y')} - {df_daily[df_daily['DATE']==x]['TEMP_count'].values[0]:.0f} records"
        )
        
        # Get data for selected day
        df_day = df_filtered[df_filtered['TIME'].dt.date == selected_day].copy()
        df_day_agg = df_daily[df_daily['DATE'] == selected_day].iloc[0]
        
        # Display day statistics
        st.markdown(f"## 📊 Statistics for {selected_day.strftime('%A, %B %d, %Y')}")
        
        col1, col2, col3, col4 = st.columns(4)
        with col1:
            st.metric("Total Records", int(df_day_agg['TEMP_count']))
        with col2:
            st.metric("Temp Range", f"{df_day_agg['TEMP_min']:.2f}°C - {df_day_agg['TEMP_max']:.2f}°C")
        with col3:
            st.metric("Avg Temp", f"{df_day_agg['TEMP_mean']:.2f}°C")
        with col4:
            st.metric("Avg Salinity", f"{df_day_agg['PSAL_mean']:.2f}")
        
        st.divider()
        
        # Hourly trend for the selected day
        df_day_hourly = df_day.set_index('TIME').resample('1H').agg({
            'TEMP': 'mean',
            'PSAL': 'mean',
            'PRES': 'mean',
        }).reset_index()
        
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Hourly Temperature Trend")
            fig_hourly_temp = go.Figure()
            fig_hourly_temp.add_trace(go.Scatter(
                x=df_day_hourly['TIME'],
                y=df_day_hourly['TEMP'],
                name='Temperature',
                mode='lines+markers',
                line=dict(color='#ff6b6b', width=2),
                fill='tozeroy',
                fillcolor='rgba(255, 107, 107, 0.2)'
            ))
            
            fig_hourly_temp.update_layout(
                template='plotly_dark',
                xaxis_title='Time',
                yaxis_title='Temperature (°C)',
                height=400,
                margin=dict(l=10, r=10, t=30, b=40)
            )
            
            st.plotly_chart(fig_hourly_temp, use_container_width=True)
        
        with col2:
            st.subheader("Hourly Salinity Trend")
            fig_hourly_psal = go.Figure()
            fig_hourly_psal.add_trace(go.Scatter(
                x=df_day_hourly['TIME'],
                y=df_day_hourly['PSAL'],
                name='Salinity',
                mode='lines+markers',
                line=dict(color='#4ecdc4', width=2),
                fill='tozeroy',
                fillcolor='rgba(78, 205, 196, 0.2)'
            ))
            
            fig_hourly_psal.update_layout(
                template='plotly_dark',
                xaxis_title='Time',
                yaxis_title='Salinity (PSU)',
                height=400,
                margin=dict(l=10, r=10, t=30, b=40)
            )
            
            st.plotly_chart(fig_hourly_psal, use_container_width=True)
        
        # Distribution charts
        col1, col2 = st.columns(2)
        
        with col1:
            st.subheader("Temperature Distribution")
            fig_temp_dist = px.histogram(
                df_day,
                x='TEMP',
                nbins=30,
                color_discrete_sequence=['#ff6b6b'],
                labels={'TEMP': 'Temperature (°C)', 'count': 'Frequency'}
            )
            fig_temp_dist.update_layout(
                template='plotly_dark',
                height=400,
                showlegend=False
            )
            st.plotly_chart(fig_temp_dist, use_container_width=True)
        
        with col2:
            st.subheader("Salinity Distribution")
            fig_psal_dist = px.histogram(
                df_day,
                x='PSAL',
                nbins=30,
                color_discrete_sequence=['#4ecdc4'],
                labels={'PSAL': 'Salinity (PSU)', 'count': 'Frequency'}
            )
            fig_psal_dist.update_layout(
                template='plotly_dark',
                height=400,
                showlegend=False
            )
            st.plotly_chart(fig_psal_dist, use_container_width=True)
        
        # Raw data for the day
        st.subheader("📋 Raw Data for This Day")
        display_cols = ['TIME', 'TEMP', 'PSAL', 'PRES', 'CYCLE_NUMBER', 'LONGITUDE', 'LATITUDE']
        display_cols = [c for c in display_cols if c in df_day.columns]
        
        st.dataframe(
            df_day[display_cols].sort_values('TIME').reset_index(drop=True),
            use_container_width=True,
            height=400
        )
    
    # ====================================================================
    # RAW DATA VIEW (Pagination for performance)
    # ====================================================================
    
    else:
        st.markdown("### 📋 Raw Data View (Paginated)")
        
        records_per_page = st.selectbox("Records per page", [100, 500, 1000], index=1)
        total_pages = (len(df_filtered) // records_per_page) + (1 if len(df_filtered) % records_per_page else 0)
        
        page = st.slider("Page", 1, max(1, total_pages), 1)
        start_idx = (page - 1) * records_per_page
        end_idx = start_idx + records_per_page
        
        display_cols = ['TIME', 'TEMP', 'PSAL', 'PRES', 'CYCLE_NUMBER', 'LONGITUDE', 'LATITUDE']
        display_cols = [c for c in display_cols if c in df_filtered.columns]
        
        st.info(f"Showing {start_idx + 1:,} to {min(end_idx, len(df_filtered)):,} of {len(df_filtered):,} records (Page {page}/{total_pages})")
        
        st.dataframe(
            df_filtered[display_cols].iloc[start_idx:end_idx].reset_index(drop=True),
            use_container_width=True,
            height=600
        )
        
        # Download option
        col1, col2 = st.columns(2)
        with col1:
            csv = df_filtered[display_cols].to_csv(index=False)
            st.download_button(
                "📥 Download Filtered Data (CSV)",
                csv,
                "argo_data.csv",
                "text/csv"
            )
        with col2:
            parquet = df_filtered[display_cols].to_parquet(index=False)
            st.download_button(
                "📥 Download Filtered Data (Parquet)",
                parquet,
                "argo_data.parquet",
                "application/octet-stream"
            )
