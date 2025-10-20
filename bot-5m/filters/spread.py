"""Spread and slippage filters for optimal execution."""
import pandas as pd
import numpy as np


def calculate_spread_pct(bid: float, ask: float) -> float:
    """
    Calculate spread as percentage of mid price.

    Args:
        bid: Bid price
        ask: Ask price

    Returns:
        Spread percentage
    """
    if bid <= 0 or ask <= 0:
        return 0.0

    mid = (bid + ask) / 2
    spread = ask - bid
    spread_pct = (spread / mid) * 100

    return spread_pct


def estimate_spread_from_ohlc(df: pd.DataFrame, lookback: int = 20) -> float:
    """
    Estimate average spread from OHLC data.

    For assets where we don't have bid/ask, estimate spread from:
    - High-Low range
    - Volatility
    - Price level

    Args:
        df: DataFrame with OHLC data
        lookback: Number of bars to analyze

    Returns:
        Estimated spread as percentage
    """
    if len(df) < lookback:
        return 0.0

    recent = df.iloc[-lookback:]

    # Average spread estimate: use typical intrabar range
    avg_hl_range = (recent['high'] - recent['low']).mean()
    avg_price = recent['close'].mean()

    # Estimate spread as fraction of typical range
    estimated_spread_pct = (avg_hl_range / avg_price) * 100 * 0.3  # 30% of typical range

    return estimated_spread_pct


def get_asset_typical_spread(symbol: str) -> float:
    """
    Get typical spread for asset type (as percentage).

    These are approximate typical spreads during normal market conditions.

    Args:
        symbol: Asset symbol

    Returns:
        Typical spread percentage
    """
    symbol = symbol.upper()

    # Major Forex pairs (tight spreads)
    if any(pair in symbol for pair in ['EUR/USD', 'GBP/USD', 'USD/JPY', 'AUD/USD', 'USD/CAD']):
        return 0.01  # ~1 pip on majors

    # Minor Forex pairs
    if '/' in symbol and ('USD' in symbol or 'EUR' in symbol or 'GBP' in symbol):
        return 0.02  # ~2 pips

    # Exotic Forex pairs
    if '/' in symbol:
        return 0.05  # ~5 pips

    # Major indices (futures-based, tight spreads)
    if any(x in symbol for x in ['SPX', 'SP500', 'ES', 'NDX', 'NQ', 'NASDAQ']):
        return 0.01  # ~0.01%

    # European indices (DAX, etc)
    if any(x in symbol for x in ['DAX', 'FTSE', 'CAC']):
        return 0.02  # ~0.02%

    # Gold (XAUUSD)
    if 'XAU' in symbol or 'GOLD' in symbol:
        return 0.02  # ~$0.50 on $2000 gold

    # Major crypto (BTC, ETH)
    if 'BTC' in symbol or 'ETH' in symbol:
        return 0.05  # ~0.05% on major exchanges

    # Altcoins
    if any(x in symbol for x in ['USDT', 'BUSD', 'USDC']):
        return 0.10  # ~0.1%

    # Default
    return 0.05


def check_spread_filter(symbol: str, estimated_spread_pct: float, max_spread_multiplier: float = 2.5) -> dict:
    """
    Check if spread is acceptable for trading.

    Reject trades if spread is too wide (indicates low liquidity or high volatility).

    Args:
        symbol: Asset symbol
        estimated_spread_pct: Current estimated spread percentage
        max_spread_multiplier: Maximum allowed spread as multiple of typical spread

    Returns:
        Dictionary with spread filter results
    """
    typical_spread = get_asset_typical_spread(symbol)
    max_allowed_spread = typical_spread * max_spread_multiplier

    result = {
        'typical_spread_pct': typical_spread,
        'current_spread_pct': estimated_spread_pct,
        'max_allowed_pct': max_allowed_spread,
        'spread_ok': estimated_spread_pct <= max_allowed_spread,
        'spread_ratio': estimated_spread_pct / typical_spread if typical_spread > 0 else 1.0
    }

    return result


def calculate_slippage_cost(entry_price: float, spread_pct: float) -> float:
    """
    Calculate expected slippage cost.

    Args:
        entry_price: Entry price
        spread_pct: Spread as percentage

    Returns:
        Slippage cost in price units
    """
    return entry_price * (spread_pct / 100) / 2  # Half spread as cost


def adjust_stop_loss_for_spread(stop_loss: float, entry_price: float, direction: str, spread_pct: float) -> float:
    """
    Adjust stop loss to account for spread.

    Args:
        stop_loss: Original SL level
        entry_price: Entry price
        direction: 'long' or 'short'
        spread_pct: Spread percentage

    Returns:
        Adjusted stop loss
    """
    spread_buffer = entry_price * (spread_pct / 100)

    if direction == 'long':
        # For longs, widen SL slightly to avoid being stopped by spread
        adjusted_sl = stop_loss - spread_buffer
    else:
        # For shorts, widen SL upward
        adjusted_sl = stop_loss + spread_buffer

    return adjusted_sl


def check_liquidity_conditions(df: pd.DataFrame, min_volume_ratio: float = 0.5) -> dict:
    """
    Check if liquidity conditions are adequate for trading.

    Args:
        df: DataFrame with volume data
        min_volume_ratio: Minimum volume as ratio of average (0.5 = 50% of average)

    Returns:
        Dictionary with liquidity check results
    """
    result = {
        'liquidity_ok': False,
        'volume_ratio': 0.0,
        'avg_volume': 0.0,
        'current_volume': 0.0
    }

    if len(df) < 20:
        result['liquidity_ok'] = True  # Not enough data, allow
        return result

    # Calculate average volume
    avg_volume = df['volume'].iloc[-20:].mean()
    current_volume = df['volume'].iloc[-1]

    volume_ratio = current_volume / avg_volume if avg_volume > 0 else 1.0

    result['avg_volume'] = float(avg_volume)
    result['current_volume'] = float(current_volume)
    result['volume_ratio'] = float(volume_ratio)
    result['liquidity_ok'] = volume_ratio >= min_volume_ratio

    return result


def add_spread_estimates(df: pd.DataFrame, symbol: str) -> pd.DataFrame:
    """
    Add spread estimates to DataFrame.

    Args:
        df: DataFrame with OHLC data
        symbol: Asset symbol

    Returns:
        DataFrame with spread estimates added
    """
    out = df.copy()

    # Estimate spread from OHLC
    out['spread_estimate_pct'] = np.nan

    for i in range(20, len(out)):
        spread = estimate_spread_from_ohlc(out.iloc[:i+1], lookback=20)
        out.loc[out.index[i], 'spread_estimate_pct'] = spread

    # Add typical spread for reference
    out['typical_spread_pct'] = get_asset_typical_spread(symbol)

    return out
