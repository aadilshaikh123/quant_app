# Quant Analytics Dashboard

A real-time quantitative analytics application that ingests tick data from Binance, computes key metrics (Spread, Z-Score, Hedge Ratio), and visualizes them on an interactive dashboard.

## Architecture

![Architecture Diagram](archidiag.png)

## Features

- **Real-time Data Ingestion**: Connects to Binance Futures WebSocket to stream trade data.
- **Data Storage**: Hybrid storage using in-memory buffers for speed and SQLite for persistence.
- **Analytics Engine**:
    - OLS Regression for Hedge Ratio
    - Rolling Z-Score calculation
    - Spread monitoring
    - Augmented Dickey-Fuller (ADF) Test for stationarity
    - Rolling Correlation
- **Interactive Dashboard**: Built with Gradio and Plotly.
    - Live Price Charts
    - Spread & Z-Score Visualization
    - Real-time Statistics Table
    - Configurable Parameters (Timeframe, Window Size, Thresholds)
    - Alerting System

## Tech Stack

- **Backend**: FastAPI, Uvicorn
- **Frontend**: Gradio
- **Data**: Pandas, NumPy, SQLite
- **Analytics**: Statsmodels (OLS, ADF)
- **Charting**: Plotly
- **Real-time**: Websockets

## Setup & Run

1. **Install Dependencies**:
   ```bash
   pip install -r requirements.txt
   ```

2. **Run Application**:
   ```bash
   python run.py
   ```
   This will start both the FastAPI backend (port 8001) and the Gradio frontend (port 7861).

3. **Access Dashboard**:
   Open your browser and navigate to `http://127.0.0.1:7861`.

## Project Structure

```
quant_app/
├── backend/
│   ├── main.py        # FastAPI app & API endpoints
│   ├── ingestion.py   # WebSocket client for Binance
│   ├── storage.py     # SQLite + in-memory buffer
│   ├── analytics.py   # Statistical computations
│   └── models.py      # Pydantic data models
├── frontend/
│   └── dashboard.py   # Gradio dashboard
├── run.py             # Application entry point
├── requirements.txt   # Python dependencies
├── README.md          # This file
└── architecture.md    # System architecture diagram
```

## Usage

1. **Configuration**: Use the sidebar to select symbols (e.g., `btcusdt, ethusdt`), timeframe (1s, 1m, 5m), and rolling window size.
2. **Alerts**: Set the Z-Score threshold. If the current Z-Score exceeds this value, an alert is triggered on the dashboard.
3. **Data Export**: (Coming Soon) Download buttons for CSV export.

## API Endpoints

| Endpoint | Method | Description |
|----------|--------|-------------|
| `/status` | GET | Get connection status and buffer sizes |
| `/config` | POST | Update symbols, timeframe, and thresholds |
| `/data/recent` | GET | Get recent tick data for a symbol |
| `/analytics/stats` | GET | Get computed analytics (hedge ratio, z-score, etc.) |

## ChatGPT Usage Transparency

I used ChatGPT/LLMs (specifically Google Gemini via Antigravity) to:
- Generate the boilerplate code for FastAPI and Gradio.
- Help with the Plotly chart configurations.
- Debug serialization issues with NumPy types.
- Refine the analytics logic (ADF test integration).
