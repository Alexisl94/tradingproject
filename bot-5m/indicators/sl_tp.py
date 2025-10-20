"""Enhanced Stop Loss and Take Profit calculation with multi-target system."""
import pandas as pd
from utils.asset_config import get_asset_config


def calculate_atr(df: pd.DataFrame, period: int = 14) -> pd.Series:
    """
    Calculate Average True Range (ATR).

    Args:
        df: DataFrame with OHLC data
        period: Period for ATR calculation

    Returns:
        Series with ATR values
    """
    high = df['high']
    low = df['low']
    close = df['close']

    tr1 = high - low
    tr2 = abs(high - close.shift(1))
    tr3 = abs(low - close.shift(1))

    tr = pd.concat([tr1, tr2, tr3], axis=1).max(axis=1)
    atr = tr.rolling(window=period).mean()

    return atr


def calculate_sl_tp_v2(df: pd.DataFrame, entry_price: float, side: str, symbol: str) -> dict:
    """
    Calculate Stop Loss and multiple Take Profit levels using ATR and asset-specific config.

    Multi-target approach:
    - TP1 (50% position): 2x ATR
    - TP2 (30% position): 3.5x ATR
    - TP3 (20% position): Trail with Supertrend

    Args:
        df: DataFrame with OHLC data and indicators
        entry_price: Entry price for the position
        side: 'long' or 'short'
        symbol: Asset symbol

    Returns:
        Dictionary with SL/TP levels and metrics
    """
    # Get asset-specific configuration
    config = get_asset_config(symbol)

    # Calculate ATR if not already in DataFrame
    if 'atr' not in df.columns:
        atr = calculate_atr(df, period=14)
    else:
        atr = df['atr']

    current_atr = float(atr.iloc[-1])

    # Get multipliers from asset config
    sl_multiplier = config['sl_atr_multiplier']
    tp1_multiplier = config['tp1_atr_multiplier']
    tp2_multiplier = config['tp2_atr_multiplier']

    # Calculate distances
    sl_distance = current_atr * sl_multiplier
    tp1_distance = current_atr * tp1_multiplier
    tp2_distance = current_atr * tp2_multiplier

    # Calculate levels based on direction
    if side == "long":
        stop_loss = entry_price - sl_distance
        take_profit_1 = entry_price + tp1_distance
        take_profit_2 = entry_price + tp2_distance

        # For TP3, use Supertrend as trailing stop
        if 'supertrend' in df.columns:
            supertrend_level = float(df['supertrend'].iloc[-1])
            take_profit_3 = supertrend_level if supertrend_level > entry_price else take_profit_2 * 1.2
        else:
            take_profit_3 = entry_price + (tp2_distance * 1.5)

    else:  # short
        stop_loss = entry_price + sl_distance
        take_profit_1 = entry_price - tp1_distance
        take_profit_2 = entry_price - tp2_distance

        # For TP3, use Supertrend as trailing stop
        if 'supertrend' in df.columns:
            supertrend_level = float(df['supertrend'].iloc[-1])
            take_profit_3 = supertrend_level if supertrend_level < entry_price else take_profit_2 * 0.8
        else:
            take_profit_3 = entry_price - (tp2_distance * 1.5)

    # Calculate percentages
    sl_pct = (abs(entry_price - stop_loss) / entry_price) * 100
    tp1_pct = (abs(take_profit_1 - entry_price) / entry_price) * 100
    tp2_pct = (abs(take_profit_2 - entry_price) / entry_price) * 100
    tp3_pct = (abs(take_profit_3 - entry_price) / entry_price) * 100

    # Calculate Risk/Reward ratios
    risk = abs(entry_price - stop_loss)
    reward_1 = abs(take_profit_1 - entry_price)
    reward_2 = abs(take_profit_2 - entry_price)
    reward_3 = abs(take_profit_3 - entry_price)

    rr_1 = reward_1 / risk if risk > 0 else 0
    rr_2 = reward_2 / risk if risk > 0 else 0
    rr_3 = reward_3 / risk if risk > 0 else 0

    # Calculate average R:R (weighted by position sizes)
    avg_rr = (rr_1 * 0.5) + (rr_2 * 0.3) + (rr_3 * 0.2)

    # Consider Order Block as alternative SL
    alternative_sl = None
    if 'ob_high' in df.columns and 'ob_low' in df.columns:
        last_ob_high = df['ob_high'].dropna().iloc[-1] if len(df['ob_high'].dropna()) > 0 else None
        last_ob_low = df['ob_low'].dropna().iloc[-1] if len(df['ob_low'].dropna()) > 0 else None

        if side == 'long' and last_ob_low is not None:
            # For longs, SL just below OB low
            alternative_sl = float(last_ob_low) - (current_atr * 0.3)
        elif side == 'short' and last_ob_high is not None:
            # For shorts, SL just above OB high
            alternative_sl = float(last_ob_high) + (current_atr * 0.3)

    # Determine precision based on asset type
    asset_type = config.get('asset_type', 'crypto')

    # Set precision for rounding
    if asset_type == 'forex':
        if 'JPY' in symbol.upper():
            precision = 3
        else:
            precision = 5
    elif asset_type == 'crypto':
        if entry_price >= 1000:
            precision = 2
        elif entry_price >= 100:
            precision = 2
        elif entry_price >= 1:
            precision = 3
        else:
            precision = 6
    else:  # commodities, indices
        precision = 2

    return {
        # Primary SL/TP levels (with adaptive precision)
        'stop_loss': round(stop_loss, precision),
        'take_profit_1': round(take_profit_1, precision),
        'take_profit_2': round(take_profit_2, precision),
        'take_profit_3': round(take_profit_3, precision),

        # Percentages
        'sl_percentage': round(sl_pct, 2),
        'tp1_percentage': round(tp1_pct, 2),
        'tp2_percentage': round(tp2_pct, 2),
        'tp3_percentage': round(tp3_pct, 2),

        # Risk/Reward
        'risk_reward_ratio': round(avg_rr, 2),
        'rr_tp1': round(rr_1, 2),
        'rr_tp2': round(rr_2, 2),
        'rr_tp3': round(rr_3, 2),

        # Position sizing
        'tp1_size_pct': 50,
        'tp2_size_pct': 30,
        'tp3_size_pct': 20,

        # Metrics
        'atr': round(current_atr, precision),
        'sl_multiplier': sl_multiplier,
        'tp1_multiplier': tp1_multiplier,
        'tp2_multiplier': tp2_multiplier,

        # Alternative levels
        'alternative_sl': round(alternative_sl, precision) if alternative_sl else None,
        'use_order_block_sl': alternative_sl is not None,
    }


def calculate_position_size(account_balance: float,
                           risk_percent: float,
                           entry_price: float,
                           stop_loss: float,
                           symbol: str) -> dict:
    """
    Calculate position size based on risk percentage.

    Args:
        account_balance: Account balance in base currency
        risk_percent: Risk percentage per trade (e.g., 1.0 for 1%)
        entry_price: Entry price
        stop_loss: Stop loss price
        symbol: Asset symbol

    Returns:
        Dictionary with position sizing information
    """
    # Risk amount in account currency
    risk_amount = account_balance * (risk_percent / 100)

    # Risk per unit
    risk_per_unit = abs(entry_price - stop_loss)

    # Position size (number of units/contracts)
    if risk_per_unit > 0:
        position_size = risk_amount / risk_per_unit
    else:
        position_size = 0

    # Position value
    position_value = position_size * entry_price

    # Leverage required (if applicable)
    leverage_required = position_value / account_balance if account_balance > 0 else 0

    return {
        'position_size': round(position_size, 4),
        'position_value': round(position_value, 2),
        'risk_amount': round(risk_amount, 2),
        'risk_per_unit': round(risk_per_unit, 4),
        'risk_percent': risk_percent,
        'leverage_required': round(leverage_required, 2)
    }


def get_trailing_stop_level(df: pd.DataFrame, side: str, entry_price: float) -> float:
    """
    Get current trailing stop level based on Supertrend.

    Args:
        df: DataFrame with Supertrend indicator
        side: 'long' or 'short'
        entry_price: Entry price

    Returns:
        Current trailing stop level
    """
    if 'supertrend' not in df.columns:
        return entry_price  # No trailing if no Supertrend

    current_supertrend = float(df['supertrend'].iloc[-1])
    current_direction = int(df['supertrend_direction'].iloc[-1])

    # For longs, trail with bullish Supertrend
    if side == 'long' and current_direction == 1:
        return current_supertrend if current_supertrend < entry_price else entry_price

    # For shorts, trail with bearish Supertrend
    if side == 'short' and current_direction == -1:
        return current_supertrend if current_supertrend > entry_price else entry_price

    return entry_price


def should_move_to_breakeven(current_price: float,
                            entry_price: float,
                            take_profit_1: float,
                            side: str) -> bool:
    """
    Check if stop loss should be moved to breakeven.

    Move to breakeven when price reaches 50% of distance to TP1.

    Args:
        current_price: Current market price
        entry_price: Entry price
        take_profit_1: First take profit level
        side: 'long' or 'short'

    Returns:
        True if should move to breakeven
    """
    distance_to_tp1 = abs(take_profit_1 - entry_price)
    threshold = entry_price + (distance_to_tp1 * 0.5) if side == 'long' else entry_price - (distance_to_tp1 * 0.5)

    if side == 'long':
        return current_price >= threshold
    else:
        return current_price <= threshold
