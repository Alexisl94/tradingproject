"""Diagnostic tool to understand why signals are not being generated."""
import time
from datetime import datetime
from utils.config import CFG
from utils.logger import get_logger
from utils.asset_config import get_asset_config
from data_feed.ccxt_feed import fetch_ohlcv_smart
from strategy.entry_rules import add_all_indicators
from indicators.market_structure import detect_market_structure, is_break_of_structure
from indicators.smart_money import get_nearest_order_block
from indicators.momentum import check_momentum_confirmation
from indicators.volatility import check_volatility_conditions
from filters.session import check_session_filter
from filters.spread import check_spread_filter, estimate_spread_from_ohlc, check_liquidity_conditions

log = get_logger()


def diagnose_symbol(symbol: str):
    """Diagnose why a symbol is not generating signals."""
    print(f"\n{'='*80}")
    print(f"DIAGNOSTIC: {symbol}")
    print(f"{'='*80}\n")

    try:
        # Get asset config
        asset_config = get_asset_config(symbol)
        print(f"📋 Asset Type: {asset_config['asset_type']}")
        print(f"📋 Min Confidence Required: {asset_config['min_confidence_score']}/10")
        print(f"📋 ADX Min: {asset_config['adx_min']}")

        # Fetch data
        print(f"\n📥 Fetching data...")
        df_entry = fetch_ohlcv_smart(symbol, CFG['tf_entry'], 400)
        df_htf_fast = fetch_ohlcv_smart(symbol, CFG['tf_trend_fast'], 300)
        df_htf_slow = fetch_ohlcv_smart(symbol, CFG['tf_trend_slow'], 300)

        # Add indicators
        d_entry = add_all_indicators(df_entry.copy())
        d_fast = add_all_indicators(df_htf_fast.copy())
        d_slow = add_all_indicators(df_htf_slow.copy())

        # Use second-to-last candle
        i = len(d_entry) - 2
        row = d_entry.iloc[i]
        prev = d_entry.iloc[i - 1]
        timestamp_ms = int(row['timestamp'])

        print(f"✅ Data fetched successfully")
        print(f"   Current price: {row['close']:.2f}")

        # ========================================
        # LAYER 5: CONTEXTUAL FILTERS
        # ========================================
        print(f"\n{'─'*80}")
        print(f"LAYER 5: CONTEXTUAL FILTERS")
        print(f"{'─'*80}")

        # Session
        session_check = check_session_filter(timestamp_ms, symbol)
        status = "✅ PASS" if session_check['allow_trade'] else "❌ BLOCKED"
        print(f"{status} Session Filter")
        print(f"   Current: {session_check['current_session']}")
        print(f"   Optimal: {session_check['optimal_sessions']}")
        if not session_check['allow_trade']:
            print(f"   ⚠️  Trading outside optimal sessions!")
            return

        # Spread
        spread_pct = estimate_spread_from_ohlc(d_entry.iloc[:i+1], lookback=20)
        spread_check = check_spread_filter(symbol, spread_pct, asset_config['max_spread_multiplier'])
        status = "✅ PASS" if spread_check['spread_ok'] else "❌ BLOCKED"
        print(f"\n{status} Spread Filter")
        print(f"   Current spread: {spread_pct:.4f}%")
        print(f"   Max allowed: {spread_check['max_allowed_pct']:.4f}%")
        if not spread_check['spread_ok']:
            print(f"   ⚠️  Spread too high!")
            return

        # Liquidity
        liquidity_check = check_liquidity_conditions(d_entry.iloc[:i+1], min_volume_ratio=0.5)
        status = "✅ PASS" if liquidity_check['liquidity_ok'] else "❌ BLOCKED"
        print(f"\n{status} Liquidity Filter")
        print(f"   Volume ratio: {liquidity_check['volume_ratio']:.2f}")
        if not liquidity_check['liquidity_ok']:
            print(f"   ⚠️  Insufficient volume!")
            return

        # Volatility range
        volatility_ok = check_volatility_conditions(d_entry.iloc[:i+1],
                                                    asset_config['min_atr_percent'],
                                                    asset_config['max_atr_percent'])
        status = "✅ PASS" if volatility_ok else "❌ BLOCKED"
        print(f"\n{status} Volatility Range")
        print(f"   ATR %: {row['atr_percent']:.4f}%")
        print(f"   Min required: {asset_config['min_atr_percent']}%")
        print(f"   Max allowed: {asset_config['max_atr_percent']}%")
        if not volatility_ok:
            print(f"   ⚠️  Volatility outside acceptable range!")
            return

        # ========================================
        # LAYER 1: MARKET STRUCTURE
        # ========================================
        print(f"\n{'─'*80}")
        print(f"LAYER 1: MARKET STRUCTURE")
        print(f"{'─'*80}")

        ms_fast = detect_market_structure(d_fast, lookback=5)
        ms_slow = detect_market_structure(d_slow, lookback=5)

        print(f"HTF Fast ({CFG['tf_trend_fast']}): {ms_fast['structure']}")
        print(f"HTF Slow ({CFG['tf_trend_slow']}): {ms_slow['structure']}")

        if ms_fast['structure'] == 'neutral' or ms_slow['structure'] == 'neutral':
            print(f"❌ BLOCKED: One or both HTF are neutral")
            return

        if ms_fast['structure'] != ms_slow['structure']:
            print(f"❌ BLOCKED: HTF divergence (fast={ms_fast['structure']}, slow={ms_slow['structure']})")
            return

        direction = ms_fast['structure']
        trade_direction = 'long' if direction == 'bullish' else 'short'
        print(f"✅ HTF Aligned: {direction.upper()} → Trade: {trade_direction.upper()}")

        # Check BOS on entry timeframe
        bos = is_break_of_structure(d_entry.iloc[:i+1], trade_direction, lookback=5)
        status = "✅ PASS" if bos else "❌ BLOCKED"
        print(f"{status} Break of Structure on entry TF")
        if not bos:
            print(f"   ⚠️  No BOS detected!")
            return

        # ========================================
        # LAYER 2: SMART MONEY CONCEPTS
        # ========================================
        print(f"\n{'─'*80}")
        print(f"LAYER 2: SMART MONEY CONCEPTS")
        print(f"{'─'*80}")

        nearest_ob = get_nearest_order_block(d_entry.iloc[:i+1], trade_direction, float(row['close']))
        ob_near = False
        if nearest_ob:
            ob_distance = abs(row['close'] - nearest_ob['high'] if trade_direction == 'long' else row['close'] - nearest_ob['low'])
            ob_distance_pct = (ob_distance / row['close']) * 100
            ob_near = ob_distance_pct < 0.5
            print(f"Order Block: {'✅ NEAR' if ob_near else '⚠️  FAR'} (distance: {ob_distance_pct:.2f}%)")
        else:
            print(f"Order Block: ❌ NONE")

        fvg_present = (trade_direction == 'long' and row['bullish_fvg']) or (trade_direction == 'short' and row['bearish_fvg'])
        print(f"Fair Value Gap: {'✅ YES' if fvg_present else '❌ NO'}")

        liquidity_sweep = (trade_direction == 'long' and row['bullish_sweep']) or (trade_direction == 'short' and row['bearish_sweep'])
        print(f"Liquidity Sweep: {'✅ YES' if liquidity_sweep else '❌ NO'}")

        smc_score = sum([ob_near, fvg_present, liquidity_sweep])
        print(f"\nSmart Money Score: {smc_score}/3")

        if smc_score < 1:
            print(f"❌ BLOCKED: Need at least 1 SMC confirmation (got {smc_score})")
            return

        print(f"✅ PASS: SMC score sufficient")

        # ========================================
        # LAYER 3: MOMENTUM
        # ========================================
        print(f"\n{'─'*80}")
        print(f"LAYER 3: MOMENTUM CONFIRMATION")
        print(f"{'─'*80}")

        momentum_check = check_momentum_confirmation(row, trade_direction)
        print(f"Momentum Score: {momentum_check['score']}/4")
        print(f"   RSI: {momentum_check['details']['rsi']:.1f} {'✅' if momentum_check['details']['rsi_ok'] else '❌'}")
        print(f"   MACD: {momentum_check['details']['macd_histogram']:.4f} {'✅' if momentum_check['details']['macd_ok'] else '❌'}")
        print(f"   Stochastic: {momentum_check['details']['stoch_k']:.1f} {'✅' if momentum_check['details']['stoch_ok'] else '❌'}")
        print(f"   ADX: {momentum_check['details']['adx']:.1f} {'✅' if momentum_check['details']['adx_ok'] else '❌'} (min: {asset_config['adx_min']})")

        if momentum_check['score'] < 3:
            print(f"❌ BLOCKED: Need momentum score >= 3 (got {momentum_check['score']})")
            return

        print(f"✅ PASS: Momentum sufficient")

        # ========================================
        # LAYER 4: VOLATILITY
        # ========================================
        print(f"\n{'─'*80}")
        print(f"LAYER 4: VOLATILITY CONFIRMATION")
        print(f"{'─'*80}")

        supertrend_ok = (trade_direction == 'long' and row['supertrend_direction'] == 1) or \
                       (trade_direction == 'short' and row['supertrend_direction'] == -1)
        print(f"Supertrend: {'✅ ALIGNED' if supertrend_ok else '❌ NOT ALIGNED'} (direction: {row['supertrend_direction']})")

        if not supertrend_ok:
            print(f"❌ BLOCKED: Supertrend not aligned")
            return

        bb_ok = False
        if trade_direction == 'long':
            bb_ok = row['bb_percent_b'] < 0.6
            print(f"Bollinger %B: {row['bb_percent_b']:.2f} {'✅' if bb_ok else '⚠️'} (want < 0.6 for longs)")
        else:
            bb_ok = row['bb_percent_b'] > 0.4
            print(f"Bollinger %B: {row['bb_percent_b']:.2f} {'✅' if bb_ok else '⚠️'} (want > 0.4 for shorts)")

        # ========================================
        # LAYER 6: ENTRY TRIGGER
        # ========================================
        print(f"\n{'─'*80}")
        print(f"LAYER 6: ENTRY TRIGGER")
        print(f"{'─'*80}")

        entry_trigger = False
        if trade_direction == 'long':
            entry_trigger = row['close'] > prev['high']
            print(f"Long Trigger: Current close ({row['close']:.2f}) > Prev high ({prev['high']:.2f})")
        else:
            entry_trigger = row['close'] < prev['low']
            print(f"Short Trigger: Current close ({row['close']:.2f}) < Prev low ({prev['low']:.2f})")

        if not entry_trigger:
            print(f"❌ BLOCKED: Entry trigger not activated")
            return

        print(f"✅ PASS: Entry trigger activated!")

        # ========================================
        # CONFIDENCE SCORE
        # ========================================
        print(f"\n{'─'*80}")
        print(f"CONFIDENCE SCORE CALCULATION")
        print(f"{'─'*80}")

        confidence_score = 0

        # Market Structure (2 points)
        if ms_fast['bos_bullish' if trade_direction == 'long' else 'bos_bearish']:
            confidence_score += 1
        if ms_slow['bos_bullish' if trade_direction == 'long' else 'bos_bearish']:
            confidence_score += 1

        # Smart Money (3 points)
        confidence_score += smc_score

        # Momentum (4 points)
        confidence_score += momentum_check['score']

        # Volatility (1 point)
        if bb_ok:
            confidence_score += 1

        print(f"Total Score: {confidence_score}/10")
        print(f"Min Required: {asset_config['min_confidence_score']}/10")

        if confidence_score < asset_config['min_confidence_score']:
            print(f"❌ BLOCKED: Confidence too low")
            return

        print(f"\n{'='*80}")
        print(f"🎉 SIGNAL WOULD BE GENERATED!")
        print(f"{'='*80}")

    except Exception as e:
        print(f"\n❌ ERROR: {e}")
        import traceback
        traceback.print_exc()


def main():
    """Run diagnostics on all configured symbols."""
    print("\n" + "="*80)
    print("SIGNAL GENERATION DIAGNOSTIC")
    print("="*80)
    print(f"\nConfigured symbols: {', '.join(CFG['pairs'])}")
    print(f"Timeframes: Entry={CFG['tf_entry']}, Fast={CFG['tf_trend_fast']}, Slow={CFG['tf_trend_slow']}")

    for symbol in CFG['pairs']:
        diagnose_symbol(symbol)
        time.sleep(1)  # Rate limiting

    print("\n" + "="*80)
    print("DIAGNOSTIC COMPLETE")
    print("="*80)


if __name__ == "__main__":
    main()
