"""Volatility Indicators - Bollinger Bands, Supertrend, Enhanced ATR."""
import pandas as pd
import numpy as np


def calculate_bollinger_bands(df: pd.DataFrame, period: int = 20, std_dev: float = 2.0, col: str = 'close') -> pd.DataFrame:
    """
    Calculate Bollinger Bands.

    Bollinger Bands show volatility and potential support/resistance.
    - Price at upper band: Overbought / high volatility
    - Price at lower band: Oversold / high volatility
    - Band squeeze: Low volatility, potential breakout coming
    - Band expansion: High volatility, strong move happening

    Args:
        df: DataFrame with price data
        period: Moving average period (default 20)
        std_dev: Number of standard deviations (default 2.0)
        col: Column to use for calculation

    Returns:
        DataFrame with BB upper, middle, and lower bands
    """
    sma = df[col].rolling(window=period).mean()
    std = df[col].rolling(window=period).std()

    upper_band = sma + (std * std_dev)
    lower_band = sma - (std * std_dev)

    # Calculate bandwidth (measure of volatility)
    bandwidth = (upper_band - lower_band) / sma

    # Calculate %B (where price is within bands)
    percent_b = (df[col] - lower_band) / (upper_band - lower_band)

    result = pd.DataFrame({
        'bb_upper': upper_band,
        'bb_middle': sma,
        'bb_lower': lower_band,
        'bb_bandwidth': bandwidth,
        'bb_percent_b': percent_b
    })

    return result


def calculate_supertrend(df: pd.DataFrame, period: int = 10, multiplier: float = 3.0) -> pd.DataFrame:
    """
    Calculate Supertrend indicator.

    Supertrend is an excellent trend-following indicator for entries and trailing stops.
    - Price above Supertrend: Uptrend (green line)
    - Price below Supertrend: Downtrend (red line)
    - Supertrend flip: Potential trend change

    Args:
        df: DataFrame with OHLC data
        period: ATR period (default 10)
        multiplier: ATR multiplier (default 3.0)

    Returns:
        DataFrame with Supertrend line and direction
    """
    high = df['high']
    low = df['low']
    close = df['close']

    # Calculate ATR
    tr1 = high - low
    tr2 = abs(high - close.shift(1))
    tr3 = abs(low - close.shift(1))
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    atr = tr.rolling(window=period).mean()

    # Calculate basic upper and lower bands
    hl_avg = (high + low) / 2
    upper_band = hl_avg + (multiplier * atr)
    lower_band = hl_avg - (multiplier * atr)

    # Initialize arrays
    supertrend = [np.nan] * len(df)
    direction = [0] * len(df)

    # Calculate Supertrend
    for i in range(1, len(df)):
        if pd.isna(upper_band.iloc[i]) or pd.isna(lower_band.iloc[i]):
            continue

        # Update upper band
        if upper_band.iloc[i] < supertrend[i-1] if not pd.isna(supertrend[i-1]) else False:
            if close.iloc[i-1] > supertrend[i-1]:
                upper_band.iloc[i] = supertrend[i-1]

        # Update lower band
        if lower_band.iloc[i] > supertrend[i-1] if not pd.isna(supertrend[i-1]) else False:
            if close.iloc[i-1] < supertrend[i-1]:
                lower_band.iloc[i] = supertrend[i-1]

        # Determine direction and supertrend value
        if pd.isna(supertrend[i-1]):
            supertrend[i] = upper_band.iloc[i] if close.iloc[i] <= hl_avg.iloc[i] else lower_band.iloc[i]
            direction[i] = -1 if close.iloc[i] <= hl_avg.iloc[i] else 1
        else:
            if supertrend[i-1] == upper_band.iloc[i-1] and close.iloc[i] <= upper_band.iloc[i]:
                supertrend[i] = upper_band.iloc[i]
                direction[i] = -1
            elif supertrend[i-1] == upper_band.iloc[i-1] and close.iloc[i] > upper_band.iloc[i]:
                supertrend[i] = lower_band.iloc[i]
                direction[i] = 1
            elif supertrend[i-1] == lower_band.iloc[i-1] and close.iloc[i] >= lower_band.iloc[i]:
                supertrend[i] = lower_band.iloc[i]
                direction[i] = 1
            elif supertrend[i-1] == lower_band.iloc[i-1] and close.iloc[i] < lower_band.iloc[i]:
                supertrend[i] = upper_band.iloc[i]
                direction[i] = -1

    result = pd.DataFrame({
        'supertrend': supertrend,
        'supertrend_direction': direction  # 1 = bullish, -1 = bearish
    })

    return result


def calculate_atr_enhanced(df: pd.DataFrame, period: int = 14) -> pd.DataFrame:
    """
    Calculate enhanced ATR with additional metrics.

    Args:
        df: DataFrame with OHLC data
        period: ATR period (default 14)

    Returns:
        DataFrame with ATR and related metrics
    """
    high = df['high']
    low = df['low']
    close = df['close']

    # True Range components
    tr1 = high - low
    tr2 = abs(high - close.shift(1))
    tr3 = abs(low - close.shift(1))
    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)

    # ATR
    atr = tr.rolling(window=period).mean()

    # ATR as percentage of price (normalized)
    atr_percent = (atr / close) * 100

    # ATR trend (is volatility increasing or decreasing?)
    atr_sma = atr.rolling(window=5).mean()
    atr_trend = atr - atr_sma  # Positive = increasing volatility

    result = pd.DataFrame({
        'atr': atr,
        'atr_percent': atr_percent,
        'atr_trend': atr_trend,
        'tr': tr
    })

    return result


def check_volatility_conditions(df: pd.DataFrame, min_atr_pct: float = 0.5, max_atr_pct: float = 5.0) -> bool:
    """
    Check if volatility conditions are suitable for trading.

    Args:
        df: DataFrame with ATR data
        min_atr_pct: Minimum ATR percentage (too low = ranging)
        max_atr_pct: Maximum ATR percentage (too high = extreme volatility)

    Returns:
        True if volatility is in acceptable range
    """
    if 'atr_percent' not in df.columns:
        return True  # No data, allow trade

    last_atr_pct = df['atr_percent'].iloc[-1]

    if pd.isna(last_atr_pct):
        return True

    return min_atr_pct <= last_atr_pct <= max_atr_pct


def add_volatility_indicators(df: pd.DataFrame,
                              bb_period: int = 20,
                              bb_std: float = 2.0,
                              st_period: int = 10,
                              st_mult: float = 3.0,
                              atr_period: int = 14) -> pd.DataFrame:
    """
    Add all volatility indicators to DataFrame.

    Args:
        df: DataFrame with OHLC data
        bb_period: Bollinger Bands period
        bb_std: Bollinger Bands standard deviation
        st_period: Supertrend ATR period
        st_mult: Supertrend multiplier
        atr_period: ATR period

    Returns:
        DataFrame with all volatility indicators added
    """
    out = df.copy()

    # Bollinger Bands
    bb = calculate_bollinger_bands(out, bb_period, bb_std)
    out['bb_upper'] = bb['bb_upper']
    out['bb_middle'] = bb['bb_middle']
    out['bb_lower'] = bb['bb_lower']
    out['bb_bandwidth'] = bb['bb_bandwidth']
    out['bb_percent_b'] = bb['bb_percent_b']

    # Supertrend
    st = calculate_supertrend(out, st_period, st_mult)
    out['supertrend'] = st['supertrend']
    out['supertrend_direction'] = st['supertrend_direction']

    # Enhanced ATR
    atr = calculate_atr_enhanced(out, atr_period)
    out['atr'] = atr['atr']
    out['atr_percent'] = atr['atr_percent']
    out['atr_trend'] = atr['atr_trend']
    out['tr'] = atr['tr']

    return out


def check_volatility_breakout(df: pd.DataFrame, lookback: int = 20) -> dict:
    """
    Check if there's a volatility breakout (Bollinger Band squeeze breakout).

    Args:
        df: DataFrame with Bollinger Bands data
        lookback: Period to check for squeeze

    Returns:
        Dictionary with breakout information
    """
    result = {
        'breakout': False,
        'direction': None,
        'squeeze_detected': False
    }

    if 'bb_bandwidth' not in df.columns or len(df) < lookback:
        return result

    # Check for squeeze (low bandwidth)
    recent_bandwidth = df['bb_bandwidth'].iloc[-lookback:]
    min_bandwidth = recent_bandwidth.min()
    current_bandwidth = df['bb_bandwidth'].iloc[-1]

    # Squeeze: current bandwidth near lowest of period
    if current_bandwidth <= min_bandwidth * 1.1:
        result['squeeze_detected'] = True

    # Check for breakout
    last_row = df.iloc[-1]
    prev_row = df.iloc[-2]

    # Bullish breakout: price was below/at middle band, now above
    if prev_row['close'] <= prev_row['bb_middle'] and last_row['close'] > last_row['bb_middle']:
        if result['squeeze_detected']:
            result['breakout'] = True
            result['direction'] = 'long'

    # Bearish breakout: price was above/at middle band, now below
    if prev_row['close'] >= prev_row['bb_middle'] and last_row['close'] < last_row['bb_middle']:
        if result['squeeze_detected']:
            result['breakout'] = True
            result['direction'] = 'short'

    return result
