"""Diagnose simplified strategy - see where signals are blocked."""
from utils.config import CFG
from utils.logger import get_logger
from utils.asset_config import get_asset_config
from data_feed.ccxt_feed import fetch_ohlcv_smart
from strategy.entry_rules_simple import add_essential_indicators
from indicators.market_structure import detect_market_structure, is_break_of_structure
from filters.session import check_session_filter
from filters.spread import check_spread_filter, estimate_spread_from_ohlc, check_liquidity_conditions

log = get_logger()


def diagnose_simple(symbol: str):
    """Diagnose simplified strategy for a symbol."""
    print(f"\n{'='*80}")
    print(f"DIAGNOSTIC: {symbol}")
    print(f"{'='*80}")

    try:
        asset_config = get_asset_config(symbol)
        asset_type = asset_config['asset_type']

        print(f"Asset Type: {asset_type}")

        # Fetch data
        df_entry = fetch_ohlcv_smart(symbol, CFG['tf_entry'], 400)
        df_htf_fast = fetch_ohlcv_smart(symbol, CFG['tf_trend_fast'], 300)
        df_htf_slow = fetch_ohlcv_smart(symbol, CFG['tf_trend_slow'], 300)

        d_entry = add_essential_indicators(df_entry.copy())
        d_fast = add_essential_indicators(df_htf_fast.copy())
        d_slow = add_essential_indicators(df_htf_slow.copy())

        i = len(d_entry) - 2
        row = d_entry.iloc[i]
        prev = d_entry.iloc[i - 1]
        timestamp_ms = int(row['timestamp'])

        print(f"Current Price: {row['close']:.2f}")

        # FILTERS
        print(f"\n{'─'*40}")
        print("FILTERS")
        print(f"{'─'*40}")

        # Session
        session_check = check_session_filter(timestamp_ms, symbol)
        status = "✅" if session_check['allow_trade'] else "❌"
        print(f"{status} Session: {session_check['current_session']}")
        if not session_check['allow_trade']:
            return

        # Spread (relaxed to 3.5x)
        spread_pct = estimate_spread_from_ohlc(d_entry.iloc[:i+1], lookback=20)
        spread_check = check_spread_filter(symbol, spread_pct, max_spread_multiplier=3.5)
        status = "✅" if spread_check['spread_ok'] else "❌"
        print(f"{status} Spread: {spread_pct:.4f}% (max: {spread_check['max_allowed_pct']:.4f}%)")
        if not spread_check['spread_ok']:
            return

        # Volume (relaxed to 20%)
        liquidity_check = check_liquidity_conditions(d_entry.iloc[:i+1], min_volume_ratio=0.2)
        status = "✅" if liquidity_check['liquidity_ok'] else "❌"
        print(f"{status} Volume: {liquidity_check['volume_ratio']:.2f}x (min: 0.2x)")
        if not liquidity_check['liquidity_ok']:
            return

        # TREND
        print(f"\n{'─'*40}")
        print("RULE 1: TREND (HTF)")
        print(f"{'─'*40}")

        ms_fast = detect_market_structure(d_fast, lookback=5)
        ms_slow = detect_market_structure(d_slow, lookback=5)

        print(f"15m Structure: {ms_fast['structure']}")
        print(f"1h Structure: {ms_slow['structure']}")

        if ms_slow['structure'] in ['bullish', 'bearish']:
            trend_direction = ms_slow['structure']
            htf_source = '1h'
        elif ms_fast['structure'] in ['bullish', 'bearish']:
            trend_direction = ms_fast['structure']
            htf_source = '15m'
        else:
            print("❌ BLOCKED: Both HTF neutral")
            return

        trade_direction = 'long' if trend_direction == 'bullish' else 'short'
        print(f"✅ Trend: {trend_direction.upper()} (from {htf_source})")
        print(f"   → Trade Direction: {trade_direction.upper()}")

        has_bos = is_break_of_structure(d_entry.iloc[:i+1], trade_direction, lookback=5)
        print(f"   BOS on entry TF: {'✅ Yes' if has_bos else '⚪ No (optional)'}")

        # MOMENTUM
        print(f"\n{'─'*40}")
        print("RULE 2: MOMENTUM (RSI + ADX)")
        print(f"{'─'*40}")

        rsi = float(row['rsi'])
        adx = float(row['adx'])

        adx_threshold = {'crypto': 25, 'forex': 20, 'commodities': 20, 'indices': 20}.get(asset_type, 20)

        print(f"ADX: {adx:.1f} (min: {adx_threshold})")
        if adx < adx_threshold:
            print(f"❌ BLOCKED: ADX too low")
            return
        print(f"✅ ADX sufficient")

        print(f"\nRSI: {rsi:.1f}")

        rsi_ok = False
        if trade_direction == 'long':
            if asset_type == 'crypto':
                rsi_range = "35-70"
                rsi_ok = 35 <= rsi <= 70
            else:
                rsi_range = "40-70"
                rsi_ok = 40 <= rsi <= 70
            print(f"   Required for LONG: {rsi_range}")
        else:
            if asset_type == 'crypto':
                rsi_range = "30-65"
                rsi_ok = 30 <= rsi <= 65
            else:
                rsi_range = "30-60"
                rsi_ok = 30 <= rsi <= 60
            print(f"   Required for SHORT: {rsi_range}")

        if not rsi_ok:
            print(f"❌ BLOCKED: RSI outside optimal zone")
            return
        print(f"✅ RSI in optimal zone")

        # ENTRY TRIGGER
        print(f"\n{'─'*40}")
        print("RULE 3: ENTRY TRIGGER")
        print(f"{'─'*40}")

        # Supertrend
        supertrend_dir = int(row['supertrend_direction'])
        supertrend_aligned = (trade_direction == 'long' and supertrend_dir == 1) or \
                            (trade_direction == 'short' and supertrend_dir == -1)

        status = "✅" if supertrend_aligned else "❌"
        print(f"{status} Supertrend: {supertrend_dir} (need {1 if trade_direction == 'long' else -1})")
        if not supertrend_aligned:
            print(f"❌ BLOCKED: Supertrend not aligned")
            return

        # Break trigger
        if trade_direction == 'long':
            entry_triggered = row['close'] > prev['high']
            print(f"Long Trigger: Close {row['close']:.2f} > Prev High {prev['high']:.2f}")
        else:
            entry_triggered = row['close'] < prev['low']
            print(f"Short Trigger: Close {row['close']:.2f} < Prev Low {prev['low']:.2f}")

        status = "✅" if entry_triggered else "❌"
        print(f"{status} Entry {'triggered' if entry_triggered else 'NOT triggered'}")

        if not entry_triggered:
            print(f"❌ BLOCKED: Waiting for entry trigger")
            return

        print(f"\n{'='*80}")
        print(f"🎉 SIGNAL WOULD BE GENERATED!")
        print(f"{'='*80}")

    except Exception as e:
        print(f"❌ ERROR: {e}")
        import traceback
        traceback.print_exc()


def main():
    """Run diagnostics."""
    print("\n" + "="*80)
    print("SIMPLIFIED STRATEGY DIAGNOSTIC")
    print("="*80)

    for symbol in CFG['pairs']:
        diagnose_simple(symbol)

    print("\n" + "="*80)
    print("DIAGNOSTIC COMPLETE")
    print("="*80)


if __name__ == "__main__":
    main()
