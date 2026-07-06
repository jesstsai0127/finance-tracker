# finance-tracker

個人理財追蹤服務，獨立專案，之後可能開源，跑在 YYDS 上，之後由 AXIS（`~/projects/telegram-mcp-suite/tg-bridge`）透過 API 接回去使用。這個 repo 刻意獨立於 `~/projects` 之外，避免混進 AXIS 個人資料/機密的歷史紀錄。

## 背景與範圍

使用者要追蹤：存款（永豐/玉山/台新/郵局）、貸款、信用卡（**這階段只記月結總額，不拆逐筆消費，逐筆分類明確延後到之後階段**）、現金、證券持股（台股/美股，使用者手動輸入持有股數，程式需要能算出隨股價每天變動的現值）。

**已經排除的方案**（不要重新評估，這些已經研究過）：
- 銀行 Open Banking API：只開放給已核准的 TSP，個人無法申請
- 麻布記帳等「代理登入」方案：需要存使用者網銀密碼、走金管會沙盒認證，個人專案不該做
- Ghostfolio/Actual Budget：這階段不用，只有 Firefly III 的資料模型（帳戶/負債概念）當參考

## 技術選型（已確認，不要重新討論）

- **語言/框架**：Python + FastAPI（Pydantic 型別驗證、自動產生 OpenAPI `/docs`，方便之後開源跟 AXIS 對接）
- **資料庫**：SQLite（個人資料量小，零設定，別人 fork 下來不用額外裝資料庫服務）
- **部署**：Docker，比照 `~/notification-gateway/` 的模式（`python:3.12-slim` base、docker-compose.yml 綁 `127.0.0.1:3004:3004`、容器內綁 `0.0.0.0`、`GET /health`、docker-compose 原生 healthcheck）。3004 是目前機器上下一個空號 port（3001=tg-bridge、3002=AI Gateway、3003=通知閘道）

## 資料模型（Phase 1）

**accounts**（存款/貸款/信用卡，一張表用 type 區分，比照 Firefly III 的帳戶/負債概念）
- id, name, institution（永豐/玉山/台新/郵局...）, type（deposit/loan/credit_card/cash）, balance, currency, updated_at
- 信用卡只記本月帳單總額進 balance，不拆逐筆

**holdings**（證券持股，只存股數，不記錄逐筆買賣交易）
- id, symbol（例如 2330.TW 或 AAPL）, market（TW/US）, quantity, updated_at

**價格擷取**（算現值用，即時查詢不落地存歷史股價）
- 台股：`openapi.twse.com.tw`（官方免費、不用申請 key）
- 美股：Yahoo Finance 非官方端點

## API 端點（Phase 1）

- `GET /health`
- `GET /accounts`、`POST /accounts`、`PATCH /accounts/{id}`
- `GET /holdings`、`POST /holdings`、`PATCH /holdings/{id}`
- `GET /networth`：彙總 accounts 餘額 + holdings（股數 × 即時股價）算出總淨值，這是 AXIS 之後主要會呼叫的端點

## API 合約保證（避免 AXIS 整合時兩邊修改互相打壞）

**⚠️ 開始寫 API 之前先看這段，這是硬規則不是建議。**

- 所有路徑加版本前綴（`/v1/...`）。之後如果要改欄位或行為，新增 `/v2/...`，**不要原地改掉 `/v1/` 既有欄位**——AXIS 那邊還在呼叫舊版本時不會無聲壞掉
- FastAPI 自動產生的 OpenAPI schema（`/openapi.json`）就是雙方唯一的正式合約，不要另外寫文件說明去對齊
- AXIS 之後接回來的 HTTP client 會是「薄」的，啟動時會打一次 `/health` 或核對 `/openapi.json` 的關鍵欄位；對不上就直接報錯，不會吞掉例外繼續跑——這樣任何一邊改動造成不相容，會在啟動當下就被發現，而不是等使用者實際用到某個功能才炸掉
- 這套保護的前提是這裡確實遵守版本前綴紀律；圖方便直接改掉 `/v1/` 既有欄位，這整套保護就失效

## 驗證方式

- 資料模型欄位轉換寫 pytest 單元測試，價格擷取函式用 mock，不依賴外部 API 穩定性
- 另外寫一支手動驗證腳本，真的打 TWSE OpenAPI / Yahoo Finance 確認格式解析正確（不放進自動化測試套件）
- Docker 化後 `docker compose up`，實際 curl 過一輪 `/accounts`、`/holdings`、`/networth`，確認資料真的寫進 SQLite 且淨值計算正確

## Notion 同步（2026-07-06 補充決策）

- **角色**：唯讀儀表板。本地 SQLite 是 single source of truth，Notion 不接受使用者編輯回寫（單向同步，DB → Notion）
- **時機**：`POST /accounts`、`PATCH /accounts/{id}`、`POST /holdings`、`PATCH /holdings/{id}` 寫入 SQLite 成功後，額外呼叫 Notion API 建立/更新對應頁面
- **失敗處理**：Notion API 呼叫失敗不應該讓本地寫入的 API response 失敗（本地 DB 才是權威來源），記 log 即可，之後可以加補跑機制
- **已建立的 Notion 資源**（2026-07-06，用同一個 NOTION_API_KEY integration，已 retrieve 驗證 schema 生效）：
  - Finance Tracker 頁面（獨立頂層頁面，不掛在 AXIS Assistant 底下）：`[redacted-personal-page-id]`
  - Accounts database：`[redacted-personal-db-id]`（Name/Institution/Type/Balance/Currency/Updated At）
  - Holdings database：`[redacted-personal-db-id]`（Symbol/Market/Quantity/Updated At）
  - 實作 sync service 時，這兩個 ID 走 env var（`NOTION_ACCOUNTS_DB_ID`、`NOTION_HOLDINGS_DB_ID`），不要寫死在程式碼裡

## 明確不在這次範圍內

- 信用卡逐筆消費紀錄與分類
- 股票買賣交易帳本、成本基礎/損益計算（只算現值，不算賺賠）
- AXIS 整合本身（等這個獨立程式先能動、有 API 之後再說）
