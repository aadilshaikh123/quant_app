# System Architecture

## Overview

This document describes the architecture of the Quant Analytics Dashboard application.

## Architecture Diagram

![Architecture Diagram](archidiag.png)

## Component Details

### Data Ingestion (`ingestion.py`)
- Connects to Binance Futures WebSocket streams.
- Parses trade messages and normalizes data.
- Handles reconnection on connection errors.

### Storage (`storage.py`)
- **In-Memory Buffer**: Fast access to recent ticks using `deque` (max 10,000 per symbol).
- **SQLite**: Persistent storage for historical analysis.
- **Resampling**: Aggregates tick data into 1s, 1m, or 5m bars.

### Analytics (`analytics.py`)
- **OLS Hedge Ratio**: Linear regression to find the optimal hedge ratio between two assets.
- **Spread**: `Y - hedge_ratio * X`
- **Z-Score**: Rolling standardization of the spread.
- **ADF Test**: Tests for stationarity of the spread (cointegration).
- **Rolling Correlation**: Measures the rolling correlation between price series.

### API (`main.py`)
- FastAPI application with endpoints for status, configuration, and analytics.
- Uses background tasks for ingestion startup/shutdown.
- Implements recursive sanitization to ensure JSON-compliant responses.

### Dashboard (`dashboard.py`)
- Gradio-based UI with interactive controls.
- Auto-refreshes every 2 seconds using `gr.Timer`.
- Displays Plotly charts for price, spread, z-score, and correlation.

## Data Flow

1. **Ingestion**: WebSocket receives trade messages from Binance.
2. **Normalization**: Trade data is converted to `TickData` (symbol, price, size, timestamp).
3. **Storage**: Ticks are saved to both in-memory buffer and SQLite.
4. **Analytics**: On API request, data is resampled, merged, and analytics are computed.
5. **Visualization**: Frontend polls the API and updates charts in real-time.

## Design Decisions

| Decision | Rationale |
|----------|-----------|
| Hybrid Storage (Memory + SQLite) | Fast real-time access + persistence for historical analysis |
| Outer Join + FFill for Merge | Handles asynchronous ticks gracefully |
| Recursive Sanitization | Ensures all NumPy types are converted to JSON-safe Python types |
| `gr.Timer` for Auto-Refresh | Compatible with latest Gradio version |
