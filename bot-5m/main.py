"""Main bot execution loop - V2 with Advanced Multi-Layer Strategy."""
import time
from datetime import datetime
from utils.config import CFG
from utils.logger import get_logger
from utils.asset_config import should_trade_asset, get_asset_config
from data_feed.ccxt_feed import make_public_client, fetch_ohlcv_df, fetch_ohlcv_smart, get_exchange_for_symbol
from strategy.entry_rules_simple import detect_signals_simple, format_signal_message_simple
from strategy.cooldown import Cooldown
from notify.telegram import send as notify
from indicators.sl_tp import calculate_sl_tp_v2

log = get_logger()


def run():
    """Main bot loop - Advanced multi-layer confirmation system."""
    # Note: We'll use exchange selection per symbol instead of a single client
    cd = Cooldown(CFG["cooldown_bars"])

    log.info("=" * 80)
    log.info("🚀 PROFESSIONAL TRADING BOT V3 - SIMPLIFIED PRO STRATEGY 🚀")
    log.info("=" * 80)
    log.info(f"📊 Assets monitored: {', '.join(CFG['pairs'])}")
    log.info(f"⏰ Timeframes: Entry={CFG['tf_entry']}, HTF={CFG['tf_trend_fast']}+{CFG['tf_trend_slow']}")
    log.info(f"🔄 Cooldown: {CFG['cooldown_bars']} bars")
    log.info("")
    log.info("✅ CORE STRATEGY (3 Pillars):")
    log.info("   1. TREND: Market Structure HTF (1h or 15m)")
    log.info("   2. MOMENTUM: RSI + ADX (strength confirmation)")
    log.info("   3. ENTRY: Break of Structure + Supertrend")
    log.info("")
    log.info("🎯 Philosophy: Less is More - Focus on robust indicators")
    log.info("=" * 80)

    last_health_ping = time.time()
    health_ping_interval = 600  # 10 minutes

    scan_count = 0
    signal_count = 0

    while True:
        try:
            # Health ping every 10 minutes
            now = time.time()
            if now - last_health_ping >= health_ping_interval:
                log.info(f"💚 [HEALTH] Bot active - Scans: {scan_count}, Signals: {signal_count} - {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
                last_health_ping = now

            for symbol in CFG["pairs"]:
                try:
                    scan_count += 1

                    # Get current timestamp for filters
                    current_time_ms = int(time.time() * 1000)

                    # Check if asset should be traded at this time
                    trade_check = should_trade_asset(symbol, current_time_ms)

                    if not trade_check['should_trade']:
                        # Skip silently (too verbose otherwise)
                        continue

                    # Get asset configuration
                    asset_config = get_asset_config(symbol)

                    # Fetch multi-timeframe data with automatic exchange selection
                    log.debug(f"📥 Fetching data for {symbol}...")

                    # Get appropriate exchange for this symbol
                    ex = get_exchange_for_symbol(symbol)
                    exchange_name = ex.id if hasattr(ex, 'id') else 'unknown'

                    df_htf_fast = fetch_ohlcv_smart(symbol, CFG["tf_trend_fast"], 300)
                    df_htf_slow = fetch_ohlcv_smart(symbol, CFG["tf_trend_slow"], 300)
                    df_entry = fetch_ohlcv_smart(symbol, CFG["tf_entry"], 400)

                    if len(df_entry) < 100:  # Need enough data for indicators
                        log.warning(f"⚠️ {symbol}: Not enough data (got {len(df_entry)} bars)")
                        continue

                    # Detect signals using simplified pro system
                    signals = detect_signals_simple(df_entry, df_htf_fast, df_htf_slow, symbol)

                    for sig in signals:
                        key = f"{symbol}_{sig['side']}"

                        # Get index and timestamp for cooldown
                        i = len(df_entry) - 2
                        ts = sig['timestamp']

                        # Check cooldown before sending alert
                        if cd.allow(key, i, ts):
                            signal_count += 1

                            # Calculate SL/TP with multi-target system
                            sl_tp = calculate_sl_tp_v2(df_entry, sig['price'], sig['side'], symbol)

                            # Format and send notification
                            msg = format_signal_message_simple(sig, symbol, sl_tp)

                            notify(msg)

                            # Get precision for logging
                            from strategy.entry_rules_simple import get_precision_for_symbol
                            precision = get_precision_for_symbol(symbol, sig['price'])

                            log.info(f"🎯 SIGNAL: {symbol} {sig['side'].upper()} @ {sig['price']:.{precision}f} (Confidence: {sig['confidence_score']}/5 - {sig['confidence_score']/5*100:.0f}%)")
                            log.info(f"   Trend: {sig['trend_direction']} ({sig['htf_source']}) | RSI: {sig['rsi']:.0f} | ADX: {sig['adx']:.0f}")
                            log.info(f"   SL: {sl_tp['stop_loss']:.{precision}f} | TP1: {sl_tp['take_profit_1']:.{precision}f} | TP2: {sl_tp['take_profit_2']:.{precision}f} | R:R: 1:{sl_tp['risk_reward_ratio']:.1f}")

                        else:
                            log.debug(f"⏳ {symbol} {sig['side']}: Signal in cooldown")

                except Exception as e:
                    # Log detailed error but continue with other pairs
                    log.error(f"❌ {symbol} error: {type(e).__name__}: {e}")
                    import traceback
                    log.debug(traceback.format_exc())
                    # Don't crash the entire loop, just skip this pair for this iteration
                    continue

            # Sleep between scans (15s for 5m timeframe)
            time.sleep(15)

        except KeyboardInterrupt:
            log.info("🛑 Bot stopped by user")
            log.info(f"📊 Final stats - Total scans: {scan_count}, Total signals: {signal_count}")
            break

        except Exception as e:
            log.error(f"❌ Loop error: {type(e).__name__}: {e}")
            import traceback
            log.error(traceback.format_exc())
            time.sleep(5)


if __name__ == "__main__":
    run()
