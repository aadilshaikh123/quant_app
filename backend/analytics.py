import pandas as pd
import numpy as np
import statsmodels.api as sm
from statsmodels.tsa.stattools import adfuller

def calculate_ols_hedge_ratio(series_y: pd.Series, series_x: pd.Series) -> float:
    """
    Calculates the hedge ratio (beta) using OLS: Y = beta * X + alpha
    """
    if len(series_y) != len(series_x) or len(series_y) < 2:
        return 1.0 # Default fallback
    
    x = sm.add_constant(series_x)
    model = sm.OLS(series_y, x).fit()
    return model.params.iloc[1]

def calculate_spread(series_y: pd.Series, series_x: pd.Series, hedge_ratio: float) -> pd.Series:
    """
    Calculates the spread: Spread = Y - hedge_ratio * X
    """
    return series_y - hedge_ratio * series_x

def calculate_z_score(spread: pd.Series, window: int) -> pd.Series:
    """
    Calculates the rolling Z-Score of the spread.
    Z = (Spread - Mean) / Std
    """
    mean = spread.rolling(window=window).mean()
    std = spread.rolling(window=window).std()
    z_score = (spread - mean) / std
    return z_score

def perform_adf_test(series: pd.Series):
    """
    Performs Augmented Dickey-Fuller test for stationarity.
    Returns p-value and critical values.
    """
    # Drop NaNs
    clean_series = series.dropna()
    if len(clean_series) < 20: # ADF requires some data
        return {"p_value": None, "stationary": False, "message": "Insufficient data"}
        
    try:
        result = adfuller(clean_series)
        return {
            "adf_statistic": result[0],
            "p_value": result[1],
            "critical_values": result[4],
            "stationary": result[1] < 0.05
        }
    except Exception as e:
        return {"error": str(e)}

def calculate_rolling_correlation(series_a: pd.Series, series_b: pd.Series, window: int) -> pd.Series:
    """
    Calculates rolling correlation between two series.
    """
    return series_a.rolling(window=window).corr(series_b)
