# MyCare 技術架構文件

## 1. 文件目的

本文件整理 MyCare 專案的目前系統架構、分層職責、前後端互動、資料模型、API 邊界、安全機制與測試策略。內容以目前程式碼為準，並搭配 Mermaid 圖形說明，作為後續功能擴充、維護與交接的技術依據。

MyCare 是以 Flask 與 SQLite 建立的長照 3.0 政策諮詢網站，提供帳號管理、長照政策問答、對話紀錄、引用來源、個人資料匯出、回饋紀錄與管理後台。

## 2. 技術棧

| 類別 | 技術 |
|---|---|
| 後端語言 | Python |
| Web Framework | Flask 3.1.3 |
| ORM | Flask-SQLAlchemy 3.1.1 |
| CSRF | Flask-WTF 1.3.0 |
| 資料庫 | SQLite，預設位於 `instance/mycare.db` |
| 測試 | pytest、pytest-cov |
| 前端 UI | Bootstrap 5.3.8 |
| 前端狀態 | Vue 3.5.38，全域 production build |
| Ajax | axios 1.17.0 |
| Dialog / Alert | SweetAlert2 11.26.25 |
| AI 回答來源 | 本機規則式 fallback 或 Ollama `/api/chat` |

## 3. 系統總覽

```mermaid
flowchart LR
    User["使用者瀏覽器"] --> Flask["Flask App"]
    Flask --> MVC["Public MVC Controller"]
    Flask --> API["JSON API Controllers"]
    MVC --> Templates["Jinja2 Templates"]
    Templates --> Static["本機靜態資源<br/>Bootstrap / Vue / axios / SweetAlert2"]
    API --> Services["Service 層"]
    Services --> Repositories["Repository 層"]
    Repositories --> DB[("SQLite<br/>instance/mycare.db")]
    Services --> ChatProvider{"CHAT_PROVIDER"}
    ChatProvider --> Local["local fallback<br/>規則式回答"]
    ChatProvider --> Ollama["Ollama API<br/>/api/chat"]
```

系統採用 Flask application factory pattern，由 `app.create_app()` 建立應用程式、載入設定、初始化 extension、註冊 Blueprint、設定安全標頭、註冊 CLI 命令與錯誤處理。

目前前端不使用 CDN，第三方瀏覽器資源集中在 `app/static/vendor/`，並由 Jinja2 `url_for('static', filename='...')` 載入。

## 4. 目錄架構

```mermaid
flowchart TD
    Root["MyCare-main/"] --> Run["run.py"]
    Root --> App["app/"]
    Root --> Tests["tests/"]
    Root --> Docs["README.md<br/>Operation.md<br/>Tech.md"]
    App --> Init["__init__.py<br/>application factory"]
    App --> Config["config.py"]
    App --> Extensions["extensions.py"]
    App --> Models["models/entities.py"]
    App --> Repos["repositories/"]
    App --> Services["services/"]
    App --> Controllers["controllers/public_controller.py"]
    App --> APIs["api/"]
    App --> Templates["templates/"]
    App --> Static["static/"]
    Static --> CSS["css/"]
    Static --> JS["js/"]
    Static --> Vendor["vendor/"]
```

主要檔案職責如下：

| 路徑 | 職責 |
|---|---|
| `run.py` | 載入 `.env`、建立 Flask app、啟動開發伺服器 |
| `app/__init__.py` | application factory、Blueprint 註冊、CLI、健康檢查、安全標頭 |
| `app/config.py` | development、testing、production 設定 |
| `app/extensions.py` | SQLAlchemy 與 CSRF extension |
| `app/models/entities.py` | SQLAlchemy domain entity |
| `app/controllers/public_controller.py` | HTML 頁面路由與登入狀態載入 |
| `app/api/*_api_controller.py` | JSON REST API controller |
| `app/services/*.py` | 驗證、商業流程、聊天回答與序列化 |
| `app/repositories/*.py` | 資料存取封裝 |
| `app/templates/` | Jinja2 layout 與頁面 |
| `app/static/` | CSS、JavaScript、圖片與本機 vendor 套件 |
| `tests/integration/` | app factory、頁面、核心流程、安全與管理功能測試 |

## 5. 後端分層架構

```mermaid
flowchart TB
    Browser["Browser"] --> MVC["MVC Controller<br/>app/controllers/public_controller.py"]
    Browser --> API["API Controller<br/>app/api/*"]
    MVC --> Template["Jinja2 Template"]
    API --> Response["success_response / error_response"]
    API --> Service["Service<br/>AuthService / ChatService / Knowledge seed"]
    Service --> Repo["Repository<br/>User / Conversation / Knowledge"]
    Repo --> ORM["SQLAlchemy Session"]
    ORM --> DB[("SQLite")]
    API -.部分管理與互動 API 直接查詢.-> ORM
```

### 5.1 Controller 層

Controller 負責 HTTP request / response 邊界。

MVC controller 位於 `app/controllers/public_controller.py`，負責渲染：

| 頁面 | 路由 |
|---|---|
| 首頁 | `/` |
| 關於 | `/about` |
| 隱私權 | `/privacy` |
| 服務條款 | `/terms` |
| 登入 | `/login` |
| 註冊 | `/register` |
| 忘記密碼 | `/forgot-password` |
| 對話 | `/chat`、`/chat/<conversation_id>` |
| 個人資料 | `/profile` |
| 管理後台 | `/admin`、`/admin/knowledge`、`/admin/conversations`、`/admin/audit-logs` |

API controller 位於 `app/api/`，負責 JSON API、HTTP status code、request payload 解析與 response 格式。

### 5.2 Service 層

Service 負責商業規則與流程：

| Service | 職責 |
|---|---|
| `AuthService` | 註冊、登入驗證、修改密碼、使用者序列化 |
| `ChatService` | 問答流程、長照範圍判斷、緊急問題判斷、知識引用、Ollama 或本機 fallback |
| `seed_default_knowledge` | 初始化官方長照知識資料 |

### 5.3 Repository 層

Repository 封裝資料存取：

| Repository | 職責 |
|---|---|
| `UserRepository` | 使用者查詢、建立與儲存 |
| `ConversationRepository` | 對話查詢、訊息建立、引用建立、提交交易 |
| `KnowledgeRepository` | 目前有效知識版本查詢、主題查詢、儲存 |

目前 `admin_api_controller.py` 與 `engagement_api_controller.py` 有部分直接使用 `db.session` 查詢與寫入，屬於現況實作。若後續擴大管理功能，建議逐步抽出 Admin / Engagement 專用 Service 與 Repository，以維持分層一致性。

## 6. Application Factory 與啟動流程

```mermaid
sequenceDiagram
    participant CLI as run.py
    participant Factory as create_app()
    participant Config as CONFIGS
    participant Ext as db/csrf
    participant BP as Blueprints
    participant DB as SQLite

    CLI->>CLI: load_local_env()
    CLI->>Factory: create_app()
    Factory->>Config: load config by FLASK_CONFIG
    Factory->>Ext: db.init_app(app), csrf.init_app(app)
    Factory->>BP: register API and public blueprints
    Factory->>Factory: add /health and security headers
    Factory->>DB: db.create_all()
    Factory->>DB: seed_default_knowledge()
    CLI->>Factory: app.run()
```

環境設定由 `FLASK_CONFIG` 決定，預設為 `development`。production 模式下若 `SECRET_KEY` 仍為開發預設值，會直接中止啟動。

## 7. 前端架構

```mermaid
flowchart LR
    Template["Jinja2 Page"] --> Base["layouts/base.html"]
    Base --> Vendor["本機 vendor assets"]
    Base --> SharedHTTP["js/shared/http.js"]
    Template --> PageJS["js/pages/*.js"]
    PageJS --> Vue["Vue app"]
    Vue --> Axios["window.http<br/>axios instance"]
    Axios --> API["/api/v1/*"]
    Vue --> Swal["SweetAlert2"]
```

前端以 Jinja2 載入初始頁面，再由 Vue 接管互動區塊。API 呼叫集中使用 `window.http`，其 baseURL 為 `/api/v1`，並自動帶入 CSRF token。

本機第三方資源：

| 套件 | 路徑 |
|---|---|
| Bootstrap CSS | `app/static/vendor/bootstrap/css/bootstrap.min.css` |
| Bootstrap JS | `app/static/vendor/bootstrap/js/bootstrap.bundle.min.js` |
| Vue | `app/static/vendor/vue/vue.global.prod.js` |
| axios | `app/static/vendor/axios/axios.min.js` |
| SweetAlert2 CSS | `app/static/vendor/sweetalert2/sweetalert2.min.css` |
| SweetAlert2 JS | `app/static/vendor/sweetalert2/sweetalert2.all.min.js` |

## 8. API 架構

API 回應格式由 `app/api/responses.py` 統一處理：

```json
{
  "success": true,
  "data": {},
  "message": "操作訊息"
}
```

錯誤回應：

```json
{
  "success": false,
  "data": null,
  "message": "錯誤訊息",
  "errors": {}
}
```

### 8.1 API 群組

```mermaid
flowchart TD
    API["/api/v1"] --> Auth["/auth<br/>register/login/logout/session"]
    API --> Profile["/profile<br/>get/update/password/export"]
    API --> Conversations["/conversations<br/>CRUD + messages"]
    API --> Admin["/admin<br/>dashboard/knowledge"]
    API --> Engagement["/messages/:id/feedback<br/>/navigation-events"]
    Root["/health"] --> Health["健康檢查"]
```

| Controller | Prefix | 主要功能 |
|---|---|---|
| `auth_api_controller.py` | `/api/v1/auth` | 註冊、登入、登出、session 狀態 |
| `profile_api_controller.py` | `/api/v1/profile` | 個人資料、修改密碼、資料匯出 |
| `conversation_api_controller.py` | `/api/v1/conversations` | 對話列表、建立、查詢、改名、刪除、送出訊息 |
| `engagement_api_controller.py` | `/api/v1` | 訊息回饋、導流事件 |
| `admin_api_controller.py` | `/api/v1/admin` | 儀表板、明細、知識庫查詢與維護 |
| `app/__init__.py` | `/health` | 健康檢查 |

### 8.2 驗證與授權

```mermaid
flowchart LR
    Request["API Request"] --> Decorator{"Decorator"}
    Decorator --> Login["login_required"]
    Login --> Session["session['user_id']"]
    Session --> UserRepo["UserRepository.get_by_id"]
    UserRepo --> Active{"active user?"}
    Active -- no --> Unauthorized["401 error_response"]
    Active -- yes --> Role{"roles_required?"}
    Role -- no --> Handler["API handler"]
    Role -- yes --> Allowed{"role allowed?"}
    Allowed -- no --> Forbidden["403 error_response"]
    Allowed -- yes --> Handler
```

登入狀態以 Flask session 儲存 `user_id`。一般 API 透過 `login_required` 驗證 active user；管理 API 透過 `roles_required("content_admin", "system_admin")` 驗證角色。

## 9. 主要使用者流程

### 9.1 註冊與登入

```mermaid
sequenceDiagram
    participant Browser
    participant AuthAPI as Auth API
    participant AuthService
    participant UserRepo
    participant DB

    Browser->>AuthAPI: POST /api/v1/auth/register
    AuthAPI->>AuthService: register(payload)
    AuthService->>AuthService: validate email/password/displayName
    AuthService->>UserRepo: get_by_email(email)
    UserRepo->>DB: SELECT user
    AuthService->>UserRepo: create(user)
    UserRepo->>DB: INSERT user with password_hash
    AuthAPI-->>Browser: 201 success_response(user)

    Browser->>AuthAPI: POST /api/v1/auth/login
    AuthAPI->>AuthService: authenticate(payload)
    AuthService->>UserRepo: get_by_email(email)
    UserRepo->>DB: SELECT user
    AuthService->>AuthService: check password hash
    AuthAPI->>AuthAPI: session["user_id"] = user.id
    AuthAPI-->>Browser: 200 success_response(user)
```

### 9.2 對話問答

```mermaid
sequenceDiagram
    participant Browser
    participant API as Conversation API
    participant Chat as ChatService
    participant ConvRepo as ConversationRepository
    participant KnowRepo as KnowledgeRepository
    participant DB
    participant Ollama

    Browser->>API: POST /api/v1/conversations/:id/messages
    API->>Chat: answer(user_id, conversation_id, content)
    Chat->>ConvRepo: get_for_user(conversation_id, user_id)
    ConvRepo->>DB: SELECT conversation
    Chat->>ConvRepo: add_message(role=user)
    Chat->>Chat: emergency/scope/review checks
    Chat->>KnowRepo: list_current()
    KnowRepo->>DB: SELECT published effective knowledge versions
    Chat->>Chat: select relevant versions
    alt CHAT_PROVIDER = local or no knowledge
        Chat->>Chat: local deterministic answer
    else CHAT_PROVIDER = ollama
        Chat->>Ollama: POST /api/chat
        Ollama-->>Chat: assistant content
    end
    Chat->>ConvRepo: add_message(role=assistant)
    Chat->>ConvRepo: add citations
    Chat->>ConvRepo: commit()
    API-->>Browser: 201 assistantMessage
```

ChatService 的回答流程包含：

1. 空訊息驗證。
2. 取得使用者自己的對話。
3. 寫入 user message。
4. 判斷是否為緊急情境。
5. 判斷是否屬於長照政策範圍。
6. 從有效知識版本中挑選引用來源。
7. 依設定使用本機 fallback 或 Ollama。
8. 清理 assistant output。
9. 寫入 assistant message、citation、conversation 狀態。

## 10. 資料模型

```mermaid
erDiagram
    USER ||--o{ CONVERSATION : owns
    CONVERSATION ||--o{ MESSAGE : contains
    MESSAGE ||--o{ MESSAGE_CITATION : cites
    KNOWLEDGE_VERSION ||--o{ MESSAGE_CITATION : referenced_by
    TOPIC ||--o{ KNOWLEDGE_ARTICLE : groups
    KNOWLEDGE_ARTICLE ||--o{ KNOWLEDGE_VERSION : versions
    USER ||--o{ FEEDBACK : creates
    MESSAGE ||--o{ FEEDBACK : receives
    USER ||--o{ NAVIGATION_EVENT : triggers
    CONVERSATION ||--o{ NAVIGATION_EVENT : related_to
    USER ||--o{ AUDIT_LOG : actor

    USER {
        int id PK
        string email
        string password_hash
        string display_name
        string phone
        string role
        string status
        datetime deleted_at
    }
    CONVERSATION {
        int id PK
        int user_id FK
        string title
        int primary_topic_id FK
        string response_status
        datetime deleted_at
    }
    MESSAGE {
        int id PK
        int conversation_id FK
        string role
        text content
        string status
        string model_name
        datetime created_at
    }
    TOPIC {
        int id PK
        string name
        string slug
        boolean is_active
    }
    KNOWLEDGE_ARTICLE {
        int id PK
        int topic_id FK
        string title
        string status
    }
    KNOWLEDGE_VERSION {
        int id PK
        int article_id FK
        int version_number
        text content
        string source_name
        string source_url
        string issuing_authority
        date effective_from
        date effective_to
    }
    MESSAGE_CITATION {
        int id PK
        int message_id FK
        int knowledge_version_id FK
        string source_url
        string source_title
    }
    FEEDBACK {
        int id PK
        int message_id FK
        int user_id FK
        string rating
        string reason
    }
    NAVIGATION_EVENT {
        int id PK
        int user_id FK
        int conversation_id FK
        string channel
        string target
    }
    AUDIT_LOG {
        int id PK
        int actor_user_id FK
        string action
        string resource_type
        string resource_id
        text metadata_json
    }
```

核心資料關係：

| Entity | 說明 |
|---|---|
| `User` | 使用者帳號、角色、狀態與密碼雜湊 |
| `Conversation` | 使用者的長照諮詢對話，可軟刪除 |
| `Message` | 對話中的 user / assistant 訊息 |
| `MessageCitation` | assistant 訊息引用的知識版本來源 |
| `Topic` | 知識主題分類 |
| `KnowledgeArticle` | 知識文章，具有 draft / published / archived 狀態 |
| `KnowledgeVersion` | 知識版本與來源、有效期間 |
| `Feedback` | 使用者對回答的回饋 |
| `NavigationEvent` | 使用者點擊電話、官方連結、地方中心等導流事件 |
| `AuditLog` | 管理者操作紀錄 |

## 11. 知識庫與引用架構

```mermaid
flowchart TD
    Seed["seed_default_knowledge()"] --> Topic["Topic"]
    Seed --> Article["KnowledgeArticle"]
    Seed --> Version["KnowledgeVersion"]
    UserQuestion["使用者問題"] --> Select["ChatService._select_versions"]
    Version --> Select
    Select --> Answer["回答生成"]
    Answer --> Citation["MessageCitation"]
    Citation --> Source["source_title / source_url"]
```

知識庫以文章與版本分離：

1. `KnowledgeArticle` 表示文章本身與發布狀態。
2. `KnowledgeVersion` 保存內容、來源名稱、來源網址、主管機關與有效期間。
3. `KnowledgeRepository.list_current()` 只回傳目前有效且文章狀態為 `published` 的版本。
4. ChatService 在回答後為 assistant message 建立 citation，讓前端可顯示引用來源。

## 12. 安全架構

```mermaid
flowchart TD
    Browser["Browser"] --> Session["Flask Session"]
    Browser --> CSRF["CSRF Token<br/>meta + X-CSRFToken"]
    Request["Request"] --> Headers["after_request Security Headers"]
    Headers --> CSP["Content-Security-Policy"]
    Headers --> XCTO["X-Content-Type-Options: nosniff"]
    Headers --> XFO["X-Frame-Options: DENY"]
    Headers --> Referrer["Referrer-Policy"]
    Password["Password"] --> Hash["Werkzeug password hash"]
    Role["Role"] --> RBAC["roles_required"]
```

已實作的安全機制：

| 機制 | 說明 |
|---|---|
| CSRF | Flask-WTF CSRFProtect，前端 axios 帶 `X-CSRFToken` |
| Session Cookie | HTTPOnly、SameSite=Lax；production 啟用 Secure |
| Password Hash | 使用 Werkzeug `generate_password_hash` / `check_password_hash` |
| RBAC | 管理 API 限制 `content_admin`、`system_admin` |
| CSP | 預設僅允許 self，部分 Vue in-DOM template 頁面暫允許 `unsafe-eval` |
| Clickjacking 防護 | `X-Frame-Options: DENY` 與 `frame-ancestors 'none'` |
| Content sniffing 防護 | `X-Content-Type-Options: nosniff` |
| Payload 限制 | `MAX_CONTENT_LENGTH = 1MB` |

注意：目前因使用無 build step 的 Vue global distribution 並在 DOM 中編譯 template，特定頁面 CSP 會允許 `unsafe-eval`。若未來改成 runtime-only Vue 與預編譯 template，可移除此例外。

## 13. 設定架構

```mermaid
classDiagram
    class BaseConfig {
        SECRET_KEY
        SQLALCHEMY_DATABASE_URI
        SESSION_COOKIE_HTTPONLY
        SESSION_COOKIE_SAMESITE
        SESSION_COOKIE_SECURE
        MAX_CONTENT_LENGTH
        CHAT_PROVIDER
        OLLAMA_BASE_URL
        OLLAMA_MODEL
        CHAT_CONTEXT_MESSAGE_LIMIT
        CHAT_MAX_KNOWLEDGE_ITEMS
    }
    class DevelopmentConfig {
        DEBUG = True
    }
    class TestingConfig {
        TESTING = True
        SQLALCHEMY_DATABASE_URI = sqlite:///:memory:
        WTF_CSRF_ENABLED = False
        CHAT_PROVIDER = local
    }
    class ProductionConfig {
        DEBUG = False
        SESSION_COOKIE_SECURE = True
    }
    BaseConfig <|-- DevelopmentConfig
    BaseConfig <|-- TestingConfig
    BaseConfig <|-- ProductionConfig
```

重要環境變數：

| 變數 | 說明 |
|---|---|
| `FLASK_CONFIG` | `development`、`testing`、`production` |
| `SECRET_KEY` | Flask session 與 CSRF 祕密金鑰 |
| `DATABASE_URL` | SQLAlchemy database URI |
| `CHAT_PROVIDER` | `local` 或 `ollama` |
| `OLLAMA_BASE_URL` | Ollama 服務位置 |
| `OLLAMA_MODEL` | Ollama 模型名稱 |
| `OLLAMA_TIMEOUT_SECONDS` | Ollama request timeout |
| `CHAT_TEMPERATURE` | LLM temperature |
| `CHAT_TOP_P` | LLM top_p |
| `CHAT_CONTEXT_MESSAGE_LIMIT` | 對話上下文訊息數限制 |
| `CHAT_MAX_KNOWLEDGE_ITEMS` | 單次回答最多引用知識版本數 |

## 14. CLI 與資料初始化

```mermaid
flowchart LR
    FlaskCLI["flask --app run.py"] --> InitDB["init-db"]
    FlaskCLI --> CreateAdmin["create-admin email"]
    InitDB --> CreateAll["db.create_all()"]
    CreateAll --> Seed["seed_default_knowledge()"]
    CreateAdmin --> UserRepo["UserRepository"]
    UserRepo --> AdminRole["role = system_admin"]
```

可用 CLI：

| Command | 功能 |
|---|---|
| `flask --app run.py init-db` | 建立資料表並載入預設知識 |
| `flask --app run.py create-admin admin@example.com` | 建立或升級管理員帳號 |

非測試模式啟動時，application factory 也會自動執行 `db.create_all()` 與 `seed_default_knowledge()`。

## 15. 測試架構

```mermaid
flowchart TD
    Tests["tests/"] --> Conftest["conftest.py"]
    Tests --> Integration["integration/"]
    Integration --> Factory["test_app_factory.py"]
    Integration --> Pages["test_pages.py"]
    Integration --> Core["test_core_flows.py"]
    Integration --> Security["test_security_and_admin.py"]
    Integration --> AdminKnowledge["test_admin_knowledge_management.py"]
    Integration --> Errors["test_error_handlers.py"]
    Conftest --> TestConfig["TestingConfig<br/>in-memory SQLite<br/>CSRF disabled<br/>CHAT_PROVIDER local"]
```

建議執行：

```powershell
.\.venv\Scripts\python.exe -m pytest
.\.venv\Scripts\python.exe -m pytest --cov=app --cov-report=term-missing
.\.venv\Scripts\python.exe -m compileall app tests
```

測試重點：

| 測試類型 | 驗證內容 |
|---|---|
| Application factory | app 建立、設定、Blueprint、健康檢查 |
| Page tests | 頁面 status code、登入導向、管理權限 |
| Core flows | 註冊、登入、對話、問答、引用 |
| Security / Admin | 權限、防護標頭、管理端行為 |
| Error handlers | 404、500 等錯誤頁面與格式 |
| Admin knowledge | 知識庫新增、更新、版本與稽核 |

## 16. 後續架構建議

1. 將 `admin_api_controller.py` 中直接使用 `db.session` 的管理邏輯逐步抽出 `AdminService`、`KnowledgeAdminService` 或對應 Repository。
2. 將 `engagement_api_controller.py` 的 feedback 與 navigation event 寫入抽出 Service，方便加入驗證、節流與分析邏輯。
3. 若前端互動持續增加，可導入 build pipeline，改用 Vue runtime-only 與預編譯 template，以移除 CSP `unsafe-eval`。
4. 若改用正式雲端 LLM，應在 `ChatService` 現有 provider 邊界後方新增 adapter，並補上資料處理政策、timeout、重試、審計與測試替身。
5. 若資料量成長，建議導入 migration 工具，例如 Alembic / Flask-Migrate，避免只依賴 `db.create_all()`。
6. 若進入 production，建議將 SQLite 評估替換為 PostgreSQL，並補上備份、migration、連線池與監控策略。
