from fastapi import FastAPI, HTTPException, BackgroundTasks
from pydantic import BaseModel
from typing import List, Dict, Optional
import asyncio
import pandas as pd
import numpy as np
from contextlib import asynccontextmanager

from .models import AnalyticsConfig, TickData
from .storage import Storage
from .ingestion import BinanceIngestor
from . import analytics

# Global instances
storage = Storage()
ingestor = BinanceIngestor(storage)
config = AnalyticsConfig()

@asynccontextmanager
async def lifespan(app: FastAPI):
    # Startup
    await ingestor.start()
    yield
    # Shutdown
    await ingestor.stop()

app = FastAPI(lifespan=lifespan)

@app.get("/status")
async def get_status():
    return {
        "running": ingestor.running,
        "symbols": ingestor.symbols,
        "buffer_sizes": {k: len(v) for k, v in storage.buffers.items()}
    }

@app.post("/config")
async def update_config(new_config: AnalyticsConfig):
    global config
    config = new_config
    # Update ingestion if symbols changed
    current_symbols = set(ingestor.symbols)
    new_symbols = set([s.lower() for s in config.symbols])
    
    if current_symbols != new_symbols:
        await ingestor.update_symbols(list(new_symbols))
    
    return {"message": "Config updated", "config": config}

@app.get("/data/recent")
async def get_recent_data(symbol: str, limit: int = 100):
    df = storage.get_recent_data(symbol, limit)
    return df.to_dict(orient="records")

@app.get("/analytics/stats")
async def get_analytics_stats():
    # This endpoint computes stats on the fly based on current buffer
    # For a real app, we might cache this or compute in background
    
    if len(config.symbols) < 2:
        return {"error": "Need at least 2 symbols for spread/correlation"}
    
    sym_a = config.symbols[0]
    sym_b = config.symbols[1]
    
    # Fetch more data to ensure we have enough after resampling
    df_a = storage.get_recent_data(sym_a, limit=5000)
    df_b = storage.get_recent_data(sym_b, limit=5000)
    
    if df_a.empty or df_b.empty:
        return {"status": "Waiting for data..."}
    
    # Resample to align timestamps
    df_a_res = storage.resample_data(df_a, config.timeframe)
    df_b_res = storage.resample_data(df_b, config.timeframe)
    
    # Merge on timestamp with outer join to keep all time points
    merged = pd.merge(df_a_res, df_b_res, on='timestamp', how='outer', suffixes=('_a', '_b'))
    merged = merged.sort_values('timestamp')
    
    # Forward fill missing values (use last known price)
    merged = merged.ffill().dropna()
    
    if len(merged) < config.window_size:
        return {"status": f"Insufficient data: {len(merged)}/{config.window_size} points"}
    
    # Compute Analytics
    hedge_ratio = analytics.calculate_ols_hedge_ratio(merged['price_a'], merged['price_b'])
    spread = analytics.calculate_spread(merged['price_a'], merged['price_b'], hedge_ratio)
    z_score = analytics.calculate_z_score(spread, config.window_size)
    correlation = analytics.calculate_rolling_correlation(merged['price_a'], merged['price_b'], config.window_size)
    adf_result = analytics.perform_adf_test(spread)
    
    # Prepare result for plotting
    # We return the last N points
    result_df = pd.DataFrame({
        'timestamp': merged['timestamp'],
        'price_a': merged['price_a'],
        'price_b': merged['price_b'],
        'spread': spread,
        'z_score': z_score,
        'correlation': correlation
    }).tail(200) # Limit for frontend performance
    
    # Helper to sanitize scalars and structures recursively
    def recursive_sanitize(obj):
        if isinstance(obj, dict):
            return {k: recursive_sanitize(v) for k, v in obj.items()}
        if isinstance(obj, list):
            return [recursive_sanitize(v) for v in obj]
        if isinstance(obj, (bool, np.bool_)):
            return bool(obj)
        if isinstance(obj, (float, np.floating)):
            if np.isnan(obj) or np.isinf(obj):
                return None
            return float(obj)
        if isinstance(obj, (int, np.integer)):
            return int(obj)
        if pd.isna(obj): # Catch NaT, NaN, None
            return None
        return obj

    # Check alerts
    last_z = z_score.iloc[-1] if not z_score.empty else 0.0
    if pd.isna(last_z) or np.isinf(last_z): last_z = 0.0
    alert_triggered = bool(abs(last_z) > config.z_score_threshold)
    
    # Prepare raw response
    raw_response = {
        "hedge_ratio": hedge_ratio,
        "adf_test": adf_result,
        "data": result_df.to_dict(orient="records"),
        "alert": {
            "triggered": alert_triggered,
            "message": f"Z-Score {last_z:.2f} crossed threshold {config.z_score_threshold}" if alert_triggered else "Normal"
        }
    }
    
    # Sanitize everything
    return recursive_sanitize(raw_response)
