"""Test Telegram notification with sample signal."""
from notify.telegram import send as notify

# Sample signal data - WITH INDICATORS
signal_example = """🟢 ACHAT BTC/USDT
──────────────────────────────

💰 PRIX D'ENTRÉE
   → 67850.00

🎯 OBJECTIFS DE PROFIT
   ✅ TP1: 68100.00 (+0.37%)
   ✅ TP2: 68450.00 (+0.88%)

🛑 STOP LOSS (Protection)
   ❌ 67650.00 (-0.29%)

📊 QUALITÉ DU SIGNAL
   ⭐⭐⭐⭐ TRÈS BON (70%)
   Risque/Gain: 1:2.35

📈 INDICATEURS DÉTECTÉS
   Tendance: BULLISH
   RSI: 56.3
   ADX: 28.5 (Force tendance)
   Stochastic: 62.1
   Smart Money:
   Order Block ✓
   Liquidity Sweep ✓

⏰ TIMING
   Session: 🟢 OPTIMAL

⚠️ TEST - Pas un vrai signal!
"""

if __name__ == "__main__":
    print("Envoi de l'alerte AVEC INDICATEURS sur Telegram...")
    notify(signal_example)
    print("✅ Alerte envoyée! Vérifiez votre Telegram.")
