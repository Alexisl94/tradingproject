"""Configuration management module."""
import os
from dotenv import load_dotenv

load_dotenv()


def get_list(name, default=""):
    """Parse comma-separated environment variable into list."""
    raw = os.getenv(name, default)
    return [x.strip() for x in raw.split(",") if x.strip()]


CFG = {
    "pairs": get_list("PAIRS", "BTC/USDT,ETH/USDT,BNB/USDT"),
    "tf_entry": os.getenv("TF_ENTRY", "5m"),
    "tf_trend_fast": os.getenv("TF_TREND_FAST", "15m"),
    "tf_trend_slow": os.getenv("TF_TREND_SLOW", "1h"),
    "ema_fast": int(os.getenv("EMA_FAST", "20")),
    "ema_slow": int(os.getenv("EMA_SLOW", "50")),
    "vwap_mode": os.getenv("VWAP_MODE", "daily"),
    "pullback_min_pct": float(os.getenv("PULLBACK_MIN_PCT", "0.15")),
    "pullback_max_pct": float(os.getenv("PULLBACK_MAX_PCT", "0.80")),
    "confirm_break_hl": os.getenv("CONFIRM_BREAK_HIGHLOW", "true").lower() == "true",
    "volume_window": int(os.getenv("VOLUME_WINDOW", "50")),
    "volume_percentile": int(os.getenv("VOLUME_PERCENTILE", "70")),
    "cooldown_bars": int(os.getenv("COOLDOWN_BARS", "3")),
    "use_atr_for_sl_tp": os.getenv("USE_ATR_FOR_SL_TP", "true").lower() == "true",
    "atr_period": int(os.getenv("ATR_PERIOD", "14")),
    "sl_atr_multiplier": float(os.getenv("SL_ATR_MULTIPLIER", "1.5")),
    "tp_atr_multiplier": float(os.getenv("TP_ATR_MULTIPLIER", "3.0")),
    "sl_percentage": float(os.getenv("SL_PERCENTAGE", "1.0")),
    "tp_percentage": float(os.getenv("TP_PERCENTAGE", "2.0")),
    "bot_token": os.getenv("ALERT_TELEGRAM_BOT_TOKEN", ""),
    "chat_id": os.getenv("ALERT_TELEGRAM_CHAT_ID", ""),
    "log_level": os.getenv("LOG_LEVEL", "INFO"),
}
