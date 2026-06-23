# Implementation Plan: MyCare

## Overview

本計畫將 `spec.md` 拆成可逐步實作與驗證的工程任務。整體方向是先建立 Flask 分層基礎與本機前端資源，再以垂直切片方式完成首頁、登入註冊、聊天、語音輸入、個人紀錄與後台管理。每個階段都必須保持系統可啟動、可測試，並符合 Repository / Service / MVC Controller / Web API Controller 分層。

## Implementation Status

截至目前已建立第一版 MVP 系統：

- [x] Flask application factory、設定檔、SQLite schema 與 health API。
- [x] Repository / Service / MVC Controller / API Controller 分層骨架。
- [x] 本機 vendor 前端資源：Bootstrap、Vue、axios、SweetAlert2。
- [x] Hero 首頁、登入、註冊、聊天、聊天紀錄、個人資料、後台儀表板與後台資料查詢頁。
- [x] session-based authentication 與 user / admin 權限保護。
- [x] 聊天 API、聊天紀錄保存、語音輸入前端支援與文字 fallback。
- [x] 後台 dashboard API、records API 與使用者摘要查詢。
- [x] KnowledgeSource repository 與長照回答免責提醒。
- [ ] 自動化測試尚未在本機執行，因目前環境找不到 `python` 或 `py` 指令。

## Architecture Decisions

- 使用 Flask application factory pattern，讓測試與不同環境設定更容易切換。
- MVC Controller 與 API Controller 分離，MVC 回傳 Jinja2 HTML，API 回傳 JSON。
- Service 層承接商業邏輯，Controller 只負責 request / response 與 template rendering。
- Repository 層封裝資料存取，避免 Controller 或 Service 直接散落資料查詢細節。
- 第一版使用 session-based authentication，降低前期認證複雜度。
- 第一版聊天 responder 採 mock / FAQ / rules 可替換設計，先驗證聊天流程，不先綁死外部 LLM。
- 前端第三方資源全部放在 `app/static/vendor/`，template 一律使用 `url_for('static', filename='...')` 載入。
- 語音輸入使用 Web Speech API；不支援時保留文字輸入 fallback。
- 後台以工作導向 dashboard 與資料查詢為主，不做行銷式頁面。

## Dependency Graph

```text
Project foundation
  -> Flask app factory / config / blueprint registration
  -> Base layout / static asset loading
  -> Health API and test client

Auth foundation
  -> User model / repository
  -> AuthService
  -> Auth MVC pages
  -> Auth API endpoints
  -> Route protection

Chat foundation
  -> Chat session / message models and repositories
  -> LongTermCareConsultationService
  -> ChatService
  -> Chat API
  -> Chat MVC page and Vue app
  -> Voice input
  -> Chat history

Profile foundation
  -> UserProfile model / repository
  -> ProfileService
  -> Profile API
  -> User history and profile views

Admin foundation
  -> Admin authorization
  -> DashboardService
  -> Admin dashboard API
  -> Admin dashboard UI
  -> Records query API
  -> Records query UI

Knowledge hardening
  -> KnowledgeSource model / repository
  -> Source version metadata
  -> Consultation answer boundaries
  -> Answer quality tests
```

## Phase 1: Foundation

### Task 1: 建立專案骨架與 Flask application factory

**Description:** 建立 Flask 專案基本目錄、`create_app()`、設定檔、extensions placeholder 與 `run.py`，讓應用程式可以啟動並被 pytest 建立測試 client。

**Acceptance criteria:**
- [ ] `app/__init__.py` 提供 `create_app()`。
- [ ] `run.py` 可啟動 Flask app。
- [ ] `app/config.py` 有基礎設定類別。
- [ ] 測試可建立 Flask test client。

**Verification:**
- [ ] Tests pass: `pytest -v tests/test_health_api.py`
- [ ] Manual check: `python run.py` 可啟動開發伺服器。

**Dependencies:** None

**Files likely touched:**
- `app/__init__.py`
- `app/config.py`
- `app/extensions.py`
- `run.py`
- `requirements.txt`
- `tests/conftest.py`
- `tests/test_health_api.py`

**Estimated scope:** M

### Task 2: 建立 Blueprint 註冊與 Health API

**Description:** 建立 API controller 基礎與 `/api/health`，確認 JSON API 統一格式與 blueprint 註冊流程可運作。

**Acceptance criteria:**
- [ ] `/api/health` 回傳 HTTP 200。
- [ ] response 格式符合 `{ success, data, message }`。
- [ ] API Controller 放在 `app/controllers/api/`。

**Verification:**
- [ ] Tests pass: `pytest -v tests/test_health_api.py`

**Dependencies:** Task 1

**Files likely touched:**
- `app/__init__.py`
- `app/controllers/__init__.py`
- `app/controllers/api/__init__.py`
- `app/controllers/api/health_api_controller.py`
- `tests/test_health_api.py`

**Estimated scope:** S

### Task 3: 建立 base layout 與本機 vendor 載入

**Description:** 建立 Jinja2 base layout、全站 CSS / JS 入口與本機 vendor 目錄結構，讓頁面可以離線載入 Bootstrap、Vue、axios、SweetAlert2。

**Acceptance criteria:**
- [ ] `base.html` 使用 `url_for('static', filename='...')` 載入資源。
- [ ] vendor 目錄符合 `AGENTS.md` 建議結構。
- [ ] 不出現 `https://` CDN script 或 stylesheet。

**Verification:**
- [ ] Manual check: View source 確認資源路徑為 `/static/...`。
- [ ] Manual check: Network 不出現 CDN 請求。

**Dependencies:** Task 1

**Files likely touched:**
- `app/templates/layouts/base.html`
- `app/static/css/site.css`
- `app/static/js/app.js`
- `app/static/vendor/`

**Estimated scope:** M

## Checkpoint: Foundation

- [ ] `python run.py` 可啟動。
- [ ] `pytest -v` 至少通過 foundation 測試。
- [ ] `/api/health` 可用。
- [ ] 首個 template 可載入本機靜態資源。
- [ ] 尚未引入 CDN。

## Phase 2: Home and Authentication

### Task 4: 建立 Hero 首頁

**Description:** 實作首頁 MVC route、Hero template 與科技感長照動態視覺。首頁需提供清楚主題、Logo / 系統名稱、開始諮詢 CTA、登入與註冊入口。

**Acceptance criteria:**
- [ ] `/` 回傳 HTTP 200。
- [ ] Banner 左側顯示 Logo 與系統名稱。
- [ ] Hero 有主標題、副標、主要 CTA、次要入口。
- [ ] Hero 動態視覺不依賴 CDN。
- [ ] 小螢幕版面不重疊。

**Verification:**
- [ ] Tests pass: `pytest -v tests/test_mvc_pages.py`
- [ ] Manual check: Desktop 與 mobile viewport 檢查首頁。

**Dependencies:** Task 3

**Files likely touched:**
- `app/controllers/mvc/home_controller.py`
- `app/controllers/mvc/__init__.py`
- `app/templates/home/index.html`
- `app/static/js/pages/home.js`
- `app/static/css/site.css`
- `tests/test_mvc_pages.py`

**Estimated scope:** M

### Task 5: 建立使用者 model、repository 與 AuthService

**Description:** 建立使用者資料結構、基礎 repository 與 AuthService，支援註冊資料驗證、密碼 hash、登入驗證與角色欄位。

**Acceptance criteria:**
- [ ] 使用者 email 不可重複。
- [ ] 密碼以 hash 形式儲存。
- [ ] AuthService 可驗證正確與錯誤登入。
- [ ] 使用者角色支援 `user` 與 `admin`。

**Verification:**
- [ ] Tests pass: `pytest -v tests/test_auth_service.py`

**Dependencies:** Task 1

**Files likely touched:**
- `app/models/user.py`
- `app/repositories/base_repository.py`
- `app/repositories/user_repository.py`
- `app/services/auth_service.py`
- `tests/test_auth_service.py`

**Estimated scope:** M

### Task 6: 建立登入註冊頁與 Auth API

**Description:** 建立註冊、登入、登出 MVC 頁面與 API endpoint，串接 AuthService 與 session-based authentication。

**Acceptance criteria:**
- [ ] `/login` 與 `/register` 回傳 HTTP 200。
- [ ] `/api/auth/register` 可建立使用者。
- [ ] `/api/auth/login` 可登入並建立 session。
- [ ] `/api/auth/logout` 可登出。
- [ ] API 失敗時回傳統一錯誤格式。

**Verification:**
- [ ] Tests pass: `pytest -v tests/test_auth_service.py tests/test_mvc_pages.py`
- [ ] Manual check: 可註冊、登入、登出。

**Dependencies:** Task 5

**Files likely touched:**
- `app/controllers/mvc/auth_controller.py`
- `app/controllers/api/auth_api_controller.py`
- `app/templates/auth/login.html`
- `app/templates/auth/register.html`
- `app/static/js/pages/auth.js`
- `tests/test_mvc_pages.py`
- `tests/test_auth_service.py`

**Estimated scope:** M

### Task 7: 建立 route protection helper

**Description:** 建立登入與管理者權限檢查工具，供聊天頁、個人資料頁與後台頁面共用。

**Acceptance criteria:**
- [ ] 未登入使用者存取受保護 MVC 頁面會導向登入或被拒絕。
- [ ] 未登入使用者呼叫受保護 API 會收到 401。
- [ ] 非管理者存取 admin API 會收到 403。
- [ ] 權限檢查邏輯不散落在各 controller。

**Verification:**
- [ ] Tests pass: `pytest -v tests/test_mvc_pages.py tests/test_admin_api.py`

**Dependencies:** Task 6

**Files likely touched:**
- `app/controllers/auth_guards.py`
- `app/controllers/mvc/chat_controller.py`
- `app/controllers/mvc/admin_controller.py`
- `app/controllers/api/admin_api_controller.py`
- `tests/test_mvc_pages.py`
- `tests/test_admin_api.py`

**Estimated scope:** M

## Checkpoint: Home and Auth

- [ ] 首頁、登入、註冊頁可正常開啟。
- [ ] 使用者可註冊、登入、登出。
- [ ] 受保護路由會檢查登入。
- [ ] `pytest -v` 通過目前測試。

## Phase 3: Chat MVP

### Task 8: 建立聊天資料模型與 repositories

**Description:** 建立 ChatSession 與 ChatMessage 的資料結構與 repository，支援建立 session、保存訊息、查詢使用者自己的聊天紀錄。

**Acceptance criteria:**
- [ ] 可建立新的 chat session。
- [ ] 可保存 user / assistant 訊息。
- [ ] 可依使用者查詢 chat sessions。
- [ ] 可依 session 查詢 messages。

**Verification:**
- [ ] Tests pass: `pytest -v tests/test_chat_service.py`

**Dependencies:** Task 5

**Files likely touched:**
- `app/models/chat.py`
- `app/repositories/chat_session_repository.py`
- `app/repositories/chat_message_repository.py`
- `tests/test_chat_service.py`

**Estimated scope:** M

### Task 9: 建立長照諮詢服務與回答邊界

**Description:** 建立 `LongTermCareConsultationService`，第一版使用 mock / FAQ / rules responder 產生可預期回覆，並確保每次回覆都有免責提醒。

**Acceptance criteria:**
- [ ] 空訊息不產生正常回答。
- [ ] 一般長照問題可取得初步諮詢文字。
- [ ] 回覆必須包含免責提醒。
- [ ] 不宣稱正式資格判定。

**Verification:**
- [ ] Tests pass: `pytest -v tests/test_chat_service.py`

**Dependencies:** Task 8

**Files likely touched:**
- `app/services/long_term_care_consultation_service.py`
- `tests/test_chat_service.py`

**Estimated scope:** S

### Task 10: 建立 ChatService 與 `/api/chat`

**Description:** 建立聊天 service 與 API endpoint，串接 session 建立、訊息保存、長照諮詢回覆與統一 JSON response。

**Acceptance criteria:**
- [ ] 登入使用者可 POST `/api/chat`。
- [ ] 空訊息回傳失敗格式。
- [ ] 成功訊息會保存 user message 與 assistant reply。
- [ ] response 含 `session_id`、`reply`、`disclaimer`。

**Verification:**
- [ ] Tests pass: `pytest -v tests/test_chat_service.py`
- [ ] Manual check: 以登入 session 呼叫 `/api/chat` 可得到回覆。

**Dependencies:** Task 7, Task 9

**Files likely touched:**
- `app/services/chat_service.py`
- `app/controllers/api/chat_api_controller.py`
- `tests/test_chat_service.py`

**Estimated scope:** M

### Task 11: 建立 GPT 風格聊天頁

**Description:** 建立聊天 MVC 頁面與 Vue app，使用 axios 呼叫 `/api/chat`，顯示訊息串、loading、錯誤提示與回答。

**Acceptance criteria:**
- [ ] `/chat` 需登入才能進入。
- [ ] 頁面呈現 GPT 風格訊息串。
- [ ] 可輸入文字並送出。
- [ ] loading 狀態與錯誤提示可見。
- [ ] Ajax 邏輯在 `app/static/js/pages/chat.js`，不塞在 template。

**Verification:**
- [ ] Tests pass: `pytest -v tests/test_mvc_pages.py tests/test_chat_service.py`
- [ ] Manual check: 登入後送出測試訊息。

**Dependencies:** Task 10

**Files likely touched:**
- `app/controllers/mvc/chat_controller.py`
- `app/templates/chat/index.html`
- `app/static/js/pages/chat.js`
- `app/static/css/site.css`
- `tests/test_mvc_pages.py`

**Estimated scope:** M

## Checkpoint: Chat MVP

- [ ] 登入使用者可完成文字聊天。
- [ ] 聊天訊息有保存。
- [ ] API 回應格式一致。
- [ ] 長照回答含免責提醒。
- [ ] `pytest -v` 通過目前測試。

## Phase 4: Voice Input and User History

### Task 12: 加入語音輸入

**Description:** 在聊天頁加入 Web Speech API 語音轉文字功能，並處理不支援瀏覽器的 fallback。

**Acceptance criteria:**
- [ ] 支援 Web Speech API 時可開始與停止聆聽。
- [ ] 辨識結果會填入文字輸入框。
- [ ] 語音送出的 `input_type` 為 `voice`。
- [ ] 不支援時仍可使用文字輸入。

**Verification:**
- [ ] Manual check: 支援瀏覽器測試語音輸入。
- [ ] Manual check: 模擬不支援路徑，確認文字輸入可用。

**Dependencies:** Task 11

**Files likely touched:**
- `app/static/js/pages/chat.js`
- `app/templates/chat/index.html`
- `app/static/css/site.css`

**Estimated scope:** S

### Task 13: 建立個人資料 API 與服務

**Description:** 建立 UserProfile model、repository、service 與 `/api/profile`，讓使用者可讀取與更新自己的基本資料。

**Acceptance criteria:**
- [ ] 登入使用者可 GET `/api/profile`。
- [ ] 登入使用者可 PUT `/api/profile`。
- [ ] 一般使用者不能讀取他人 profile。
- [ ] 欄位符合 spec 第一版個人資訊範圍。

**Verification:**
- [ ] Tests pass: `pytest -v`

**Dependencies:** Task 7

**Files likely touched:**
- `app/models/profile.py`
- `app/repositories/profile_repository.py`
- `app/services/profile_service.py`
- `app/controllers/api/profile_api_controller.py`
- `tests/test_auth_service.py`

**Estimated scope:** M

### Task 14: 建立聊天歷史頁與 session detail API

**Description:** 讓使用者可以查看自己的聊天 session 列表與單筆對話內容。

**Acceptance criteria:**
- [ ] `/api/chat/sessions` 只回傳登入者自己的 sessions。
- [ ] `/api/chat/sessions/<session_id>` 只允許 session owner 讀取。
- [ ] `/chat/history` 可顯示歷史聊天紀錄。
- [ ] 非擁有者存取回傳 403 或 404。

**Verification:**
- [ ] Tests pass: `pytest -v tests/test_chat_service.py tests/test_mvc_pages.py`
- [ ] Manual check: 登入後可查看聊天紀錄。

**Dependencies:** Task 10, Task 13

**Files likely touched:**
- `app/controllers/api/chat_api_controller.py`
- `app/controllers/mvc/chat_controller.py`
- `app/templates/chat/history.html`
- `app/static/js/pages/chat_history.js`
- `tests/test_chat_service.py`

**Estimated scope:** M

## Checkpoint: Voice and History

- [ ] 文字聊天與語音輸入可用。
- [ ] 使用者可查看自己的聊天紀錄。
- [ ] Profile API 可讀寫自己的資料。
- [ ] 權限隔離測試通過。
- [ ] `pytest -v` 通過。

## Phase 5: Admin Dashboard and Records

### Task 15: 建立管理者頁面入口與權限測試

**Description:** 建立 admin MVC controller 與基本頁面骨架，確保只有 admin 可以進入後台。

**Acceptance criteria:**
- [ ] `/admin` 或 `/admin/dashboard` 需 admin 權限。
- [ ] 一般使用者不可進入後台。
- [ ] 未登入使用者會導向登入或被拒絕。

**Verification:**
- [ ] Tests pass: `pytest -v tests/test_admin_api.py tests/test_mvc_pages.py`

**Dependencies:** Task 7

**Files likely touched:**
- `app/controllers/mvc/admin_controller.py`
- `app/templates/admin/dashboard.html`
- `app/templates/admin/records.html`
- `tests/test_admin_api.py`
- `tests/test_mvc_pages.py`

**Estimated scope:** S

### Task 16: 建立 DashboardService 與 dashboard API

**Description:** 建立後台儀表板資料服務與 `/api/admin/dashboard`，統計諮詢量、使用者數、常見分類、語音比例與近期紀錄。

**Acceptance criteria:**
- [ ] Admin 可取得 dashboard JSON。
- [ ] 非 admin 呼叫回傳 403。
- [ ] 回應包含今日、本週、本月諮詢量。
- [ ] 回應包含使用者總數、語音比例、最近聊天紀錄。

**Verification:**
- [ ] Tests pass: `pytest -v tests/test_admin_api.py`

**Dependencies:** Task 8, Task 15

**Files likely touched:**
- `app/services/dashboard_service.py`
- `app/controllers/api/admin_api_controller.py`
- `tests/test_admin_api.py`

**Estimated scope:** M

### Task 17: 建立後台 dashboard UI

**Description:** 建立工作導向後台 dashboard UI，用 Vue 與 axios 讀取 admin dashboard API，以資訊卡、表格或簡易圖形呈現統計。

**Acceptance criteria:**
- [ ] Dashboard 顯示諮詢量、使用者數、常見分類、語音比例、近期紀錄。
- [ ] UI 資訊密度適合管理者掃描。
- [ ] 不引用 CDN 圖表套件。
- [ ] loading 與錯誤狀態有處理。

**Verification:**
- [ ] Manual check: admin 登入後可看到 dashboard。
- [ ] Manual check: Network 無 CDN 請求。

**Dependencies:** Task 16

**Files likely touched:**
- `app/templates/admin/dashboard.html`
- `app/static/js/pages/admin_dashboard.js`
- `app/static/css/site.css`

**Estimated scope:** M

### Task 18: 建立後台聊天紀錄查詢 API

**Description:** 建立 `/api/admin/records` 與使用者摘要查詢，支援依日期、使用者、關鍵字與分類或狀態篩選聊天紀錄。

**Acceptance criteria:**
- [ ] Admin 可依條件查詢聊天紀錄。
- [ ] 非 admin 呼叫回傳 403。
- [ ] 支援日期區間、使用者、關鍵字、狀態參數。
- [ ] 可取得單筆使用者摘要。

**Verification:**
- [ ] Tests pass: `pytest -v tests/test_admin_api.py`

**Dependencies:** Task 16

**Files likely touched:**
- `app/controllers/api/admin_api_controller.py`
- `app/services/dashboard_service.py`
- `app/repositories/chat_session_repository.py`
- `app/repositories/chat_message_repository.py`
- `tests/test_admin_api.py`

**Estimated scope:** M

### Task 19: 建立後台 records UI

**Description:** 建立管理者資料查詢頁，提供篩選表單、結果列表與單筆對話詳情檢視。

**Acceptance criteria:**
- [ ] 管理者可輸入篩選條件查詢。
- [ ] 查詢結果以表格或列表顯示。
- [ ] 可點開單筆對話詳情。
- [ ] loading、空結果、錯誤狀態都有處理。

**Verification:**
- [ ] Manual check: admin 可查詢與檢視紀錄。
- [ ] Tests pass: `pytest -v tests/test_admin_api.py`

**Dependencies:** Task 18

**Files likely touched:**
- `app/templates/admin/records.html`
- `app/static/js/pages/admin_records.js`
- `app/static/css/site.css`

**Estimated scope:** M

## Checkpoint: Admin

- [ ] 管理者可進入後台。
- [ ] Dashboard 統計 API 與 UI 可用。
- [ ] Records 查詢 API 與 UI 可用。
- [ ] 一般使用者不可進入後台或呼叫 admin API。
- [ ] `pytest -v` 通過。

## Phase 6: Knowledge Source and Release Hardening

### Task 20: 建立 KnowledgeSource repository 與資料版本欄位

**Description:** 建立知識來源資料結構與 repository，為後續導入正式長照資料來源預留版本、來源與啟用狀態。

**Acceptance criteria:**
- [ ] 可建立與查詢 active knowledge sources。
- [ ] 資料包含 ROC / AD 年度版本欄位。
- [ ] 資料包含 official_url 與 source_type。

**Verification:**
- [ ] Tests pass: `pytest -v`

**Dependencies:** Task 9

**Files likely touched:**
- `app/models/knowledge_source.py`
- `app/repositories/knowledge_source_repository.py`
- `app/services/long_term_care_consultation_service.py`
- `tests/test_chat_service.py`

**Estimated scope:** M

### Task 21: 加強長照回答品質與風險防線

**Description:** 確保回答不宣稱正式資格判定，對未知問題提供安全回覆，並保留官方來源與人工確認提示。

**Acceptance criteria:**
- [ ] 每個回答都有免責提醒。
- [ ] 不確定問題不捏造政策內容。
- [ ] 回答可包含官方來源提示。
- [ ] 測試涵蓋未知問題與敏感問題。

**Verification:**
- [ ] Tests pass: `pytest -v tests/test_chat_service.py`

**Dependencies:** Task 20

**Files likely touched:**
- `app/services/long_term_care_consultation_service.py`
- `tests/test_chat_service.py`

**Estimated scope:** S

### Task 22: 全站驗收與文件同步

**Description:** 進行全站測試、手動驗收、檢查無 CDN、更新 `spec.md` 或 `plan.md` 中已變更的決策。

**Acceptance criteria:**
- [ ] `pytest -v` 全部通過。
- [ ] 首頁、登入、聊天、語音、歷史、後台流程完成手動檢查。
- [ ] Network 無 CDN 請求。
- [ ] 規格與計畫文件反映實際實作。

**Verification:**
- [ ] Tests pass: `pytest -v`
- [ ] Manual check: 完整 MVP flow。

**Dependencies:** Task 21

**Files likely touched:**
- `spec.md`
- `plan.md`
- `README.md`
- test files as needed

**Estimated scope:** S

## Checkpoint: Complete

- [ ] 使用者可完成註冊、登入、聊天、語音輸入與查看歷史紀錄。
- [ ] 管理者可查看 dashboard 與 records。
- [ ] 所有 API 符合統一 response 格式。
- [ ] 分層規則未被破壞。
- [ ] 無 CDN。
- [ ] `pytest -v` 通過。
- [ ] `spec.md` 與 `plan.md` 是最新狀態。

## Parallelization Opportunities

### Safe to Parallelize

- Task 4 Hero 首頁與 Task 5 AuthService，可在 base layout 完成後平行。
- Task 12 語音輸入與 Task 13 Profile API，可在聊天 MVP 完成後平行。
- Task 17 dashboard UI 與 Task 18 records API，可在 dashboard API contract 穩定後由不同工作流處理。
- Task 20 KnowledgeSource 與 Task 19 records UI，可在核心聊天與後台資料查詢穩定後平行。

### Must Be Sequential

- Task 1 必須在所有實作前完成。
- Task 5 必須早於 Task 6 與 Task 7。
- Task 7 必須早於聊天、個人資料與後台權限保護。
- Task 8 到 Task 11 應依序完成，確保聊天資料、服務、API、UI 一路垂直打通。
- Task 16 必須早於 Task 17。
- Task 18 必須早於 Task 19。

### Needs Coordination

- Auth session 格式會影響所有受保護 API 與 MVC route。
- Chat session / message repository contract 會影響聊天頁、歷史頁、dashboard 與 records。
- Admin dashboard data shape 需先固定，再做 UI。
- 若決定引入外部 LLM 或圖表套件，需要先更新 `spec.md` 並取得確認。

## Risks and Mitigations

| Risk | Impact | Mitigation |
| --- | --- | --- |
| 前端 vendor 檔案未放入專案導致頁面無法離線運作 | High | Task 3 先建立 vendor 載入並手動檢查 Network |
| 聊天功能過早綁定外部 LLM，造成個資與成本風險 | High | 第一版使用可替換 responder，LLM 作為 Ask First 決策 |
| 權限檢查散落各 controller，後續容易漏保護 | High | Task 7 建立共用 guard，再套用到 protected routes |
| 聊天紀錄涉及個資與健康資訊 | High | 一般使用者只能看自己的資料，admin API 需角色檢查 |
| 語音輸入瀏覽器支援不一致 | Medium | Web Speech API 加 feature detection 與文字 fallback |
| 後台 dashboard 圖表需求膨脹 | Medium | 第一版用簡易圖表 / 資訊卡，新增圖表套件需先確認 |
| 任務超過 5 個檔案導致變更太大 | Medium | 每個任務以單一功能切片為界，必要時再拆小 |
| 長照政策回答不準確 | High | 回覆加免責提醒、保留知識來源版本，不做正式資格判定 |

## Open Questions

- 第一版 responder 要採 mock、FAQ rules，還是直接串接外部 LLM API？
- 是否要使用資料庫與 ORM？若是，選擇 SQLite / PostgreSQL 與 migration 工具需另行確認。
- Bootstrap、Vue、axios、SweetAlert2 的本機 vendor 檔案是否已提供，或需要下載固定版本？
- 後台圖表是否允許加入本機圖表套件？
- 使用者個人資料是否需要保存更多敏感欄位？若需要，需先定義遮罩、權限與保存策略。
- 管理者角色是否只分 `admin`，還是需要更細的客服人員、資料檢視者等角色？
