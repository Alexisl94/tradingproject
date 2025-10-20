#!/bin/bash

# Script de déploiement automatique pour bot-5m
# Usage: ./deploy.sh

set -e

echo "======================================"
echo "🚀 Déploiement du Bot Trading 5m"
echo "======================================"
echo ""

# Couleurs pour les messages
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Fonction pour afficher les messages
info() {
    echo -e "${GREEN}[INFO]${NC} $1"
}

warn() {
    echo -e "${YELLOW}[WARN]${NC} $1"
}

error() {
    echo -e "${RED}[ERROR]${NC} $1"
    exit 1
}

# Vérifier si on est root
if [ "$EUID" -eq 0 ]; then
    warn "Ne lancez pas ce script en tant que root. Utilisez un utilisateur normal."
    exit 1
fi

# 1. Vérifier les dépendances
info "Vérification des dépendances..."

if ! command -v python3 &> /dev/null; then
    error "Python3 n'est pas installé. Installez-le avec: sudo apt install python3 python3-pip"
fi

if ! command -v git &> /dev/null; then
    error "Git n'est pas installé. Installez-le avec: sudo apt install git"
fi

info "✓ Python3 et Git sont installés"

# 2. Installer les dépendances Python
info "Installation des dépendances Python..."
pip3 install -r requirements.txt --user || error "Erreur lors de l'installation des dépendances"
info "✓ Dépendances Python installées"

# 3. Vérifier le fichier .env
if [ ! -f .env ]; then
    warn "Fichier .env non trouvé. Création depuis .env.example..."
    cp .env.example .env
    warn "⚠️  IMPORTANT: Éditez le fichier .env avec vos tokens Telegram!"
    warn "   Commande: nano .env"
    warn "   Ajoutez ALERT_TELEGRAM_BOT_TOKEN et ALERT_TELEGRAM_CHAT_ID"
    echo ""
    read -p "Appuyez sur Entrée une fois que vous avez configuré .env..."
fi

# Vérifier que les tokens sont configurés
if grep -q "ALERT_TELEGRAM_BOT_TOKEN=$" .env || grep -q "ALERT_TELEGRAM_CHAT_ID=$" .env; then
    error "Les tokens Telegram ne sont pas configurés dans .env. Éditez le fichier et relancez."
fi

info "✓ Fichier .env configuré"

# 4. Tester le bot
info "Test de la configuration..."
python3 test_bot.py || {
    error "Le test a échoué. Vérifiez votre configuration et relancez."
}
info "✓ Test réussi"

# 5. Configurer le service systemd
echo ""
info "Configuration du service systemd..."

# Remplacer YOUR_USERNAME par l'utilisateur actuel dans bot-5m.service
CURRENT_USER=$(whoami)
CURRENT_DIR=$(pwd)

# Créer un fichier service temporaire avec les bons chemins
sed -e "s|YOUR_USERNAME|$CURRENT_USER|g" \
    -e "s|/home/YOUR_USERNAME/bots/tradingproject/bot-5m|$CURRENT_DIR|g" \
    bot-5m.service > /tmp/bot-5m.service

# Copier vers systemd
sudo cp /tmp/bot-5m.service /etc/systemd/system/bot-5m.service
sudo systemctl daemon-reload

info "✓ Service systemd configuré"

# 6. Activer et démarrer le service
info "Activation du service..."
sudo systemctl enable bot-5m
sudo systemctl start bot-5m

sleep 2

# Vérifier le statut
if sudo systemctl is-active --quiet bot-5m; then
    info "✓ Bot démarré avec succès!"
else
    error "Le bot n'a pas pu démarrer. Vérifiez les logs avec: sudo journalctl -u bot-5m -n 50"
fi

# 7. Afficher le statut
echo ""
echo "======================================"
echo "✅ Déploiement terminé avec succès!"
echo "======================================"
echo ""
echo "Commandes utiles:"
echo "  • Voir les logs:      sudo journalctl -u bot-5m -f"
echo "  • Arrêter le bot:     sudo systemctl stop bot-5m"
echo "  • Redémarrer le bot:  sudo systemctl restart bot-5m"
echo "  • Statut du bot:      sudo systemctl status bot-5m"
echo ""
echo "Le bot tourne maintenant 24/7 et redémarrera automatiquement en cas de crash!"
echo ""
