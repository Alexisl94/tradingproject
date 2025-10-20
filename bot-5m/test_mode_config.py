"""
Temporary relaxed configuration for testing signal generation.
This will help verify the bot is scanning correctly.

⚠️  WARNING: This is for TESTING ONLY. Do NOT use for real trading!
"""

# Temporarily relax filters to test signal generation
TEST_MODE_RELAXED = {
    # Reduce minimum volume requirement (currently blocking most symbols)
    'min_volume_ratio': 0.1,  # Was 0.5 (50%), now 10%

    # Allow trading during all sessions (currently blocking XAU/USD)
    'allow_all_sessions': True,

    # Reduce minimum confidence score
    'min_confidence_score': 2,  # Was 3-4, now 2

    # Relax ADX requirement (trend strength)
    'adx_min': 15,  # Was 20-30, now 15

    # Allow neutral market structure temporarily
    'allow_neutral_structure': True,

    # Reduce SMC requirement
    'min_smc_score': 0,  # Was 1, now 0 (any SMC signal or none)

    # Reduce momentum requirement
    'min_momentum_score': 2,  # Was 3, now 2

    # Relax spread filter
    'max_spread_multiplier': 5.0,  # Was 2.5, now 5.0
}

print("""
╔══════════════════════════════════════════════════════════════════════════════╗
║                           ⚠️  TEST MODE ACTIVATED ⚠️                          ║
╚══════════════════════════════════════════════════════════════════════════════╝

This configuration uses RELAXED FILTERS for testing purposes only.

Relaxations applied:
  - Volume requirement: 10% (was 50%)
  - All trading sessions allowed
  - Min confidence: 2/10 (was 3-4/10)
  - ADX minimum: 15 (was 20-30)
  - Neutral market structure allowed
  - SMC requirement: 0 (was 1)
  - Momentum requirement: 2/4 (was 3/4)
  - Spread multiplier: 5x (was 2.5x)

⚠️  DO NOT USE FOR REAL TRADING - TESTING ONLY ⚠️
""")
