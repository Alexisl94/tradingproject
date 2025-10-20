"""
Simplified Professional Entry Rules - 3 Core Indicators

PHILOSOPHY: Less is More
Focus on robust, universal indicators that work across all assets.

CORE STRATEGY:
1. TREND: Market Structure (HTF)
2. MOMENTUM: RSI + ADX
3. ENTRY: Break of Structure + Supertrend

Based on proven professional trading methodologies.
"""
import pandas as pd
from utils.config import CFG
from utils.asset_config import get_asset_config
from indicators.market_structure import detect_market_structure, is_break_of_structure
from indicators.momentum import add_momentum_indicators
from indicators.volatility import add_volatility_indicators
from filters.session import check_session_filter
from filters.spread import check_spread_filter, estimate_spread_from_ohlc, check_liquidity_conditions


def add_essential_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """
    Add only essential indicators.

    Args:
        df: DataFrame with OHLC data

    Returns:
        DataFrame with essential indicators
    """
    out = df.copy()

    # Volatility: ATR, Supertrend only
    out = add_volatility_indicators(out)

    # Momentum: RSI, ADX only (we'll filter later)
    out = add_momentum_indicators(out)

    return out


def detect_signals_simple(df_entry: pd.DataFrame,
                          df_htf_fast: pd.DataFrame,
                          df_htf_slow: pd.DataFrame,
                          symbol: str) -> list:
    """
    Simplified signal detection - Pro trader approach.

    CORE RULES:
    1. Trend confirmation (1 HTF minimum)
    2. Momentum alignment (RSI + ADX)
    3. Entry trigger (Break + Supertrend)
    4. Basic filters (session, volume, spread)

    Args:
        df_entry: 5m entry timeframe
        df_htf_fast: 15m fast trend
        df_htf_slow: 1h slow trend
        symbol: Asset symbol

    Returns:
        List of signals
    """
    # Get asset config
    asset_config = get_asset_config(symbol)
    asset_type = asset_config['asset_type']

    # Add indicators
    d_entry = add_essential_indicators(df_entry.copy())
    d_fast = add_essential_indicators(df_htf_fast.copy())
    d_slow = add_essential_indicators(df_htf_slow.copy())

    # Use second-to-last candle
    i = len(d_entry) - 2
    if i < 1:
        return []

    row = d_entry.iloc[i]
    prev = d_entry.iloc[i - 1]
    timestamp_ms = int(row['timestamp'])

    # ============================================================
    # FILTER 1: CONTEXTUAL FILTERS (Quick checks)
    # ============================================================

    # Session filter
    session_check = check_session_filter(timestamp_ms, symbol)
    if not session_check['allow_trade']:
        return []

    # Spread filter (relaxed)
    spread_pct = estimate_spread_from_ohlc(d_entry.iloc[:i+1], lookback=20)
    spread_check = check_spread_filter(symbol, spread_pct, max_spread_multiplier=3.5)
    if not spread_check['spread_ok']:
        return []

    # Volume filter (relaxed to 20%)
    liquidity_check = check_liquidity_conditions(d_entry.iloc[:i+1], min_volume_ratio=0.2)
    if not liquidity_check['liquidity_ok']:
        return []

    # ============================================================
    # RULE 1: TREND IDENTIFICATION (HTF)
    # ============================================================

    # Check both HTF, but accept if at least ONE is clear
    ms_fast = detect_market_structure(d_fast, lookback=5)
    ms_slow = detect_market_structure(d_slow, lookback=5)

    # Priority: Use 1h if clear, otherwise use 15m
    if ms_slow['structure'] in ['bullish', 'bearish']:
        trend_direction = ms_slow['structure']
        htf_source = '1h'
    elif ms_fast['structure'] in ['bullish', 'bearish']:
        trend_direction = ms_fast['structure']
        htf_source = '15m'
    else:
        # Both neutral = no trade
        return []

    trade_direction = 'long' if trend_direction == 'bullish' else 'short'

    # Optional: Check for Break of Structure on entry TF (adds confidence)
    has_bos = is_break_of_structure(d_entry.iloc[:i+1], trade_direction, lookback=5)

    # ============================================================
    # RULE 2: MOMENTUM CONFIRMATION (RSI + ADX)
    # ============================================================

    rsi = float(row['rsi'])
    adx = float(row['adx'])

    # ADX: Confirm trend strength (adapted by asset)
    adx_threshold = {
        'crypto': 25,      # More volatile
        'forex': 20,       # Trending
        'commodities': 20,
        'indices': 20,
    }.get(asset_type, 20)

    if adx < adx_threshold:
        return []  # Weak trend

    # RSI: Position confirmation (not extreme)
    rsi_ok = False

    if trade_direction == 'long':
        # For longs: RSI should be bullish but not overbought
        # Sweet spot: 40-70
        if asset_type == 'crypto':
            rsi_ok = 35 <= rsi <= 70  # Wider range for crypto
        else:
            rsi_ok = 40 <= rsi <= 70

    else:  # short
        # For shorts: RSI should be bearish but not oversold
        # Sweet spot: 30-60
        if asset_type == 'crypto':
            rsi_ok = 30 <= rsi <= 65
        else:
            rsi_ok = 30 <= rsi <= 60

    if not rsi_ok:
        return []  # RSI in wrong zone

    # ============================================================
    # RULE 3: ENTRY TRIGGER
    # ============================================================

    # A. Supertrend alignment (confirms direction)
    supertrend_aligned = False
    if trade_direction == 'long' and row['supertrend_direction'] == 1:
        supertrend_aligned = True
    elif trade_direction == 'short' and row['supertrend_direction'] == -1:
        supertrend_aligned = True

    if not supertrend_aligned:
        return []  # Against supertrend

    # B. Break of previous candle (entry trigger)
    entry_triggered = False
    if trade_direction == 'long' and row['close'] > prev['high']:
        entry_triggered = True
    elif trade_direction == 'short' and row['close'] < prev['low']:
        entry_triggered = True

    if not entry_triggered:
        return []  # No trigger yet

    # ============================================================
    # CALCULATE CONFIDENCE (Simplified 0-5 scale)
    # ============================================================

    confidence = 0

    # Trend strength (0-2 points)
    if htf_source == '1h':
        confidence += 2  # Strong (1h trend)
    else:
        confidence += 1  # Moderate (15m trend)

    # BOS present (0-1 point)
    if has_bos:
        confidence += 1

    # ADX strength (0-1 point)
    if adx >= adx_threshold + 10:
        confidence += 1  # Very strong trend

    # RSI in optimal zone (0-1 point)
    if trade_direction == 'long' and 50 <= rsi <= 60:
        confidence += 1  # Sweet spot for longs
    elif trade_direction == 'short' and 40 <= rsi <= 50:
        confidence += 1  # Sweet spot for shorts

    # Min confidence: 2/5 (40%)
    if confidence < 2:
        return []

    # ============================================================
    # BUILD SIGNAL
    # ============================================================

    signal = {
        'timestamp': timestamp_ms,
        'side': trade_direction,
        'price': float(row['close']),
        'confidence_score': confidence,
        'max_score': 5,

        # Trend
        'trend_direction': trend_direction,
        'htf_source': htf_source,
        'has_bos': has_bos,

        # Momentum
        'rsi': rsi,
        'adx': adx,

        # Volatility
        'atr': float(row['atr']),
        'atr_percent': float(row['atr_percent']),
        'supertrend': float(row['supertrend']),

        # Context
        'session': session_check['current_session'],
        'spread_pct': spread_pct,
        'volume_ratio': liquidity_check['volume_ratio'],
    }

    return [signal]


def get_precision_for_symbol(symbol: str, price: float) -> int:
    """
    Get appropriate decimal precision for symbol.

    Args:
        symbol: Trading symbol
        price: Current price

    Returns:
        Number of decimal places to display
    """
    from utils.asset_config import get_asset_type

    asset_type = get_asset_type(symbol)

    # Forex: 4-5 decimals (pips precision)
    if asset_type == 'forex':
        # JPY pairs use 2-3 decimals, others 4-5
        if 'JPY' in symbol.upper():
            return 3
        return 5

    # Crypto: depends on price
    elif asset_type == 'crypto':
        if price >= 1000:  # BTC
            return 2
        elif price >= 100:  # ETH, BNB
            return 2
        elif price >= 1:
            return 3
        else:
            return 6

    # Commodities (Gold): 2 decimals
    elif asset_type == 'commodities':
        if 'XAU' in symbol.upper() or 'GOLD' in symbol.upper():
            return 2
        return 2

    # Indices: 2 decimals
    elif asset_type == 'indices':
        return 2

    # Default: 2 decimals
    return 2


def format_signal_message_simple(signal: dict, symbol: str, sl_tp: dict) -> str:
    """
    Format simplified signal message with adaptive precision.

    Args:
        signal: Signal dictionary
        symbol: Asset symbol
        sl_tp: SL/TP levels

    Returns:
        Formatted message
    """
    icon = "🟢" if signal['side'] == "long" else "🔴"
    direction = "ACHAT" if signal['side'] == "long" else "VENTE"
    confidence_pct = (signal['confidence_score'] / signal['max_score']) * 100

    # Get precision for this symbol
    precision = get_precision_for_symbol(symbol, signal['price'])

    # Rating
    if confidence_pct >= 80:
        rating = "⭐⭐⭐⭐⭐ EXCELLENT"
    elif confidence_pct >= 60:
        rating = "⭐⭐⭐⭐ TRÈS BON"
    elif confidence_pct >= 40:
        rating = "⭐⭐⭐ BON"
    else:
        rating = "⭐⭐ ACCEPTABLE"

    msg = (
        f"{icon} {direction} {symbol}\n"
        f"{'─'*30}\n"
        f"\n"
        f"💰 ENTRÉE: {signal['price']:.{precision}f}\n"
        f"\n"
        f"🎯 OBJECTIFS\n"
        f"   TP1: {sl_tp['take_profit_1']:.{precision}f} (+{sl_tp['tp1_percentage']:.1f}%)\n"
        f"   TP2: {sl_tp['take_profit_2']:.{precision}f} (+{sl_tp['tp2_percentage']:.1f}%)\n"
        f"\n"
        f"🛑 PROTECTION\n"
        f"   SL: {sl_tp['stop_loss']:.{precision}f} (-{sl_tp['sl_percentage']:.1f}%)\n"
        f"   R:R = 1:{sl_tp['risk_reward_ratio']:.1f}\n"
        f"\n"
        f"📊 ANALYSE\n"
        f"   {rating}\n"
        f"   Confiance: {confidence_pct:.0f}%\n"
        f"\n"
        f"📈 INDICATEURS\n"
        f"   Trend {signal['htf_source']}: {signal['trend_direction'].upper()}\n"
        f"   RSI: {signal['rsi']:.0f}\n"
        f"   ADX: {signal['adx']:.0f} (Force tendance)\n"
        f"   {'✅ Break of Structure' if signal['has_bos'] else '⚪ Pas de BOS'}\n"
        f"\n"
        f"⏰ Session: {signal['session'].upper()}\n"
        f"\n"
        f"💡 Stratégie simplifiée (3 piliers)\n"
    )

    return msg
