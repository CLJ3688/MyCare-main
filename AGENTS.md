# AGENTS.md

## 專案目標

建立 Python Flask 網站基礎架構，採用清楚分層設計，讓後續功能能依照 Repository、Service、MVC Controller 與 Web API Controller 職責擴充。

前端 UI 採用離線模組架構，所有第三方前端資源必須放在專案內，不得使用 CDN。網站視覺風格以 Hero 風格為主，首頁第一視窗需呈現明確主題、主要行動入口與響應式版面。

## 技術棧

### 後端

- 語言：Python
- Web Framework：Flask
- 架構模式：Repository / Service / Controller 分層
- View Rendering：Flask Jinja2 Templates
- Web API：JSON REST API

### 前端

- UI Framework：Bootstrap 5.3
- RWD：Bootstrap Grid、Utilities 與自訂 CSS
- MVVM：Vue 3.0 JavaScript
- Ajax：axios
- Dialog / Alert：SweetAlert2
- 資源載入：離線本機模組，不得引用 CDN

## 建議目錄結構

```text
workspace/
  AGENTS.md
  app/
    __init__.py
    config.py
    extensions.py
    models/
      __init__.py
    repositories/
      __init__.py
      base_repository.py
    services/
      __init__.py
    controllers/
      __init__.py
      mvc/
        __init__.py
        home_controller.py
      api/
        __init__.py
        health_api_controller.py
    templates/
      layouts/
        base.html
      home/
        index.html
    static/
      css/
        site.css
      js/
        app.js
        pages/
      vendor/
        bootstrap/
        vue/
        axios/
        sweetalert2/
      images/
  tests/
  requirements.txt
  run.py
```

## 後端分層規格

### Repository 層

Repository 負責資料存取與資料查詢封裝。

- 不處理畫面邏輯。
- 不處理 HTTP request / response。
- 不直接回傳 Flask Response。
- 可封裝 ORM、SQL、檔案或外部資料來源。
- 對 Service 層提供明確方法，例如 `find_by_id`、`list_active`、`create`、`update`。

### Service 層

Service 負責商業邏輯、流程控制與交易邊界。

- 可呼叫一個或多個 Repository。
- 負責資料驗證、商業規則、狀態轉換與錯誤處理。
- 不直接處理 HTML template。
- 不直接依賴 Flask request，必要資料由 Controller 傳入。
- 回傳應以 Python dict、DTO、model 或 domain result 為主。

### MVC Controller 層

MVC Controller 負責網站頁面路由與 Jinja2 template rendering。

- 放置於 `app/controllers/mvc/`。
- 回傳 HTML 頁面。
- 可呼叫 Service 取得畫面需要的資料。
- 不直接呼叫 Repository，除非是非常簡單且經確認的例外。
- 頁面互動邏輯應交由前端 Vue / axios 處理。

### Web API Controller 層

Web API Controller 負責 JSON API。

- 放置於 `app/controllers/api/`。
- URL 建議以 `/api/` 開頭。
- 回傳 JSON，不回傳 HTML template。
- 負責 HTTP status code、request payload 解析與 response 格式。
- 商業邏輯必須委派給 Service。
- API 回應格式建議一致：

```json
{
  "success": true,
  "data": {},
  "message": ""
}
```

錯誤回應建議：

```json
{
  "success": false,
  "data": null,
  "message": "錯誤訊息"
}
```

## Flask Blueprints 規格

- MVC Controller 使用獨立 Blueprint，例如 `home_bp`。
- API Controller 使用獨立 Blueprint，例如 `health_api_bp`。
- Blueprint 註冊集中於 `app/__init__.py` 或專用 route registry。
- MVC 與 API 路由不可混放於同一 controller 檔案。

範例命名：

```text
app/controllers/mvc/home_controller.py
app/controllers/api/health_api_controller.py
```

## 前端離線模組規格

所有前端第三方套件必須放置於 `app/static/vendor/`。

禁止使用：

```html
<script src="https://..."></script>
<link href="https://..." rel="stylesheet">
```

建議放置位置：

```text
app/static/vendor/bootstrap/css/bootstrap.min.css
app/static/vendor/bootstrap/js/bootstrap.bundle.min.js
app/static/vendor/vue/vue.global.prod.js
app/static/vendor/axios/axios.min.js
app/static/vendor/sweetalert2/sweetalert2.min.js
app/static/vendor/sweetalert2/sweetalert2.min.css
```

Jinja2 template 中必須使用 `url_for('static', filename='...')` 載入本機靜態資源。

## UI 與 Hero 風格規格

網站首頁與主要入口頁採用 Hero 風格。

Hero 區塊應包含：

- 明確主標題。
- 簡短副標。
- 主要 CTA 按鈕。
- 次要操作入口。
- 可視覺化呈現產品、服務、系統狀態或主題圖片。
- 在手機、平板與桌機尺寸皆需保持良好閱讀性。

設計原則：

- 使用 Bootstrap 5.3 RWD Grid。
- 首屏內容需清楚，不應只有空泛裝飾。
- Hero 圖像可使用本機圖片、CSS 背景或專案產生的靜態素材。
- 不使用 CDN 圖片作為必要資產。
- 避免文字與按鈕在小螢幕重疊。
- 保持 CTA 區域易點擊且間距充足。

## Vue 3 MVVM 規格

Vue 用於頁面互動與狀態管理。

- 每個頁面可建立獨立 Vue app。
- 頁面 JavaScript 建議放於 `app/static/js/pages/`。
- Vue 狀態集中於 `data` 或 Composition API。
- DOM 操作優先透過 Vue binding，不直接操作 DOM。
- 與後端溝通統一透過 axios。

頁面初始化範例：

```javascript
const app = Vue.createApp({
  data() {
    return {
      loading: false,
      items: []
    };
  },
  methods: {
    async loadItems() {
      this.loading = true;
      try {
        const response = await axios.get('/api/items');
        this.items = response.data.data || [];
      } catch (error) {
        Swal.fire('讀取失敗', '請稍後再試', 'error');
      } finally {
        this.loading = false;
      }
    }
  },
  mounted() {
    this.loadItems();
  }
});

app.mount('#app');
```

## axios 與 SweetAlert2 規格

axios 用於 Ajax request。

- API base path 建議集中設定。
- 需處理 loading 狀態。
- 需處理 HTTP error 與後端 `success: false` 的業務錯誤。
- 不在 template 中直接撰寫大量 inline Ajax 程式碼。

SweetAlert2 用於：

- 成功提示。
- 錯誤提示。
- 刪除或危險操作確認。
- 表單送出後的回饋。

## 基礎開發規範

- Controller 命名需清楚區分 MVC 與 API。
- Service 不應依賴 template 或 Flask response。
- Repository 不應依賴 Controller。
- 前端第三方檔案應固定版本並存放於專案。
- 新增功能時需同步考慮 RWD。
- JavaScript 應依頁面或功能拆分，不集中堆疊在 template。
- CSS 應放於 `app/static/css/site.css` 或按模組拆分。
- 環境設定集中於 `app/config.py`。
- Flask app 建議採用 application factory pattern。

## 測試建議

- Repository：測試資料查詢與資料轉換。
- Service：測試商業規則與錯誤流程。
- MVC Controller：測試頁面 status code 與 template render。
- Web API Controller：測試 JSON 格式、HTTP status code 與錯誤回應。

建議工具：

```text
pytest
Flask test client
```

## 開發優先順序

1. 建立 Flask application factory。
2. 建立 MVC / API Blueprint 註冊機制。
3. 建立 base layout 與本機 vendor 靜態資源載入。
4. 建立 Hero 風格首頁。
5. 建立 health check API。
6. 建立 Repository / Service 範例模組。
7. 補上基礎測試。

