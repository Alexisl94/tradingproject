"""Alert cooldown management to prevent spam."""
from collections import defaultdict
from utils.config import CFG


class Cooldown:
    """
    Manages cooldown periods between alerts for each symbol/direction pair.

    Prevents alert spam by enforcing minimum number of bars between signals.
    """

    def __init__(self, bars=None):
        """
        Initialize cooldown manager.

        Args:
            bars: Minimum number of bars between alerts (uses CFG if None)
        """
        self.bars = bars or CFG["cooldown_bars"]
        self.state = defaultdict(lambda: {"last_ts": None, "last_index": None})

    def allow(self, key: str, candle_index: int, candle_ts: int) -> bool:
        """
        Check if alert is allowed based on cooldown period.

        Args:
            key: Unique identifier (e.g., "BTC/USDT_long")
            candle_index: Current candle index
            candle_ts: Current candle timestamp

        Returns:
            True if alert is allowed, False if still in cooldown
        """
        s = self.state[key]

        # First alert always allowed
        if s["last_index"] is None:
            self.state[key] = {"last_ts": candle_ts, "last_index": candle_index}
            return True

        # Check if enough bars have passed
        if candle_index - s["last_index"] >= self.bars:
            self.state[key] = {"last_ts": candle_ts, "last_index": candle_index}
            return True

        return False
