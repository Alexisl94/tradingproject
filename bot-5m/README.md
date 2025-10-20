# Professional Trading Bot - Multi-Layer Confirmation System 🚀

Bot de trading professionnel utilisant un système de confirmation en 5 couches pour maximiser le taux de réussite sur timeframe 5 minutes.

## 🎯 Caractéristiques

### Système de Confirmation Multi-Couches

1. **Market Structure** (HH/HL, BOS, CHoCH)
2. **Smart Money Concepts** (Order Blocks, FVG, Liquidity Sweeps)
3. **Momentum** (RSI, MACD, Stochastic, ADX)
4. **Volatility** (Supertrend, Bollinger Bands, ATR)
5. **Context** (Sessions, Spread, Liquidité)

### Assets Supportés

- **Forex**: EUR/USD, GBP/USD, majors et minors
- **Indices**: DAX, S&P 500, Nasdaq, FTSE, CAC
- **Commodities**: Gold (XAUUSD), Silver, Oil
- **Crypto**: BTC/USDT, ETH/USDT, tous USDT pairs

### SL/TP Multi-Target

- **TP1 (50%)**: 2x ATR - Conservative
- **TP2 (30%)**: 3.5x ATR - Intermédiaire
- **TP3 (20%)**: Trail avec Supertrend - Laisser courir

## 🚀 Installation Rapide

```bash
# 1. Configurer l'environnement
cp .env.example .env
nano .env

# 2. Éditer vos actifs et clés Telegram
PAIRS=BTC/USDT,ETH/USDT,EUR/USD,XAUUSD
ALERT_TELEGRAM_BOT_TOKEN=your_token
ALERT_TELEGRAM_CHAT_ID=your_chat_id

# 3. Lancer le bot
python3 main.py
```

## 📊 Configuration

### Symboles selon Broker

**Binance (Crypto)**
```
PAIRS=BTC/USDT,ETH/USDT,BNB/USDT
```

**Broker traditionnel (Forex/Indices)**
```
PAIRS=EUR/USD,GBP/USD,DAX,SPX,NDX,XAUUSD
```

### Paramètres de Trading

```bash
# Risk Management
RISK_PERCENT=1.0          # 1% risk per trade
COOLDOWN_BARS=3           # Bars between signals

# Timeframes
TF_ENTRY=5m              # Entry timeframe
TF_TREND_FAST=15m        # Fast trend
TF_TREND_SLOW=1h         # Slow trend
```

## 💡 Fonctionnement

Le bot scanne les marchés toutes les 15 secondes et génère un signal **uniquement** si:

✅ Market Structure bullish/bearish sur 2 timeframes
✅ Break of Structure confirmé
✅ Au moins 1 élément Smart Money (OB/FVG/Liquidity)
✅ Score momentum ≥ 3/4 (RSI + MACD + Stoch + ADX)
✅ Supertrend aligné
✅ Session optimale pour l'actif
✅ Spread acceptable
✅ Liquidité suffisante
✅ Break du high/low précédent

**Résultat** : Seulement des signaux de haute qualité (score 3-10/10)

## 📱 Format des Alertes Telegram

```
🟢 SIGNAL LONG - BTC/USDT
========================================
💰 Entry: 67850.00
⭐ Confidence: 7/10 (70%)

📊 RISK MANAGEMENT
========================================
🛑 SL: 67650.00 (-0.29%)
🎯 TP1 (50%): 68100.00 (+0.37%)
🎯 TP2 (30%): 68450.00 (+0.88%)
🎯 TP3 (20%): Trail w/ Supertrend
📈 R:R = 1:2.35

✅ CONFIRMATIONS
========================================
📊 Market Structure: BULLISH (BOS ✓)
🎯 Smart Money Score: 2/3
   • Order Block: YES
   • Fair Value Gap: NO
   • Liquidity Sweep: YES

📈 Momentum Score: 4/4
   • RSI: 56.3
   • MACD: 0.0012
   • ADX: 28.5
   • Stoch: 62.1

📊 Volatility:
   • ATR: 125.50 (0.18%)
   • BB %B: 0.45

🌍 Context:
   • Session: OVERLAP (best liquidity)
   • Spread: 0.008%
   • Volume: 1.35x avg
```

## 🔧 Commandes

```bash
# Lancer le bot
python3 main.py

# En background (daemon)
nohup python3 main.py > bot.log 2>&1 &

# Vérifier les logs
tail -f bot.log

# Arrêter le bot
pkill -f main.py
```

## 📈 Trading Sessions

Le bot trade automatiquement pendant les heures optimales:

- **Forex**: London (8-16h) + NY (13-22h)
- **EUR/USD/GBP/USD**: Overlap (12-16h) = BEST
- **Indices US**: NY session (13-22h)
- **DAX**: London session (8-16h)
- **Gold**: All major sessions
- **Crypto**: 24/7 (préfère EU/US hours)

## ⚠️ Important

- **Testez d'abord en paper trading** pendant 1-2 semaines
- **Vérifiez les symboles** selon votre broker (BTC/USDT vs BTCUSDT)
- **Commencez avec peu d'actifs** (2-3 max)
- **Risk 0.5-1% par trade** max
- Les performances passées ne garantissent pas les résultats futurs

## 🏆 Avantages

✅ **Filtrage strict** = haute qualité des signaux
✅ **Smart Money** = trade avec les institutions
✅ **Multi-timeframe** = confirmation robuste
✅ **Asset-specific config** = optimisé par marché
✅ **Multi-target exits** = maximise les profits
✅ **Session filtering** = trade haute liquidité uniquement

## 📚 Documentation

- Tous les indicateurs sont dans `/indicators`
- Tous les filtres sont dans `/filters`
- Configuration par asset dans `/utils/asset_config.py`
- Logique d'entrée dans `/strategy/entry_rules.py`

## 🆘 Support

Questions? Vérifiez:
1. Les logs: `tail -f bot.log`
2. Le mode debug: `LOG_LEVEL=DEBUG` dans .env
3. Que les symboles correspondent à votre broker

## 📝 License

Usage personnel uniquement.
