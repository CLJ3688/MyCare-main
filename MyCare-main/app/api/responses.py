from flask import jsonify


def success_response(data=None, message="操作成功", status=200):
    return (
        jsonify({"success": True, "data": data, "message": message}),
        status,
    )


def error_response(message, status, errors=None):
    payload = {"success": False, "data": None, "message": message}
    if errors:
        payload["errors"] = errors
    return jsonify(payload), status

