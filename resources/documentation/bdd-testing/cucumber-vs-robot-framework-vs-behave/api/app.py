import hashlib
import os

from flask import Flask, jsonify, request


def create_app() -> Flask:
    app = Flask(__name__)
    users = {}
    tokens = {}

    def error_response(message: str, status: int):
        return jsonify({"error": message}), status

    def issue_token(email: str) -> str:
        digest = hashlib.sha256(email.encode("utf-8")).hexdigest()[:16]
        token = f"qap-token-{digest}"
        tokens[token] = email
        return token

    @app.get("/api/v1/health")
    def health():
        return jsonify({"status": "ok"})

    @app.post("/api/v1/test-users")
    def create_test_user():
        payload = request.get_json(silent=True) or {}
        email = payload.get("email")
        password = payload.get("password")
        if not email or not password:
            return error_response("email-and-password-required", 400)
        if email in users:
            return error_response("user-exists", 409)
        users[email] = password
        return jsonify({"email": email, "created": True}), 201

    @app.post("/api/v1/auth/login")
    def login():
        payload = request.get_json(silent=True) or {}
        email = payload.get("email")
        password = payload.get("password")
        if users.get(email) != password:
            return error_response("invalid-credentials", 401)
        token = issue_token(email)
        return jsonify({"token": token, "tokenType": "Bearer", "expiresIn": 3600})

    @app.get("/api/v1/dashboard")
    def dashboard():
        authorization = request.headers.get("Authorization", "")
        token = authorization.removeprefix("Bearer ")
        email = tokens.get(token)
        if not email:
            return error_response("missing-or-invalid-token", 401)
        return jsonify({"message": "Welcome to QA Practices", "user": {"email": email}})

    return app


app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("QA_API_PORT", "8080"))
    app.run(host="127.0.0.1", port=port)
