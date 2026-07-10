#!/bin/sh
# 同時起兩個 uvicorn process，同一個 FastAPI app：
# - HTTP（3004，不變）：本機 AXIS 呼叫 + 既有瀏覽器直連
# - HTTPS（預設 3007）：Telegram WebApp 按鈕強制要求 HTTPS，才能給 /net_worth、
#   /net_worth_settings 這兩個 WebApp 頁面用。憑證找不到就跳過 HTTPS、只跑 HTTP，
#   不影響既有功能（比照 tg-bridge 的 fail-open 做法）。
set -e

HTTP_PORT="${FINANCE_TRACKER_HTTP_PORT:-3004}"
HTTPS_PORT="${FINANCE_TRACKER_HTTPS_PORT:-3007}"
# 容器內的憑證目錄固定是 /app/certs（docker-compose.yml 掛載的目的地），
# 不是 TAILSCALE_CERT_DIR——那個變數是「host 上憑證放哪」給 docker-compose 掛載用，
# 跟「容器內部路徑」是兩件事，不要共用同一個變數名稱，不然容器內會找錯路徑
CERT_DIR="/app/certs"
CERT_NAME="${TAILSCALE_CERT_NAME:-yyds.tailbc46d2.ts.net}"
CERT_FILE="${CERT_DIR}/${CERT_NAME}.crt"
KEY_FILE="${CERT_DIR}/${CERT_NAME}.key"

# 用純 POSIX sh（不依賴 bash 才有的 wait -n），HTTP 背景執行、HTTPS（有憑證才起）
# 前景執行——前景 process 是 docker-compose healthcheck 打的 3004 嗎？不是，healthcheck
# 只測 HTTP，所以讓 HTTP 留在背景不影響 healthcheck 判斷，HTTPS 掛在前景，兩者哪個
# 意外結束，容器就跟著結束，交給 restart policy 處理，不留半殘容器。
uvicorn app.main:app --host 0.0.0.0 --port "$HTTP_PORT" &

if [ -f "$CERT_FILE" ] && [ -f "$KEY_FILE" ]; then
    exec uvicorn app.main:app --host 0.0.0.0 --port "$HTTPS_PORT" \
        --ssl-certfile "$CERT_FILE" --ssl-keyfile "$KEY_FILE"
else
    echo "[https] 找不到 Tailscale 憑證（${CERT_FILE}），Telegram WebApp 頁面無法使用，其餘 HTTP 功能不受影響"
    wait
fi
