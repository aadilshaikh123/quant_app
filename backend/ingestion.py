import asyncio
import websockets
import json
from datetime import datetime, timezone
from typing import List
from .models import TickData, TradeMessage
from .storage import Storage

class BinanceIngestor:
    def __init__(self, storage: Storage, symbols: List[str] = ["btcusdt", "ethusdt"]):
        self.storage = storage
        self.symbols = [s.lower() for s in symbols]
        self.running = False
        self.tasks = []

    async def start(self):
        self.running = True
        for symbol in self.symbols:
            task = asyncio.create_task(self._connect(symbol))
            self.tasks.append(task)

    async def stop(self):
        self.running = False
        for task in self.tasks:
            task.cancel()
        self.tasks = []

    async def update_symbols(self, new_symbols: List[str]):
        await self.stop()
        self.symbols = [s.lower() for s in new_symbols]
        await self.start()

    async def _connect(self, symbol: str):
        url = f"wss://fstream.binance.com/ws/{symbol}@trade"
        while self.running:
            try:
                # Binance sends pings, we just need to respond (handled by library).
                # We disable client-side pings to avoid timeouts if server is busy.
                async with websockets.connect(url, ping_interval=None) as ws:
                    print(f"Connected to {url}")
                    while self.running:
                        msg = await ws.recv()
                        await self._handle_message(msg)
            except Exception as e:
                print(f"Connection error for {symbol}: {e}")
                await asyncio.sleep(5) # Reconnect delay

    async def _handle_message(self, msg: str):
        try:
            data = json.loads(msg)
            if data.get('e') == 'trade':
                # Parse using Pydantic model for validation (optional, but good for structure)
                # Direct dict access is faster for HFT, but we'll use structure for clarity
                
                # Binance time is in ms
                ts = datetime.fromtimestamp(data['T'] / 1000.0, tz=timezone.utc)
                
                tick = TickData(
                    symbol=data['s'].lower(),
                    price=float(data['p']),
                    size=float(data['q']),
                    timestamp=ts
                )
                await self.storage.save_tick(tick)
        except Exception as e:
            print(f"Error processing message: {e}")
