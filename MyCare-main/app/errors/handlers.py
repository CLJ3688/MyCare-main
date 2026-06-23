import logging

from flask import render_template, request
from flask_wtf.csrf import CSRFError
from werkzeug.exceptions import HTTPException

from app.api.responses import error_response


logger = logging.getLogger(__name__)


def register_error_handlers(app):
    @app.errorhandler(CSRFError)
    def handle_csrf_error(error):
        return error_response("表單驗證已失效，請重新整理頁面後再試。", 400)

    @app.errorhandler(HTTPException)
    def handle_http_error(error):
        messages = {
            404: ("找不到指定資源", "找不到頁面"),
            405: ("不支援此操作方法", "不支援此操作方法"),
        }
        api_message, page_message = messages.get(
            error.code, ("請求處理失敗", "請求處理失敗")
        )
        if request.path.startswith("/api/"):
            return error_response(api_message, error.code)
        return (
            render_template(
                "errors/error.html",
                status_code=error.code,
                title=page_message,
                message=api_message,
            ),
            error.code,
        )

    @app.errorhandler(Exception)
    def handle_unexpected_error(error):
        logger.exception("Unhandled application error")
        if request.path.startswith("/api/"):
            return error_response("系統暫時無法處理請求", 500)
        return (
            render_template(
                "errors/error.html",
                status_code=500,
                title="系統發生錯誤",
                message="請稍後再試。",
            ),
            500,
        )
