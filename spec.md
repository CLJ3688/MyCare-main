# Spec: MyCare

## 1. Objective

建立一個名為 MyCare 的 Python Flask 網站系統，提供智能聊天機器人作為中華民國116年十年長照計畫的初步諮詢入口。系統需支援文字與語音輸入、登入註冊、個人聊天紀錄查閱，以及管理者後台儀表板與資料查詢。

本系統的第一版目標不是取代主管機關資格審核，而是協助一般民眾、家屬與照護相關人員快速理解長照服務、申請方向、常見問題與後續聯絡方式。

### 1.1 Target Users

- 一般民眾：查詢長照服務、補助、申請流程與聯絡窗口。
- 家屬與主要照顧者：初步了解家中長輩或失能者可能適用的長照資源。
- 長照業務承辦或客服人員：查閱諮詢紀錄、整理常見問題與需求趨勢。
- 系統管理者：管理使用者資料、檢視聊天紀錄與數位儀表板。

### 1.2 Success Outcomes

- 使用者可在首頁清楚理解系統用途並進入諮詢流程。
- 使用者可完成註冊、登入、登出。
- 使用者可透過 GPT 風格聊天頁進行文字或語音輸入。
- 使用者可於登入後查閱自己的聊天紀錄。
- 管理者可於後台檢視儀表板、查詢使用者與諮詢紀錄。
- 系統所有前端第三方資源皆使用本機離線檔案，不引用 CDN。

## 2. Assumptions

- 本系統是 RWD Web Application，不開發原生手機 App。
- 後端使用 Flask application factory pattern。
- 認證第一版採 session-based authentication。
- 第一版聊天回覆可先採規則型、FAQ 型或可替換的 mock responder；是否串接外部 LLM API 屬後續決策。
- 中華民國116年即西元2027年；長照政策內容必須可標示資料版本與來源。
- 語音輸入優先使用瀏覽器 Web Speech API；不支援時必須提供文字輸入 fallback。
- 後台第一版以資料檢視與統計圖為主，不做完整案件管理流程。

## 3. Tech Stack

### 3.1 Backend

- Language: Python
- Framework: Flask
- Rendering: Jinja2 Templates
- API: JSON REST API
- Architecture: Repository / Service / MVC Controller / Web API Controller
- Testing: pytest、Flask test client

### 3.2 Frontend

- UI Framework: Bootstrap 5.3
- MVVM: Vue 3
- Ajax: axios
- Dialog / Alert: SweetAlert2
- Static Assets: Local vendor files under `app/static/vendor/`
- No CDN: 禁止引用外部 CDN script、stylesheet 或必要圖片資源

## 4. Commands

以下為預期專案命令。若實作時新增或調整工具，需同步更新本規格。

```powershell
# 建立虛擬環境
python -m venv .venv

# Windows PowerShell 啟用虛擬環境
.\\.venv\\Scripts\\Activate.ps1

# 安裝依賴
pip install -r requirements.txt

# 啟動開發伺服器
python run.py

# 執行全部測試
pytest

# 執行詳細測試輸出
pytest -v
```

## 5. Project Structure

```text
workspace/
  AGENTS.md
  idea.md
  spec.md
  requirements.txt
  run.py
  app/
    __init__.py
    config.py
    extensions.py
    models/
      __init__.py
      user.py
      profile.py
      chat.py
      knowledge_source.py
    repositories/
      __init__.py
      base_repository.py
      user_repository.py
      profile_repository.py
      chat_session_repository.py
      chat_message_repository.py
      knowledge_source_repository.py
    services/
      __init__.py
      auth_service.py
      profile_service.py
      chat_service.py
      dashboard_service.py
      long_term_care_consultation_service.py
    controllers/
      __init__.py
      mvc/
        __init__.py
        home_controller.py
        auth_controller.py
        chat_controller.py
        admin_controller.py
      api/
        __init__.py
        health_api_controller.py
        auth_api_controller.py
        chat_api_controller.py
        profile_api_controller.py
        admin_api_controller.py
    templates/
      layouts/
        base.html
      home/
        index.html
      auth/
        login.html
        register.html
      chat/
        index.html
        history.html
      admin/
        dashboard.html
        records.html
    static/
      css/
        site.css
      js/
        app.js
        pages/
          home.js
          auth.js
          chat.js
          admin_dashboard.js
          admin_records.js
      vendor/
        bootstrap/
        vue/
        axios/
        sweetalert2/
      images/
  tests/
    conftest.py
    test_health_api.py
    test_auth_service.py
    test_chat_service.py
    test_mvc_pages.py
    test_admin_api.py
```

## 6. Functional Requirements

### 6.1 Home Page

- 首頁第一視窗必須採 Hero 風格。
- Banner 左側必須包含 Logo 與系統名稱。
- Hero 區塊必須包含：
  - 主標題
  - 簡短副標
  - 主要 CTA：開始諮詢
  - 次要入口：登入、註冊或了解更多
  - 長照科技感動態圖形
- Hero 動態圖形可用本機圖片、CSS animation、Canvas 或前端程式產生，不得依賴 CDN。
- 手機、平板、桌機尺寸皆不得出現文字重疊或 CTA 不易點擊問題。

### 6.2 Authentication

- 使用者可註冊帳號。
- 使用者可登入與登出。
- 密碼不得以明文儲存。
- 登入後才能使用個人聊天紀錄與個人資料頁。
- 管理者角色才能進入後台管理頁。
- 未登入使用者存取受保護頁面時，應導向登入頁或回傳 401 / 403 JSON 錯誤。

### 6.3 User Profile

- 使用者可保存基本個人資訊。
- 個人資訊欄位第一版包含：
  - 姓名
  - 聯絡方式
  - 縣市
  - 行政區
  - 與受照顧者關係
  - 備註
- 一般使用者只能查閱與修改自己的資料。
- 管理者可於後台查閱使用者摘要與對應聊天紀錄。

### 6.4 Chat Page

- 聊天頁必須採 GPT 風格訊息串版面。
- 使用 Vue 3 管理頁面狀態。
- 使用 axios 呼叫聊天 API。
- 使用 SweetAlert2 顯示錯誤或重要提示。
- 頁面必須支援：
  - 使用者文字輸入
  - 送出訊息
  - loading 狀態
  - 系統回覆顯示
  - 錯誤狀態處理
  - 歷史訊息顯示
- 聊天頁不得在 Jinja2 template 中撰寫大量 inline Ajax 邏輯。

### 6.5 Voice Input

- 支援瀏覽器語音輸入。
- 優先使用 Web Speech API 實作語音轉文字。
- 若瀏覽器不支援語音輸入，畫面需保留文字輸入功能。
- 語音輸入狀態需可被使用者辨識，例如待命、聆聽中、辨識完成、辨識失敗。
- 第一版只要求語音轉文字，不要求語音朗讀回覆。

### 6.6 Long-Term Care Consultation

- 系統提供中華民國116年十年長照計畫相關初步諮詢。
- 回答必須避免宣稱正式資格判定結果。
- 回覆中需提供初步諮詢免責提醒。
- 知識來源需可記錄版本、標題、來源類型、官方網址與是否啟用。
- 第一版可先以 FAQ / mock responder 完成聊天流程，後續再替換為 LLM 或 RAG 流程。

### 6.7 Chat History

- 系統需保存聊天 session。
- 系統需保存每則訊息。
- 訊息需包含：
  - session id
  - 發送者類型
  - 訊息內容
  - 輸入類型：text 或 voice
  - 建立時間
  - metadata
- 使用者可查閱自己的歷史聊天紀錄。
- 管理者可依權限查詢所有或指定範圍的聊天紀錄。

### 6.8 Admin Dashboard

- 管理者可登入後台。
- 後台儀表板需顯示：
  - 今日諮詢量
  - 本週諮詢量
  - 本月諮詢量
  - 使用者總數
  - 常見問題分類
  - 語音輸入使用比例
  - 最近聊天紀錄
- 圖表可使用本機前端資源或以 Bootstrap / CSS / Vue 實作，不得引用 CDN。

### 6.9 Admin Records

- 管理者可查詢聊天紀錄。
- 查詢條件至少包含：
  - 日期區間
  - 使用者
  - 關鍵字
  - 分類或狀態
- 管理者可檢視單筆聊天 session 詳情。
- 管理者可檢視使用者基本資訊與其聊天紀錄。

### 6.10 Health Check

- 系統需提供 `/api/health`。
- 回應格式需符合統一 JSON API 格式。

## 7. API Specification

### 7.1 Standard Response

Success:

```json
{
  "success": true,
  "data": {},
  "message": ""
}
```

Error:

```json
{
  "success": false,
  "data": null,
  "message": "錯誤訊息"
}
```

### 7.2 API Endpoints

| Method | Path | Description | Auth |
| --- | --- | --- | --- |
| GET | `/api/health` | 系統健康檢查 | No |
| POST | `/api/auth/register` | 註冊 | No |
| POST | `/api/auth/login` | 登入 | No |
| POST | `/api/auth/logout` | 登出 | Yes |
| GET | `/api/profile` | 取得個人資料 | Yes |
| PUT | `/api/profile` | 更新個人資料 | Yes |
| POST | `/api/chat` | 送出聊天訊息並取得回覆 | Yes |
| GET | `/api/chat/sessions` | 取得自己的聊天 session | Yes |
| GET | `/api/chat/sessions/<session_id>` | 取得自己的單一聊天紀錄 | Yes |
| GET | `/api/admin/dashboard` | 取得後台儀表板資料 | Admin |
| GET | `/api/admin/records` | 查詢聊天紀錄 | Admin |
| GET | `/api/admin/users/<user_id>` | 查詢使用者摘要 | Admin |

### 7.3 Chat Request

```json
{
  "session_id": "optional-existing-session-id",
  "message": "我想了解長照申請流程",
  "input_type": "text"
}
```

### 7.4 Chat Response

```json
{
  "success": true,
  "data": {
    "session_id": "session-id",
    "reply": "以下為初步諮詢方向...",
    "disclaimer": "本回覆僅供初步諮詢，正式資格與申請結果以主管機關或承辦單位認定為準。"
  },
  "message": ""
}
```

## 8. Data Model

### 8.1 User

| Field | Type | Notes |
| --- | --- | --- |
| id | string / int | Primary key |
| email | string | Unique |
| password_hash | string | 不可儲存明文密碼 |
| display_name | string | 顯示名稱 |
| role | string | user / admin |
| created_at | datetime | 建立時間 |
| last_login_at | datetime | 最後登入時間 |

### 8.2 UserProfile

| Field | Type | Notes |
| --- | --- | --- |
| id | string / int | Primary key |
| user_id | string / int | Foreign key |
| full_name | string | 姓名 |
| phone | string | 聯絡方式 |
| city | string | 縣市 |
| district | string | 行政區 |
| relationship_to_care_recipient | string | 與受照顧者關係 |
| notes | text | 備註 |
| created_at | datetime | 建立時間 |
| updated_at | datetime | 更新時間 |

### 8.3 ChatSession

| Field | Type | Notes |
| --- | --- | --- |
| id | string / int | Primary key |
| user_id | string / int | Foreign key |
| title | string | 對話標題 |
| status | string | active / archived |
| created_at | datetime | 建立時間 |
| updated_at | datetime | 更新時間 |

### 8.4 ChatMessage

| Field | Type | Notes |
| --- | --- | --- |
| id | string / int | Primary key |
| session_id | string / int | Foreign key |
| sender_type | string | user / assistant / system |
| content | text | 訊息內容 |
| input_type | string | text / voice |
| metadata_json | text / json | 額外資訊 |
| created_at | datetime | 建立時間 |

### 8.5 KnowledgeSource

| Field | Type | Notes |
| --- | --- | --- |
| id | string / int | Primary key |
| title | string | 知識來源標題 |
| source_type | string | official / faq / internal |
| version_year | string | 例如 ROC 116 / AD 2027 |
| official_url | string | 官方來源網址 |
| content_summary | text | 摘要 |
| is_active | bool | 是否啟用 |
| created_at | datetime | 建立時間 |
| updated_at | datetime | 更新時間 |

## 9. Architecture Rules

### 9.1 Repository Layer

- Repository 只負責資料存取與查詢封裝。
- Repository 不處理 Flask request / response。
- Repository 不回傳 Flask Response。
- Repository 不包含畫面邏輯。

### 9.2 Service Layer

- Service 負責商業邏輯、流程控制、驗證與錯誤處理。
- Service 可呼叫 Repository。
- Service 不直接依賴 Flask request。
- Service 不 render template。
- Service 回傳 dict、DTO、model 或 domain result。

### 9.3 MVC Controller Layer

- MVC Controller 放在 `app/controllers/mvc/`。
- MVC Controller 回傳 HTML template。
- MVC Controller 可呼叫 Service 取得頁面資料。
- MVC Controller 不直接呼叫 Repository，除非經確認為極簡例外。

### 9.4 API Controller Layer

- API Controller 放在 `app/controllers/api/`。
- API route 以 `/api/` 開頭。
- API Controller 回傳 JSON。
- API Controller 負責 request payload 解析、HTTP status code 與 response 格式。
- 商業邏輯必須委派給 Service。

## 10. Code Style

### 10.1 Python Example

```python
class ChatService:
    def __init__(self, chat_session_repository, chat_message_repository, consultation_service):
        self.chat_session_repository = chat_session_repository
        self.chat_message_repository = chat_message_repository
        self.consultation_service = consultation_service

    def send_message(self, user_id, message, input_type="text", session_id=None):
        if not message or not message.strip():
            return {
                "success": False,
                "data": None,
                "message": "訊息不可為空"
            }

        session = self.chat_session_repository.find_or_create(user_id, session_id)
        reply = self.consultation_service.generate_reply(message.strip())

        self.chat_message_repository.create(
            session_id=session.id,
            sender_type="user",
            content=message.strip(),
            input_type=input_type
        )

        self.chat_message_repository.create(
            session_id=session.id,
            sender_type="assistant",
            content=reply["content"],
            input_type="text"
        )

        return {
            "success": True,
            "data": {
                "session_id": session.id,
                "reply": reply["content"],
                "disclaimer": reply["disclaimer"]
            },
            "message": ""
        }
```

### 10.2 JavaScript Example

```javascript
const chatApp = Vue.createApp({
  data() {
    return {
      loading: false,
      inputMessage: '',
      inputType: 'text',
      messages: []
    };
  },
  methods: {
    async sendMessage() {
      if (!this.inputMessage.trim()) {
        Swal.fire('無法送出', '請先輸入諮詢內容', 'warning');
        return;
      }

      this.loading = true;

      try {
        const response = await axios.post('/api/chat', {
          message: this.inputMessage.trim(),
          input_type: this.inputType
        });

        if (!response.data.success) {
          throw new Error(response.data.message || '送出失敗');
        }

        this.messages.push(response.data.data);
        this.inputMessage = '';
      } catch (error) {
        Swal.fire('送出失敗', error.message || '請稍後再試', 'error');
      } finally {
        this.loading = false;
      }
    }
  }
});
```

### 10.3 Naming Conventions

- MVC Controller: `*_controller.py`
- API Controller: `*_api_controller.py`
- Service: `*_service.py`
- Repository: `*_repository.py`
- Templates: 依功能資料夾分組
- Page JavaScript: `app/static/js/pages/<page_name>.js`
- CSS: 共用樣式放 `app/static/css/site.css`

## 11. UI Requirements

- 首頁需採科技感長照 Hero 視覺。
- 不使用單一色系堆疊，畫面需具備足夠層次與可讀性。
- Banner 左側固定保留 Logo 與系統名稱區域。
- 聊天頁需類似 GPT 對話介面，但不可複製商標、品牌或專有視覺識別。
- 後台應偏向資訊密度高、可掃描、工作導向的 dashboard，不做行銷式 landing page。
- 所有按鈕、輸入框、訊息區在手機尺寸不可重疊。
- 所有前端互動需以 Vue binding 為主，避免直接操作 DOM。

## 12. Security and Privacy Requirements

- 密碼必須 hash 後儲存。
- 後台 API 必須檢查管理者權限。
- 一般使用者不得查閱他人個人資料或聊天紀錄。
- 聊天內容可能包含個資或健康資訊，後台查閱應限制角色。
- 錯誤訊息不得洩漏敏感系統資訊。
- 不得提交 secrets、API keys 或真實敏感個資到 repository。
- 若後續導入外部 LLM API，需重新評估個資傳輸與資料保存政策。

## 13. Testing Strategy

### 13.1 Test Framework

- 使用 pytest。
- 使用 Flask test client 測試 MVC 與 API。

### 13.2 Required Test Coverage

- Repository:
  - 建立、查詢、更新資料。
  - 查詢條件與資料轉換。
- Service:
  - 註冊、登入驗證。
  - 聊天訊息不可為空。
  - 聊天紀錄建立流程。
  - 長照諮詢回覆包含免責提醒。
  - 權限檢查。
- MVC Controller:
  - 首頁 status code 200。
  - 登入頁與註冊頁 status code 200。
  - 未登入使用者進入聊天頁需導向登入或被拒絕。
  - 管理者頁面需權限。
- API Controller:
  - JSON response 格式一致。
  - 成功與失敗 HTTP status code 正確。
  - `/api/health` 可用。
  - `/api/chat` 可送出訊息並取得統一格式回應。

### 13.3 Manual Verification

- 首頁 Hero 在手機、平板、桌機尺寸皆可讀。
- 本機 vendor 資源載入正常，Network 不出現 CDN 請求。
- 聊天頁文字輸入可用。
- 支援 Web Speech API 的瀏覽器可使用語音輸入。
- 不支援語音輸入時，文字輸入 fallback 可用。
- 管理者可查看 dashboard 與 records。

## 14. Boundaries

### Always

- 遵守 Repository / Service / Controller 分層。
- 使用 `url_for('static', filename='...')` 載入本機靜態資源。
- 使用統一 JSON API response 格式。
- 為受保護頁面與 API 加上登入或角色檢查。
- 新增功能時同步考慮 RWD。
- 實作完成後執行 pytest。

### Ask First

- 新增外部 LLM API 或第三方後端服務。
- 新增資料庫、ORM 或 migration 工具。
- 變更認證策略，例如 session 改 JWT。
- 新增前端第三方套件。
- 改變資料模型中的敏感個資欄位。
- 導入正式資格判定或案件管理流程。

### Never

- 不使用 CDN。
- 不在 template 中堆疊大量 inline Ajax。
- 不將 MVC 與 API route 混在同一 controller。
- 不讓 Repository 依賴 Controller 或 Flask Response。
- 不讓 Service render template。
- 不儲存明文密碼。
- 不宣稱系統可正式判定長照資格。
- 不提交 secrets 或真實敏感個資。

## 15. Implementation Plan

### Phase 1: Foundation

建立 Flask application factory、設定檔、extensions、MVC / API Blueprint 註冊、health API、base layout 與本機 vendor 載入。

Verification:

```powershell
python run.py
pytest -v
```

### Phase 2: Home and Auth

建立科技感 Hero 首頁、Banner Logo / 系統名稱、登入 / 註冊頁、AuthService、UserRepository 與 session-based authentication。

Verification:

```powershell
pytest -v tests/test_auth_service.py tests/test_mvc_pages.py
```

### Phase 3: Chat MVP

建立 GPT 風格聊天頁、Vue chat app、`/api/chat`、ChatService、LongTermCareConsultationService、聊天紀錄 repository 與文字輸入流程。

Verification:

```powershell
pytest -v tests/test_chat_service.py
```

### Phase 4: Voice and History

加入 Web Speech API 語音輸入、支援 fallback、個人聊天紀錄頁與 session detail API。

Verification:

```powershell
pytest -v
```

### Phase 5: Admin

建立管理者頁面、DashboardService、admin API、後台儀表板與資料查詢。

Verification:

```powershell
pytest -v tests/test_admin_api.py
```

### Phase 6: Knowledge Source Hardening

建立長照知識來源資料管理、回答版本標示、免責提醒與回答品質檢查。

Verification:

```powershell
pytest -v
```

## 16. Implementation Tasks

- [ ] Task: 建立 Flask 專案基礎架構
  - Acceptance: `create_app()` 可建立 Flask app，MVC / API Blueprint 可註冊。
  - Verify: `pytest -v tests/test_health_api.py`
  - Files: `app/__init__.py`, `app/config.py`, `app/extensions.py`, `run.py`

- [ ] Task: 建立 base layout 與本機 vendor 資源載入
  - Acceptance: template 使用 `url_for` 載入 Bootstrap、Vue、axios、SweetAlert2 與 site.css。
  - Verify: 開啟首頁確認無 CDN 請求。
  - Files: `app/templates/layouts/base.html`, `app/static/css/site.css`, `app/static/vendor/`

- [ ] Task: 建立 Hero 首頁
  - Acceptance: 首頁含 Logo、系統名稱、主標題、副標、CTA、次要入口與長照科技感動態圖形。
  - Verify: `pytest -v tests/test_mvc_pages.py`
  - Files: `app/controllers/mvc/home_controller.py`, `app/templates/home/index.html`, `app/static/js/pages/home.js`, `app/static/css/site.css`

- [ ] Task: 建立註冊與登入流程
  - Acceptance: 使用者可註冊、登入、登出；密碼 hash 儲存；session 生效。
  - Verify: `pytest -v tests/test_auth_service.py`
  - Files: `app/controllers/mvc/auth_controller.py`, `app/controllers/api/auth_api_controller.py`, `app/services/auth_service.py`, `app/repositories/user_repository.py`

- [ ] Task: 建立聊天 API 與服務
  - Acceptance: 登入使用者可呼叫 `/api/chat`，訊息會保存並取得含免責提醒的回覆。
  - Verify: `pytest -v tests/test_chat_service.py`
  - Files: `app/controllers/api/chat_api_controller.py`, `app/services/chat_service.py`, `app/services/long_term_care_consultation_service.py`, `app/repositories/chat_session_repository.py`, `app/repositories/chat_message_repository.py`

- [ ] Task: 建立 GPT 風格聊天頁
  - Acceptance: 聊天頁可顯示訊息串、輸入訊息、loading 與錯誤提示。
  - Verify: 手動開啟聊天頁並送出測試訊息。
  - Files: `app/controllers/mvc/chat_controller.py`, `app/templates/chat/index.html`, `app/static/js/pages/chat.js`, `app/static/css/site.css`

- [ ] Task: 加入語音輸入
  - Acceptance: 支援 Web Speech API 的瀏覽器可語音轉文字，不支援時文字輸入正常。
  - Verify: 手動測試支援與不支援路徑。
  - Files: `app/static/js/pages/chat.js`, `app/templates/chat/index.html`

- [ ] Task: 建立個人資料與聊天紀錄
  - Acceptance: 使用者可查看個人資料與自己的聊天歷史。
  - Verify: `pytest -v`
  - Files: `app/controllers/api/profile_api_controller.py`, `app/services/profile_service.py`, `app/repositories/profile_repository.py`, `app/templates/chat/history.html`

- [ ] Task: 建立後台儀表板
  - Acceptance: 管理者可查看諮詢量、使用者數、常見分類、語音比例與近期紀錄。
  - Verify: `pytest -v tests/test_admin_api.py`
  - Files: `app/controllers/mvc/admin_controller.py`, `app/controllers/api/admin_api_controller.py`, `app/services/dashboard_service.py`, `app/templates/admin/dashboard.html`, `app/static/js/pages/admin_dashboard.js`

- [ ] Task: 建立後台資料查詢
  - Acceptance: 管理者可依日期、使用者、關鍵字與分類查詢聊天紀錄。
  - Verify: `pytest -v tests/test_admin_api.py`
  - Files: `app/templates/admin/records.html`, `app/static/js/pages/admin_records.js`, `app/controllers/api/admin_api_controller.py`

## 17. Acceptance Criteria

### User Acceptance

- 使用者進入首頁後能立即辨識這是 MyCare 長照智能諮詢系統。
- 使用者可註冊並登入。
- 使用者可進入聊天頁，以文字輸入提問並收到回覆。
- 支援的瀏覽器可使用語音輸入。
- 使用者可查看自己的聊天紀錄。

### Admin Acceptance

- 管理者可登入後台。
- 管理者可查看儀表板統計。
- 管理者可查詢聊天紀錄。
- 管理者可檢視使用者摘要與單筆對話詳情。

### Engineering Acceptance

- 所有 API 回應符合統一 JSON 格式。
- MVC 與 API Controller 分離。
- Controller 不直接處理商業邏輯。
- Service 不依賴 Flask request 或 template。
- Repository 不依賴 Controller。
- 專案不引用 CDN。
- `pytest` 通過。

## 18. Out of Scope

- 不做正式長照資格核定。
- 不做完整案件管理流程。
- 不做跨機關資料串接。
- 不做原生手機 App。
- 不做語音朗讀回覆。
- 不在第一版承諾外部 LLM API。
- 不建立正式醫療、法律或行政判定功能。

## 19. Open Questions

- 第一版聊天回覆要使用 mock responder、FAQ responder，還是直接串接外部 LLM API？
- 使用者個人資訊欄位是否需要增加身分證字號、生日或其他敏感資料？若需要，需先定義資安與遮罩策略。
- 後台管理者是否需要角色分級，例如系統管理者、客服人員、資料檢視者？
- 長照政策官方資料來源由誰維護？更新頻率為何？
- 儀表板圖表是否允許新增本機圖表套件，或需以 Bootstrap / CSS / Vue 原生實作？
- 是否需要匯出 CSV / Excel？若需要，應列入第二階段規格。
