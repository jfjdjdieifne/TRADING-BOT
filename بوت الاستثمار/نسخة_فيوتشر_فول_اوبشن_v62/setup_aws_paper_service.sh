#!/usr/bin/env bash
# setup_aws_paper_service.sh -- one-shot AWS EC2 (Ubuntu 22.04/24.04,
# eu-central-1 Frankfurt recommended) installer for the v70 Paper
# Trading daemon (systemd, 24/7, auto-restart). PAPER ONLY by default.
# Usage:
#   export TELEGRAM_BOT_TOKEN='...' TELEGRAM_CHAT_ID='...'
#   bash setup_aws_paper_service.sh
set -euo pipefail

APP_DIR="${APP_DIR:-$HOME/TRADING-BOT/بوت الاستثمار}"
SERVICE="trading-paper-v70"
PY="${PYTHON:-python3}"

echo "== [1/5] system packages =="
sudo apt-get update -y
sudo apt-get install -y git python3 python3-venv python3-pip

echo "== [2/5] python venv =="
cd "$HOME/TRADING-BOT"
[ -x .venv/bin/python ] || "$PY" -m venv .venv
.venv/bin/pip install -q --upgrade pip
.venv/bin/pip install -q "pandas==2.2.3" "numpy==1.26.4" requests

echo "== [3/5] telegram secrets file (chmod 600, never committed) =="
mkdir -p "$HOME/.config/trading-bot"
cat > "$HOME/.config/trading-bot/telegram.env" <<EOF
TELEGRAM_BOT_TOKEN=${TELEGRAM_BOT_TOKEN:-}
TELEGRAM_CHAT_ID=${TELEGRAM_CHAT_ID:-}
EOF
chmod 600 "$HOME/.config/trading-bot/telegram.env"
if [ -z "${TELEGRAM_BOT_TOKEN:-}" ]; then
  echo "⚠️ TELEGRAM_BOT_TOKEN empty: bot will run console-only until you fill telegram.env"
fi

echo "== [4/5] systemd unit =="
sudo tee "/etc/systemd/system/${SERVICE}.service" > /dev/null <<EOF
[Unit]
Description=Trading Bot v70 Paper Trading (Omega Sniper v70 + Weekly Vault)
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=$USER
WorkingDirectory=$APP_DIR
EnvironmentFile=$HOME/.config/trading-bot/telegram.env
ExecStart=$HOME/TRADING-BOT/.venv/bin/python live_paper_runner_v70.py --feed binance_live --brain v70_trap_skipper_shielded --capital 100
Restart=always
RestartSec=30
StandardOutput=append:$APP_DIR/results/paper_v70_service.log
StandardError=append:$APP_DIR/results/paper_v70_service.log

[Install]
WantedBy=multi-user.target
EOF

echo "== [5/5] enable + start =="
sudo systemctl daemon-reload
sudo systemctl enable --now "$SERVICE"
sleep 3
systemctl --no-pager status "$SERVICE" | head -12 || true
echo
echo "✅ جاهز. المتابعة:  journalctl -u $SERVICE -f   |   tail -f \"$APP_DIR/results/paper_v70_service.log\""
echo "إيقاف: sudo systemctl stop $SERVICE | إعادة تشغيل: sudo systemctl restart $SERVICE"
echo "تذكير: هذا وضع PAPER فقط. لا تضع مفاتيح Binance حقيقية قبل أسابيع من المراقبة."
