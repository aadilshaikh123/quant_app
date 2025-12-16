import sqlite3
import pandas as pd
from collections import deque
from datetime import datetime, timezone
import asyncio
from typing import List, Dict
from .models import TickData

class Storage:
    def __init__(self, db_path="ticks.db", max_buffer_size=10000):
        self.db_path = db_path
        self.max_buffer_size = max_buffer_size
        self.buffers: Dict[str, deque] = {} # symbol -> deque of TickData
        self._init_db()

    def _init_db(self):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute('''
            CREATE TABLE IF NOT EXISTS ticks (
                timestamp DATETIME,
                symbol TEXT,
                price REAL,
                size REAL
            )
        ''')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_timestamp ON ticks (timestamp)')
        cursor.execute('CREATE INDEX IF NOT EXISTS idx_symbol ON ticks (symbol)')
        conn.commit()
        conn.close()

    async def save_tick(self, tick: TickData):
        # Save to in-memory buffer
        if tick.symbol not in self.buffers:
            self.buffers[tick.symbol] = deque(maxlen=self.max_buffer_size)
        self.buffers[tick.symbol].append(tick)

        # Save to DB (async to avoid blocking)
        # In a high-frequency real app, we'd batch these inserts. 
        # For this assignment, individual inserts or small batches are fine.
        # We'll run the blocking DB call in a thread.
        await asyncio.to_thread(self._persist_tick, tick)

    def _persist_tick(self, tick: TickData):
        conn = sqlite3.connect(self.db_path)
        cursor = conn.cursor()
        cursor.execute(
            "INSERT INTO ticks (timestamp, symbol, price, size) VALUES (?, ?, ?, ?)",
            (tick.timestamp, tick.symbol, tick.price, tick.size)
        )
        conn.commit()
        conn.close()

    def get_recent_data(self, symbol: str, limit: int = 1000) -> pd.DataFrame:
        # Prefer in-memory buffer for speed
        if symbol in self.buffers:
            data = list(self.buffers[symbol])
            if len(data) >= limit:
                df = pd.DataFrame([t.dict() for t in data[-limit:]])
                return df
        
        # Fallback to DB if buffer is empty or we need more history
        # (For this simple app, we might just return what's in buffer if it's "recent" enough)
        # Let's just return buffer for "recent" to keep it fast.
        if symbol in self.buffers and len(self.buffers[symbol]) > 0:
             return pd.DataFrame([t.dict() for t in self.buffers[symbol]])
        
        return pd.DataFrame(columns=["timestamp", "symbol", "price", "size"])

    def get_historical_data(self, symbol: str, start_time: datetime, end_time: datetime) -> pd.DataFrame:
        conn = sqlite3.connect(self.db_path)
        query = "SELECT timestamp, symbol, price, size FROM ticks WHERE symbol = ? AND timestamp BETWEEN ? AND ?"
        df = pd.read_sql_query(query, conn, params=(symbol, start_time, end_time))
        conn.close()
        df['timestamp'] = pd.to_datetime(df['timestamp'])
        return df

    def resample_data(self, df: pd.DataFrame, timeframe: str) -> pd.DataFrame:
        if df.empty:
            return df
        
        df = df.set_index('timestamp')
        # Map timeframe string to pandas offset aliases
        rule = '1s'
        if timeframe == '1m': rule = '1min'
        elif timeframe == '5m': rule = '5min'
        
        resampled = df.resample(rule).agg({
            'price': 'last', # Close price
            'size': 'sum'    # Volume
        }).dropna()
        
        return resampled.reset_index()
