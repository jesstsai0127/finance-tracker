# finance-tracker

個人理財追蹤服務，獨立專案，之後可能開源，跑在 YYDS 上，之後由 AXIS（`~/projects/telegram-mcp-suite/tg-bridge`）透過 API 接回去使用。這個 repo 刻意獨立於 `~/projects` 之外，避免混進 AXIS 個人資料/機密的歷史紀錄。

## 開發紀律（硬規則）

- **開發跟「使用者實際在用的那個 instance」要分開**：改程式、除錯不可以直接對著使用者真的在用（`data/finance.db` 有真實資料）的那個 container 重啟、拿真實資料驗證。正確性驗證優先靠 `pytest`（已隔離、用 in-memory DB + mock 外部服務）；要手動驗證時另外起一個一次性 instance（不同 port、空白/假資料），不要碰真實那份
- 使用者實際安裝執行的版本，跟著 git tag 走（目前 `v0.1.0`），不是「HEAD currently 改到哪就是哪」——要更新使用者正在用的那份，是一個獨立、刻意的「發版」動作（測試過、tag 好版本、才 rebuild+restart 真的在跑的那個），不是開發過程中的附帶步驟
- `.env.example` 只能放通用佔位符，不可以貼真實的個人 Notion DB ID／API key 等值進去（2026-07-06 曾誤把真實 DB ID 當範例值寫進去，已修正）
- 開發中發現可優化項目，記到 `lessons-learned.md`（格式見檔案內範本），不用等真的踩雷

## 背景與範圍

使用者要追蹤：存款（永豐/玉山/台新/郵局）、貸款、信用卡（**這階段只記月結總額，不拆逐筆消費，逐筆分類明確延後到之後階段**）、現金、證券持股（台股/美股，使用者手動輸入持有股數，程式需要能算出隨股價每天變動的現值）。

**已經排除的方案**（不要重新評估，這些已經研究過）：
- 銀行 Open Banking API：只開放給已核准的 TSP，個人無法申請
- 麻布記帳等「代理登入」方案：需要存使用者網銀密碼、走金管會沙盒認證，個人專案不該做
- Ghostfolio/Actual Budget：這階段不用，只有 Firefly III 的資料模型（帳戶/負債概念）當參考

## 技術選型（已確認，不要重新討論）

- **語言/框架**：Python + FastAPI（Pydantic 型別驗證、自動產生 OpenAPI `/docs`，方便之後開源跟 AXIS 對接）
- **資料庫**：SQLite（個人資料量小，零設定，別人 fork 下來不用額外裝資料庫服務）
  - ⚠️ 目前沒有 migration 工具（沒用 Alembic），schema 改動全靠 `Base.metadata.create_all()`，只會建缺少的表、**不會**對已存在的表加欄位。2026-07-06 加 `is_liability` 欄位時就因為這樣線上 500（`no such column`），當時 DB 剛好還是空的所以直接砍檔重建解決。之後如果已經有真實資料，schema 改動要嘛手動寫 `ALTER TABLE`，要嘛在能接受風險的情況下才能繼續用砍檔重建這招
- **部署**：Docker，比照 `~/notification-gateway/` 的模式（`python:3.12-slim` base、docker-compose.yml 綁 `127.0.0.1:3004:3004`、容器內綁 `0.0.0.0`、`GET /health`、docker-compose 原生 healthcheck）。3004 是目前機器上下一個空號 port（3001=tg-bridge、3002=AI Gateway、3003=通知閘道）

## 資料模型（Phase 1）

**accounts**（存款/貸款/信用卡/房地產/退休金...，一張表用 `is_liability` 區分資產或負債，比照 Firefly III 的帳戶/負債概念）
- id, name, institution（永豐/玉山/台新/郵局...）, **type（2026-07-06 起改成自由文字，不再限制 deposit/loan/credit_card/cash 這 4 個值，方便之後加房地產/退休金/保單等新類型不用改程式碼）**, **is_liability**（布林，決定這筆要不要從淨值扣掉；建立時省略的話，`type` 剛好是舊的 `loan`/`credit_card` 字串會自動推斷成負債，其他一律預設資產——新類型一定要自己講清楚）, balance, currency, updated_at
- 信用卡只記本月帳單總額進 balance，不拆逐筆
- ⚠️ `is_liability` 才是淨值計算唯一依據，不要回頭用 type 字串猜（2026-07-06 之前的版本直接判斷 `type == loan/credit_card` 才是負債，導致貸款/信用卡餘額被當資產加進淨值，方向整個反了，發現後已修正）

**holdings**（證券持股，只存股數，不記錄逐筆買賣交易）
- id, symbol（例如 2330.TW 或 AAPL）, market（TW/US）, quantity, updated_at

**價格擷取**（算現值用，即時查詢不落地存歷史股價）
- 台股：`openapi.twse.com.tw`（官方免費、不用申請 key）
- 美股：Yahoo Finance 非官方端點

## API 端點（Phase 1）

- `GET /health`
- `GET /v1/accounts`、`POST /v1/accounts`、`PATCH /v1/accounts/{id}`、`DELETE /v1/accounts/{id}`
- `GET /v1/holdings`、`POST /v1/holdings`、`PATCH /v1/holdings/{id}`、`DELETE /v1/holdings/{id}`
- `GET /v1/networth`：彙總 accounts 餘額 + holdings（股數 × 即時股價）算出總淨值，依幣別分組，這是 AXIS 之後主要會呼叫的端點
- `POST`/建立時 `balance`、`quantity` 皆可省略，預設 0——「建立帳戶/持股身份」跟「填入金額/股數」是兩個獨立動作，不強迫使用者一次提供全部欄位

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

## AXIS 整合（2026-07-06，經過三次迭代才定案）

- `~/projects/telegram-mcp-suite/tg-bridge/lib/finance-tracker.js` 是薄 client，呼叫這裡的 `/health` 跟 `/v1/networth`
- **新增/修改/刪除一律走網頁 UI（見下），Telegram 完全不做這件事。** 帳戶類型改成自由文字＋`is_liability` 之後，逗號語法只會越來越難打，使用者本人也覺得記 id 再下指令不直覺，改成統一導去網頁表單
- Telegram 端只留 **`/net_worth`** 一個獨立頂層指令（查詢淨值，附網頁 UI 連結）。中間試過兩種做法都被使用者否決，記下來避免之後重蹈覆轍：
  1. 一開始是 8 個 CRUD 相關頂層指令（`/addaccount`、`/updatebalance`...）→ 使用者覺得太多，怕塞爆「/」選單
  2. 改成收斂進 `/finance` 底下用子指令（`/finance networth`、`/finance accounts`...）→ 使用者實際用起來才發現 Telegram 的 `setMyCommands` 選單**只認得到根指令，看不到子指令**，子指令完全不會出現在「/」自動完成裡，體感等於「只有打對字的人才找得到」，不直覺
  3. 最後定案：拿掉 `/finance` 整組，只留 `/net_worth`（唯一真正會想「隨手問一句」的查詢），`accounts`/`holdings` 清單需求全部導去網頁（網頁本來就比文字清單更適合瀏覽）
- `checkOpsHealth()`（`/status` 用）非同步查一次 `/health`，finance-tracker 掛掉只會讓 `/status` 顯示 ❌，不會拖垮其他 AXIS 功能（沒有做「啟動時檢查失敗就整個 process crash」，那樣風險太大）

## 網頁 UI（2026-07-06 新增，唯一的新增/修改/刪除入口；2026-07-06 拆成兩頁套用深色新規格）

- 兩個獨立頁面，規格見 `~/projects/assistant/web-ui-style-guide.md`（深色版，Inter 字型，不用框架）：
  - `/net_worth`（`app/static/net_worth.html`）：唯讀總覽，Telegram `/net_worth` 指令連過去的頁面，只顯示淨值跟明細，不能編輯
  - `/net_worth_settings`（`app/static/net_worth_settings.html`）：新增/修改/刪除帳戶、持股的管理頁，兩者故意分開，不要合併回一頁
- `app/main.py` 用明確的 FastAPI route（`FileResponse`）分別回這兩個 HTML 檔，不是靠 `StaticFiles` 掛整個目錄；`GET /` 導向（307 redirect）`/net_worth`
- 帳戶類型欄位是 `<input list="...">`（自由輸入＋常見選項 datalist 建議），另外有「這是負債」勾選框對應 `is_liability`；新增帳戶/持股表單可以順便填「起始金額/股數」（可留空，預設 0）——一開始設計成兩個獨立動作（建立身份 vs 填數值），後來使用者反應「還要回頭找那一列填金額」不直覺，改成表單本身可以順便帶初始值，PATCH 改值的操作還是保留（之後要改既有的數字用）
- Port binding：`docker-compose.yml` 除了 `127.0.0.1:3004`（給同機的 AXIS/tg-bridge 呼叫），另外加綁 YYDS 的 Tailscale IP（`100.104.146.38:3004`），讓同一個 tailnet 裡的裝置（例如手機瀏覽器）能連進來新增/修改資料——不是對外公開網路，只有已加入這個 tailnet 的裝置能連
- ⚠️ 若 YYDS 的 Tailscale IP 變動（重新加入 tailnet 等情況），`docker-compose.yml` 裡的 IP 跟 `tg-bridge` 的 `FINANCE_TRACKER_UI_URL`（現在指向 `/net_worth`，不是裸 `/`）都要跟著更新

## 待辦：歷史資料（2026-07-06 討論，尚未實作）

- 使用者未來想在 `/net_worth` 頁面加趨勢圖，但目前 `accounts.balance`／`holdings.quantity` 是直接覆蓋的欄位，改值當下舊值就不見了，只有 `updated_at`（最後改動時間），沒有「某個時間點的值是多少」這種歷史序列
- 已確認**不能**靠 Notion 抄捷徑：查證過 Notion API 沒有讀取欄位歷史/過去數值的 endpoint（官方文件 + 社群討論都證實），而且我們自己對 Notion 的同步本來就是 upsert 同一頁，Notion 端現在也只有最新狀態，沒有藏著歷史資料
- 結論：要做趨勢圖，歷史紀錄要在 finance-tracker 自己這邊做（例如另開一張 snapshot 表，在改值當下或排程時多存一筆帶時間戳的紀錄），下一步等使用者確認要怎麼設計再動手

## 明確不在這次範圍內

- 信用卡逐筆消費紀錄與分類
- 股票買賣交易帳本、成本基礎/損益計算（只算現值，不算賺賠）
- 完整交易分類帳（Firefly III/YNAB 那種「餘額是交易加總算出來的」模型）——目前 balance/quantity 就是可以直接改的欄位，這是刻意的簡化
