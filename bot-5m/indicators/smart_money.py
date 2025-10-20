"""Smart Money Concepts - Order Blocks, Fair Value Gaps, Liquidity."""
import pandas as pd
import numpy as np


def identify_order_blocks(df: pd.DataFrame, lookback: int = 10) -> pd.DataFrame:
    """
    Identify Order Blocks (OB) - zones where institutional orders were placed.

    An Order Block is the last bullish/bearish candle before a strong move in the opposite direction.

    Args:
        df: DataFrame with OHLC data
        lookback: Number of bars to look back for OB validation

    Returns:
        DataFrame with order block information
    """
    out = df.copy()

    bullish_ob = []
    bearish_ob = []

    for i in range(lookback, len(df) - 1):
        current = df.iloc[i]
        next_candle = df.iloc[i + 1]

        # Bullish Order Block: bearish candle followed by strong bullish move
        # Look for last down-close before price rallies
        if current['close'] < current['open']:  # Bearish candle
            # Check if next candles show strong bullish move
            future_highs = df.iloc[i+1:min(i+1+lookback, len(df))]['high']
            if len(future_highs) > 0 and future_highs.max() > current['high'] * 1.005:  # 0.5% rally
                bullish_ob.append({
                    'index': i,
                    'high': float(current['high']),
                    'low': float(current['low']),
                    'timestamp': int(current['timestamp'])
                })

        # Bearish Order Block: bullish candle followed by strong bearish move
        # Look for last up-close before price drops
        if current['close'] > current['open']:  # Bullish candle
            # Check if next candles show strong bearish move
            future_lows = df.iloc[i+1:min(i+1+lookback, len(df))]['low']
            if len(future_lows) > 0 and future_lows.min() < current['low'] * 0.995:  # 0.5% drop
                bearish_ob.append({
                    'index': i,
                    'high': float(current['high']),
                    'low': float(current['low']),
                    'timestamp': int(current['timestamp'])
                })

    out['bullish_ob'] = False
    out['bearish_ob'] = False
    out['ob_high'] = np.nan
    out['ob_low'] = np.nan

    for ob in bullish_ob:
        out.loc[ob['index'], 'bullish_ob'] = True
        out.loc[ob['index'], 'ob_high'] = ob['high']
        out.loc[ob['index'], 'ob_low'] = ob['low']

    for ob in bearish_ob:
        out.loc[ob['index'], 'bearish_ob'] = True
        out.loc[ob['index'], 'ob_high'] = ob['high']
        out.loc[ob['index'], 'ob_low'] = ob['low']

    return out


def identify_fair_value_gaps(df: pd.DataFrame, min_gap_pct: float = 0.1) -> pd.DataFrame:
    """
    Identify Fair Value Gaps (FVG) / Imbalances.

    A FVG occurs when there's a gap between candle 1's high/low and candle 3's low/high.
    This represents inefficiency in price discovery that tends to get filled.

    Args:
        df: DataFrame with OHLC data
        min_gap_pct: Minimum gap size as percentage of price (default 0.1%)

    Returns:
        DataFrame with FVG information
    """
    out = df.copy()

    bullish_fvg = []
    bearish_fvg = []

    for i in range(2, len(df)):
        candle_1 = df.iloc[i - 2]
        candle_2 = df.iloc[i - 1]
        candle_3 = df.iloc[i]

        # Bullish FVG: Gap between candle 1 high and candle 3 low
        # Price moves up so fast that it leaves a gap
        if candle_1['high'] < candle_3['low']:
            gap_size = candle_3['low'] - candle_1['high']
            gap_pct = (gap_size / candle_1['high']) * 100

            if gap_pct >= min_gap_pct:
                bullish_fvg.append({
                    'index': i,
                    'top': float(candle_3['low']),
                    'bottom': float(candle_1['high']),
                    'gap_pct': float(gap_pct)
                })

        # Bearish FVG: Gap between candle 1 low and candle 3 high
        # Price moves down so fast that it leaves a gap
        if candle_1['low'] > candle_3['high']:
            gap_size = candle_1['low'] - candle_3['high']
            gap_pct = (gap_size / candle_1['low']) * 100

            if gap_pct >= min_gap_pct:
                bearish_fvg.append({
                    'index': i,
                    'top': float(candle_1['low']),
                    'bottom': float(candle_3['high']),
                    'gap_pct': float(gap_pct)
                })

    out['bullish_fvg'] = False
    out['bearish_fvg'] = False
    out['fvg_top'] = np.nan
    out['fvg_bottom'] = np.nan
    out['fvg_gap_pct'] = np.nan

    for fvg in bullish_fvg:
        out.loc[fvg['index'], 'bullish_fvg'] = True
        out.loc[fvg['index'], 'fvg_top'] = fvg['top']
        out.loc[fvg['index'], 'fvg_bottom'] = fvg['bottom']
        out.loc[fvg['index'], 'fvg_gap_pct'] = fvg['gap_pct']

    for fvg in bearish_fvg:
        out.loc[fvg['index'], 'bearish_fvg'] = True
        out.loc[fvg['index'], 'fvg_top'] = fvg['top']
        out.loc[fvg['index'], 'fvg_bottom'] = fvg['bottom']
        out.loc[fvg['index'], 'fvg_gap_pct'] = fvg['gap_pct']

    return out


def detect_liquidity_sweep(df: pd.DataFrame, lookback: int = 20) -> pd.DataFrame:
    """
    Detect liquidity sweeps (stop hunts).

    A liquidity sweep occurs when price briefly breaks a swing high/low to trigger stops,
    then immediately reverses. This is a common institutional manipulation tactic.

    Args:
        df: DataFrame with OHLC data
        lookback: Period to check for swing points

    Returns:
        DataFrame with liquidity sweep detection
    """
    out = df.copy()

    bullish_sweep = []
    bearish_sweep = []

    for i in range(lookback, len(df) - 1):
        current = df.iloc[i]
        next_candle = df.iloc[i + 1]

        # Look for recent swing low
        recent_lows = df.iloc[max(0, i-lookback):i]['low']
        if len(recent_lows) > 0:
            swing_low = recent_lows.min()

            # Bullish liquidity sweep: current candle breaks swing low, then closes higher
            if current['low'] < swing_low and current['close'] > current['open']:
                if current['close'] > swing_low:  # Closes back above the sweep level
                    bullish_sweep.append(i)

        # Look for recent swing high
        recent_highs = df.iloc[max(0, i-lookback):i]['high']
        if len(recent_highs) > 0:
            swing_high = recent_highs.max()

            # Bearish liquidity sweep: current candle breaks swing high, then closes lower
            if current['high'] > swing_high and current['close'] < current['open']:
                if current['close'] < swing_high:  # Closes back below the sweep level
                    bearish_sweep.append(i)

    out['bullish_sweep'] = False
    out['bearish_sweep'] = False

    for idx in bullish_sweep:
        out.loc[idx, 'bullish_sweep'] = True

    for idx in bearish_sweep:
        out.loc[idx, 'bearish_sweep'] = True

    return out


def get_nearest_order_block(df: pd.DataFrame, direction: str, current_price: float) -> dict:
    """
    Get the nearest unfilled order block in the specified direction.

    Args:
        df: DataFrame with order block data (from identify_order_blocks)
        direction: 'long' or 'short'
        current_price: Current market price

    Returns:
        Dictionary with order block info or None if no OB found
    """
    if direction == 'long':
        # Look for bullish OB below current price
        bullish_obs = df[df['bullish_ob'] == True].copy()
        if len(bullish_obs) == 0:
            return None

        # Filter for OBs below current price
        valid_obs = bullish_obs[bullish_obs['ob_high'] < current_price]
        if len(valid_obs) == 0:
            return None

        # Get nearest OB (highest one below price)
        nearest = valid_obs.iloc[-1]
        return {
            'high': float(nearest['ob_high']),
            'low': float(nearest['ob_low']),
            'type': 'bullish'
        }

    elif direction == 'short':
        # Look for bearish OB above current price
        bearish_obs = df[df['bearish_ob'] == True].copy()
        if len(bearish_obs) == 0:
            return None

        # Filter for OBs above current price
        valid_obs = bearish_obs[bearish_obs['ob_low'] > current_price]
        if len(valid_obs) == 0:
            return None

        # Get nearest OB (lowest one above price)
        nearest = valid_obs.iloc[-1]
        return {
            'high': float(nearest['ob_high']),
            'low': float(nearest['ob_low']),
            'type': 'bearish'
        }

    return None


def add_smart_money_concepts(df: pd.DataFrame) -> pd.DataFrame:
    """
    Add all smart money concept indicators to DataFrame.

    Args:
        df: DataFrame with OHLC data

    Returns:
        DataFrame with SMC indicators added
    """
    out = df.copy()

    # Add Order Blocks
    out = identify_order_blocks(out)

    # Add Fair Value Gaps
    out = identify_fair_value_gaps(out)

    # Add Liquidity Sweeps
    out = detect_liquidity_sweep(out)

    return out
