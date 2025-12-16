from pydantic import BaseModel
from datetime import datetime
from typing import Optional

class TickData(BaseModel):
    symbol: str
    price: float
    size: float
    timestamp: datetime

class TradeMessage(BaseModel):
    e: str  # Event type
    E: int  # Event time
    s: str  # Symbol
    p: str  # Price
    q: str  # Quantity
    T: int  # Trade time
    m: bool # Is the buyer the market maker?

class AnalyticsConfig(BaseModel):
    symbols: list[str] = ["btcusdt", "ethusdt"]
    timeframe: str = "1s" # 1s, 1m, 5m
    window_size: int = 20
    z_score_threshold: float = 2.0
