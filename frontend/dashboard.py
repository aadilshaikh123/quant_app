import gradio as gr
import pandas as pd
import requests
import time
import plotly.graph_objects as go
from plotly.subplots import make_subplots

API_URL = "http://127.0.0.1:8001"

def get_analytics():
    try:
        response = requests.get(f"{API_URL}/analytics/stats")
        if response.status_code == 200:
            return response.json()
    except:
        pass
    return None

def update_dashboard():
    data = get_analytics()
    
    if data is None:
        return None, None, None, pd.DataFrame(), "Status: Connection Failed", "No Alert"

    if "error" in data or "status" in data:
        msg = data.get("status", data.get("error", "Connecting..."))
        return None, None, None, pd.DataFrame(), f"Status: {msg}", "No Alert"

    df = pd.DataFrame(data['data'])
    if df.empty:
        return None, None, None, pd.DataFrame(), "Status: No Data", "No Alert"

    # 1. Price Chart
    fig_price = go.Figure()
    fig_price.add_trace(go.Scatter(x=df['timestamp'], y=df['price_a'], name='Asset A'))
    fig_price.add_trace(go.Scatter(x=df['timestamp'], y=df['price_b'], name='Asset B', yaxis='y2'))
    fig_price.update_layout(
        title="Price History",
        yaxis=dict(title="Asset A Price"),
        yaxis2=dict(title="Asset B Price", overlaying='y', side='right'),
        template="plotly_dark"
    )

    # 2. Spread & Z-Score
    fig_spread = make_subplots(rows=2, cols=1, shared_xaxes=True, vertical_spacing=0.1, subplot_titles=("Spread", "Z-Score"))
    fig_spread.add_trace(go.Scatter(x=df['timestamp'], y=df['spread'], name='Spread'), row=1, col=1)
    fig_spread.add_trace(go.Scatter(x=df['timestamp'], y=df['z_score'], name='Z-Score'), row=2, col=1)
    
    # Add threshold lines to Z-Score
    threshold = 2.0 # Default, could fetch from config
    fig_spread.add_hline(y=threshold, line_dash="dash", line_color="red", row=2, col=1)
    fig_spread.add_hline(y=-threshold, line_dash="dash", line_color="red", row=2, col=1)
    
    fig_spread.update_layout(height=600, template="plotly_dark")

    # 3. Correlation
    fig_corr = go.Figure()
    fig_corr.add_trace(go.Scatter(x=df['timestamp'], y=df['correlation'], name='Rolling Correlation'))
    fig_corr.update_layout(title="Rolling Correlation", yaxis=dict(range=[-1.1, 1.1]), template="plotly_dark")

    # Stats Table
    last_row = df.iloc[-1]
    stats = pd.DataFrame({
        "Metric": ["Hedge Ratio", "Current Spread", "Current Z-Score", "Correlation", "ADF p-value"],
        "Value": [
            f"{data['hedge_ratio']:.4f}",
            f"{last_row['spread']:.4f}",
            f"{last_row['z_score']:.4f}",
            f"{last_row['correlation']:.4f}",
            f"{data['adf_test'].get('p_value', 'N/A')}"
        ]
    })

    alert_status = "🔴 ALERT TRIGGERED" if data['alert']['triggered'] else "🟢 Normal"
    status_msg = f"Last Update: {time.strftime('%H:%M:%S')}"

    return fig_price, fig_spread, fig_corr, stats, status_msg, alert_status

def update_config(symbols_str, timeframe, window, z_threshold):
    symbols = [s.strip() for s in symbols_str.split(",")]
    payload = {
        "symbols": symbols,
        "timeframe": timeframe,
        "window_size": int(window),
        "z_score_threshold": float(z_threshold)
    }
    try:
        requests.post(f"{API_URL}/config", json=payload)
        return "Config Updated"
    except:
        return "Failed to update config"

with gr.Blocks(title="Quant Analytics Dashboard") as demo:
    gr.Markdown("# 📈 Real-time Quant Analytics Dashboard")
    
    with gr.Row():
        with gr.Column(scale=1):
            gr.Markdown("### Configuration")
            symbols_input = gr.Textbox(value="btcusdt, ethusdt", label="Symbols (comma separated)")
            timeframe_input = gr.Dropdown(choices=["1s", "1m", "5m"], value="1s", label="Timeframe")
            window_input = gr.Slider(minimum=10, maximum=100, value=20, step=1, label="Rolling Window")
            z_threshold_input = gr.Slider(minimum=1.0, maximum=5.0, value=2.0, step=0.1, label="Z-Score Threshold")
            update_btn = gr.Button("Update Configuration", variant="primary")
            config_status = gr.Label(value="", label="Config Status")
            
            gr.Markdown("### System Status")
            system_status = gr.Label(value="Waiting...", label="Last Update")
            alert_display = gr.Label(value="Checking...", label="Alert Status")

        with gr.Column(scale=3):
            with gr.Tabs():
                with gr.TabItem("Market Overview"):
                    price_chart = gr.Plot(label="Price History")
                with gr.TabItem("Pair Analytics"):
                    spread_chart = gr.Plot(label="Spread & Z-Score")
                with gr.TabItem("Correlation"):
                    corr_chart = gr.Plot(label="Correlation")
            
            stats_table = gr.Dataframe(label="Key Metrics", interactive=False)

    # Event handlers
    update_btn.click(
        update_config,
        inputs=[symbols_input, timeframe_input, window_input, z_threshold_input],
        outputs=[config_status]
    )

    # Auto-refresh using Timer
    timer = gr.Timer(2.0)
    timer.tick(update_dashboard, inputs=None, outputs=[price_chart, spread_chart, corr_chart, stats_table, system_status, alert_display])

if __name__ == "__main__":
    demo.launch(server_port=7861, prevent_thread_lock=True)
