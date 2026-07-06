# finance-tracker

個人淨值追蹤服務：存款/貸款/信用卡/現金等帳戶餘額，加上證券持股（台股/美股即時股價換算現值），加總算出總淨值。單人使用，資料庫是本機 SQLite，選配 Notion 唯讀同步。

## 快速開始

需求：Python 3.12+ 與 Docker（建議用 Docker 跑，不用另外裝 Python 套件）。

```bash
cp .env.example .env   # 依需求填入設定（見下方「設定項目」）
docker compose up -d --build
```

啟動後：
- 網頁 UI：`http://127.0.0.1:3004/net_worth`（唯讀總覽）、`http://127.0.0.1:3004/net_worth_settings`（新增/修改/刪除帳戶與持股）
- API 文件：`http://127.0.0.1:3004/docs`（FastAPI 自動產生的 OpenAPI，所有端點的即時互動文件）
- 健康檢查：`GET /health`

## 設定項目（`.env`）

| 變數 | 必填 | 說明 |
|---|---|---|
| `NOTION_API_KEY` | 否 | 只有要同步到 Notion 才需要，留空則跳過同步（不影響核心功能） |
| `NOTION_ACCOUNTS_DB_ID` / `NOTION_HOLDINGS_DB_ID` | 否 | 對應的 Notion database ID，需要自己在 Notion 建立資料庫並取得 ID |
| `FINANCE_TRACKER_DB_PATH` | 否 | 覆寫 SQLite 檔案位置，預設 `app/` 旁的 `finance.db` |

沒有 Notion 帳號或不需要同步，`.env` 可以留空，服務照樣能跑，只是不會有 Notion 那份唯讀儀表板。

## API 端點

- `GET /health`
- `GET/POST /v1/accounts`、`PATCH/DELETE /v1/accounts/{id}`
- `GET/POST /v1/holdings`、`PATCH/DELETE /v1/holdings/{id}`
- `GET /v1/networth`：依幣別分組的總淨值（帳戶餘額 + 持股即時市值）

版本前綴 `/v1/` 之後不會回頭改既有欄位，有 breaking change 只會新增 `/v2/`（見 `CLAUDE.md` 的「API 合約保證」）。

## 開發

```bash
pip install -r requirements.txt
pytest                          # 單元測試，隔離的 in-memory DB，不打真實外部 API
python scripts/verify_prices.py # 手動驗證腳本，真的打 TWSE OpenAPI / Yahoo Finance
```

技術細節、資料模型、歷史決策紀錄見 [`CLAUDE.md`](CLAUDE.md)。

## 授權

尚未決定授權條款，這部分待補（目前不代表可以自由重製散布，僅供參考閱讀）。
