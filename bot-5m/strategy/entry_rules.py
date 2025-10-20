"""Advanced Entry Rules - Multi-Layer Confirmation System."""
import pandas as pd
from utils.config import CFG
from utils.asset_config import get_asset_config
from indicators.market_structure import detect_market_structure, is_break_of_structure
from indicators.smart_money import add_smart_money_concepts, get_nearest_order_block
from indicators.momentum import add_momentum_indicators, check_momentum_confirmation
from indicators.volatility import add_volatility_indicators, check_volatility_conditions
from filters.session import check_session_filter
from filters.spread import check_spread_filter, estimate_spread_from_ohlc, check_liquidity_conditions


def add_all_indicators(df: pd.DataFrame) -> pd.DataFrame:
    """
    Add all indicators to DataFrame for analysis.

    Args:
        df: DataFrame with OHLC data

    Returns:
        DataFrame with all indicators added
    """
    out = df.copy()

    # Add volatility indicators (includes ATR, Bollinger, Supertrend)
    out = add_volatility_indicators(out)

    # Add momentum indicators (RSI, MACD, Stochastic, ADX)
    out = add_momentum_indicators(out)

    # Add smart money concepts (Order Blocks, FVG, Liquidity Sweeps)
    out = add_smart_money_concepts(out)

    return out


def detect_signals_v2(df_entry: pd.DataFrame,
                     df_htf_fast: pd.DataFrame,
                     df_htf_slow: pd.DataFrame,
                     symbol: str) -> list:
    """
    Detect entry signals using multi-layer confirmation system.

    LAYER 1: Market Structure (HTF)
    LAYER 2: Smart Money Concepts (OB, FVG)
    LAYER 3: Momentum Confirmation (RSI, MACD, Stoch, ADX)
    LAYER 4: Volatility Conditions
    LAYER 5: Contextual Filters (Session, Spread, Liquidity)

    Args:
        df_entry: DataFrame with 5m OHLC data for entry timeframe
        df_htf_fast: DataFrame with 15m data for fast trend
        df_htf_slow: DataFrame with 1h data for slow trend
        symbol: Asset symbol

    Returns:
        List of signal dictionaries
    """
    # Get asset-specific configuration
    asset_config = get_asset_config(symbol)

    # Add all indicators to all timeframes
    d_entry = add_all_indicators(df_entry.copy())
    d_fast = add_all_indicators(df_htf_fast.copy())
    d_slow = add_all_indicators(df_htf_slow.copy())

    # Use second-to-last candle to avoid repainting
    i = len(d_entry) - 2
    if i < 1:
        return []

    row = d_entry.iloc[i]
    prev = d_entry.iloc[i - 1]

    # Get timestamp for filters
    timestamp_ms = int(row['timestamp'])

    # ============================================================
    # LAYER 5: CONTEXTUAL FILTERS (Check first to avoid computation)
    # ============================================================

    # Session filter
    session_check = check_session_filter(timestamp_ms, symbol)
    if not session_check['allow_trade']:
        return []

    # Spread filter
    spread_pct = estimate_spread_from_ohlc(d_entry.iloc[:i+1], lookback=20)
    spread_check = check_spread_filter(symbol, spread_pct, asset_config['max_spread_multiplier'])
    if not spread_check['spread_ok']:
        return []

    # Liquidity filter
    liquidity_check = check_liquidity_conditions(d_entry.iloc[:i+1], min_volume_ratio=0.5)
    if not liquidity_check['liquidity_ok']:
        return []

    # Volatility range check
    if not check_volatility_conditions(d_entry.iloc[:i+1],
                                       asset_config['min_atr_percent'],
                                       asset_config['max_atr_percent']):
        return []

    # ============================================================
    # LAYER 1: MARKET STRUCTURE (HTF)
    # ============================================================

    # Check market structure on both HTF timeframes
    ms_fast = detect_market_structure(d_fast, lookback=5)
    ms_slow = detect_market_structure(d_slow, lookback=5)

    # Both HTF must agree on direction
    if ms_fast['structure'] == 'neutral' or ms_slow['structure'] == 'neutral':
        return []

    if ms_fast['structure'] != ms_slow['structure']:
        return []  # Divergent structure = no trade

    direction = ms_fast['structure']  # 'bullish' or 'bearish'
    trade_direction = 'long' if direction == 'bullish' else 'short'

    # Check for Break of Structure on entry timeframe
    if not is_break_of_structure(d_entry.iloc[:i+1], trade_direction, lookback=5):
        return []  # No BOS = no trade

    # ============================================================
    # LAYER 2: SMART MONEY CONCEPTS
    # ============================================================

    # Check for Order Block in entry direction
    nearest_ob = get_nearest_order_block(d_entry.iloc[:i+1], trade_direction, float(row['close']))

    # For optimal entries, we want price to be near an Order Block
    ob_near = False
    if nearest_ob:
        ob_distance = abs(row['close'] - nearest_ob['high'] if trade_direction == 'long' else row['close'] - nearest_ob['low'])
        ob_distance_pct = (ob_distance / row['close']) * 100

        # Price should be within 0.5% of OB for strong confirmation
        if ob_distance_pct < 0.5:
            ob_near = True

    # Check for Fair Value Gap (FVG)
    fvg_present = False
    if trade_direction == 'long' and row['bullish_fvg']:
        fvg_present = True
    elif trade_direction == 'short' and row['bearish_fvg']:
        fvg_present = True

    # Check for liquidity sweep (strong reversal signal)
    liquidity_sweep = False
    if trade_direction == 'long' and row['bullish_sweep']:
        liquidity_sweep = True
    elif trade_direction == 'short' and row['bearish_sweep']:
        liquidity_sweep = True

    # Smart Money score (0-3)
    smc_score = sum([ob_near, fvg_present, liquidity_sweep])

    # Need at least 1 SMC confirmation
    if smc_score < 1:
        return []

    # ============================================================
    # LAYER 3: MOMENTUM CONFIRMATION
    # ============================================================

    momentum_check = check_momentum_confirmation(row, trade_direction)

    # Need strong momentum (score >= 3 out of 4)
    if momentum_check['score'] < 3:
        return []

    # ============================================================
    # LAYER 4: VOLATILITY CONFIRMATION
    # ============================================================

    # Check Supertrend alignment
    supertrend_ok = False
    if trade_direction == 'long' and row['supertrend_direction'] == 1:
        supertrend_ok = True
    elif trade_direction == 'short' and row['supertrend_direction'] == -1:
        supertrend_ok = True

    if not supertrend_ok:
        return []

    # Check Bollinger Bands position
    bb_ok = False
    if trade_direction == 'long':
        # For longs, prefer price bouncing from lower BB or middle
        if row['bb_percent_b'] < 0.6:  # Below 60% of bands
            bb_ok = True
    else:
        # For shorts, prefer price bouncing from upper BB or middle
        if row['bb_percent_b'] > 0.4:  # Above 40% of bands
            bb_ok = True

    # ============================================================
    # LAYER 6: FINAL ENTRY TRIGGER
    # ============================================================

    # Entry trigger: Break of previous candle high/low
    entry_trigger = False
    if trade_direction == 'long' and row['close'] > prev['high']:
        entry_trigger = True
    elif trade_direction == 'short' and row['close'] < prev['low']:
        entry_trigger = True

    if not entry_trigger:
        return []

    # ============================================================
    # CALCULATE CONFIDENCE SCORE (out of 10)
    # ============================================================

    confidence_score = 0

    # Market Structure (2 points)
    if ms_fast['bos_bullish' if trade_direction == 'long' else 'bos_bearish']:
        confidence_score += 1
    if ms_slow['bos_bullish' if trade_direction == 'long' else 'bos_bearish']:
        confidence_score += 1

    # Smart Money (3 points max)
    confidence_score += smc_score

    # Momentum (4 points max)
    confidence_score += momentum_check['score']

    # Volatility (1 point)
    if bb_ok:
        confidence_score += 1

    # ============================================================
    # CHECK MINIMUM CONFIDENCE THRESHOLD
    # ============================================================

    min_confidence = asset_config['min_confidence_score']
    if confidence_score < min_confidence:
        return []

    # ============================================================
    # BUILD SIGNAL
    # ============================================================

    signal = {
        'timestamp': timestamp_ms,
        'side': trade_direction,
        'price': float(row['close']),
        'confidence_score': confidence_score,
        'max_score': 10,

        # Market Structure
        'ms_structure': direction,
        'ms_bos': True,

        # Smart Money
        'smc_score': smc_score,
        'order_block': nearest_ob if nearest_ob else None,
        'fvg': fvg_present,
        'liquidity_sweep': liquidity_sweep,

        # Momentum
        'momentum_score': momentum_check['score'],
        'rsi': momentum_check['details']['rsi'],
        'macd_histogram': momentum_check['details']['macd_histogram'],
        'adx': momentum_check['details']['adx'],
        'stoch_k': momentum_check['details']['stoch_k'],

        # Volatility
        'atr': float(row['atr']),
        'atr_percent': float(row['atr_percent']),
        'supertrend': float(row['supertrend']),
        'bb_percent_b': float(row['bb_percent_b']),

        # Filters
        'session': session_check['current_session'],
        'spread_pct': spread_pct,
        'volume_ratio': liquidity_check['volume_ratio'],
    }

    return [signal]


def format_signal_message(signal: dict, symbol: str, sl_tp: dict) -> str:
    """
    Format signal for notification.

    Args:
        signal: Signal dictionary
        symbol: Asset symbol
        sl_tp: Stop loss / take profit dictionary

    Returns:
        Formatted message string
    """
    icon = "🟢" if signal['side'] == "long" else "🔴"
    direction_text = "ACHAT" if signal['side'] == "long" else "VENTE"
    confidence_pct = (signal['confidence_score'] / signal['max_score']) * 100

    # Rating stars based on confidence
    if confidence_pct >= 80:
        rating = "⭐⭐⭐⭐⭐ EXCELLENT"
    elif confidence_pct >= 70:
        rating = "⭐⭐⭐⭐ TRÈS BON"
    elif confidence_pct >= 60:
        rating = "⭐⭐⭐ BON"
    else:
        rating = "⭐⭐ ACCEPTABLE"

    # Session quality
    session_quality = ""
    if signal['session'] == 'overlap':
        session_quality = "🟢 OPTIMAL"
    elif signal['session'] in ['london', 'newyork']:
        session_quality = "🟡 BON"
    else:
        session_quality = "⚪ MOYEN"

    # Build indicators triggered list
    indicators_triggered = []

    # Smart Money indicators
    if signal['order_block']:
        indicators_triggered.append("Order Block ✓")
    if signal['fvg']:
        indicators_triggered.append("Fair Value Gap ✓")
    if signal['liquidity_sweep']:
        indicators_triggered.append("Liquidity Sweep ✓")

    indicators_text = "\n   ".join(indicators_triggered) if indicators_triggered else "N/A"

    # Ultra-simplified format - focus on actionable info
    msg = (
        f"{icon} {direction_text} {symbol}\n"
        f"{'─'*30}\n"
        f"\n"
        f"💰 PRIX D'ENTRÉE\n"
        f"   → {signal['price']:.2f}\n"
        f"\n"
        f"🎯 OBJECTIFS DE PROFIT\n"
        f"   ✅ TP1: {sl_tp['take_profit_1']:.2f} (+{sl_tp['tp1_percentage']:.2f}%)\n"
        f"   ✅ TP2: {sl_tp['take_profit_2']:.2f} (+{sl_tp['tp2_percentage']:.2f}%)\n"
        f"\n"
        f"🛑 STOP LOSS (Protection)\n"
        f"   ❌ {sl_tp['stop_loss']:.2f} (-{sl_tp['sl_percentage']:.2f}%)\n"
        f"\n"
        f"📊 QUALITÉ DU SIGNAL\n"
        f"   {rating} ({confidence_pct:.0f}%)\n"
        f"   Risque/Gain: 1:{sl_tp['risk_reward_ratio']:.2f}\n"
        f"\n"
        f"📈 INDICATEURS DÉTECTÉS\n"
        f"   Tendance: {signal['ms_structure'].upper()}\n"
        f"   RSI: {signal['rsi']:.1f}\n"
        f"   ADX: {signal['adx']:.1f} (Force tendance)\n"
        f"   Stochastic: {signal['stoch_k']:.1f}\n"
        f"   Smart Money:\n"
        f"   {indicators_text}\n"
        f"\n"
        f"⏰ TIMING\n"
        f"   Session: {session_quality}\n"
    )

    return msg
