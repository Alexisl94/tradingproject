"""Market Structure Analysis - Higher Highs, Higher Lows, BOS, CHoCH."""
import pandas as pd
import numpy as np


def identify_swing_points(df: pd.DataFrame, lookback: int = 5) -> pd.DataFrame:
    """
    Identify swing highs and swing lows in price data.

    Args:
        df: DataFrame with OHLC data
        lookback: Number of bars to look back/forward for swing identification

    Returns:
        DataFrame with swing_high and swing_low columns (True/False)
    """
    out = df.copy()
    high = df['high'].values
    low = df['low'].values

    swing_highs = np.zeros(len(df), dtype=bool)
    swing_lows = np.zeros(len(df), dtype=bool)

    for i in range(lookback, len(df) - lookback):
        # Swing High: current high is highest in lookback window
        if high[i] == max(high[i-lookback:i+lookback+1]):
            swing_highs[i] = True

        # Swing Low: current low is lowest in lookback window
        if low[i] == min(low[i-lookback:i+lookback+1]):
            swing_lows[i] = True

    out['swing_high'] = swing_highs
    out['swing_low'] = swing_lows
    out['swing_high_price'] = out['high'].where(out['swing_high'])
    out['swing_low_price'] = out['low'].where(out['swing_low'])

    return out


def detect_market_structure(df: pd.DataFrame, lookback: int = 5) -> dict:
    """
    Detect market structure: Higher Highs/Higher Lows (HH/HL) or Lower Highs/Lower Lows (LH/LL).

    Args:
        df: DataFrame with OHLC data
        lookback: Lookback period for swing identification

    Returns:
        Dictionary with market structure information:
        - structure: 'bullish', 'bearish', or 'neutral'
        - last_higher_high: bool
        - last_higher_low: bool
        - last_lower_high: bool
        - last_lower_low: bool
        - bos_bullish: Break of Structure bullish detected
        - bos_bearish: Break of Structure bearish detected
        - choch: Change of Character detected
    """
    d = identify_swing_points(df, lookback)

    # Get last valid swing points
    swing_highs = d[d['swing_high']]['swing_high_price'].dropna()
    swing_lows = d[d['swing_low']]['swing_low_price'].dropna()

    result = {
        'structure': 'neutral',
        'last_higher_high': False,
        'last_higher_low': False,
        'last_lower_high': False,
        'last_lower_low': False,
        'bos_bullish': False,
        'bos_bearish': False,
        'choch': False,
        'last_swing_high': None,
        'last_swing_low': None,
    }

    # Need at least 2 swing highs and 2 swing lows
    if len(swing_highs) < 2 or len(swing_lows) < 2:
        return result

    # Get last 2 swing highs and lows
    last_swing_high = swing_highs.iloc[-1]
    prev_swing_high = swing_highs.iloc[-2]
    last_swing_low = swing_lows.iloc[-1]
    prev_swing_low = swing_lows.iloc[-2]

    result['last_swing_high'] = float(last_swing_high)
    result['last_swing_low'] = float(last_swing_low)

    # Check Higher High and Higher Low (Bullish structure)
    higher_high = last_swing_high > prev_swing_high
    higher_low = last_swing_low > prev_swing_low

    # Check Lower High and Lower Low (Bearish structure)
    lower_high = last_swing_high < prev_swing_high
    lower_low = last_swing_low < prev_swing_low

    result['last_higher_high'] = bool(higher_high)
    result['last_higher_low'] = bool(higher_low)
    result['last_lower_high'] = bool(lower_high)
    result['last_lower_low'] = bool(lower_low)

    # Determine structure
    if higher_high and higher_low:
        result['structure'] = 'bullish'
        result['bos_bullish'] = True
    elif lower_high and lower_low:
        result['structure'] = 'bearish'
        result['bos_bearish'] = True
    else:
        # Change of Character detected (structure break)
        result['structure'] = 'neutral'
        result['choch'] = True

    return result


def is_break_of_structure(df: pd.DataFrame, direction: str, lookback: int = 5) -> bool:
    """
    Check if there's a Break of Structure (BOS) in the specified direction.

    Args:
        df: DataFrame with OHLC data
        direction: 'long' or 'short'
        lookback: Lookback period

    Returns:
        True if BOS detected, False otherwise
    """
    structure = detect_market_structure(df, lookback)

    if direction == 'long':
        return structure['bos_bullish']
    elif direction == 'short':
        return structure['bos_bearish']

    return False


def get_market_bias_from_structure(df: pd.DataFrame, lookback: int = 5) -> str:
    """
    Get overall market bias based on market structure.

    Args:
        df: DataFrame with OHLC data
        lookback: Lookback period

    Returns:
        'long', 'short', or 'neutral'
    """
    structure = detect_market_structure(df, lookback)

    if structure['structure'] == 'bullish':
        return 'long'
    elif structure['structure'] == 'bearish':
        return 'short'
    else:
        return 'neutral'


def add_market_structure_columns(df: pd.DataFrame, lookback: int = 5) -> pd.DataFrame:
    """
    Add market structure analysis columns to DataFrame.

    Args:
        df: DataFrame with OHLC data
        lookback: Lookback period

    Returns:
        DataFrame with additional market structure columns
    """
    out = identify_swing_points(df, lookback)
    structure = detect_market_structure(df, lookback)

    # Add structure info as columns (repeated for all rows)
    out['ms_structure'] = structure['structure']
    out['ms_hh'] = structure['last_higher_high']
    out['ms_hl'] = structure['last_higher_low']
    out['ms_lh'] = structure['last_lower_high']
    out['ms_ll'] = structure['last_lower_low']
    out['ms_bos_bull'] = structure['bos_bullish']
    out['ms_bos_bear'] = structure['bos_bearish']
    out['ms_choch'] = structure['choch']

    return out
