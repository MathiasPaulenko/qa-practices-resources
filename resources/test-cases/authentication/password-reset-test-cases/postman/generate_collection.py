"""Generate the executable Postman collection for the local reset mock."""

from __future__ import annotations

import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
OUT = ROOT / "postman" / "password-reset-test-cases.postman_collection.json"


def event(lines: list[str]) -> dict:
    return {"listen": "test", "script": {"type": "text/javascript", "exec": lines}}


def json_body(payload: dict) -> dict:
    return {"mode": "raw", "raw": json.dumps(payload), "options": {"raw": {"language": "json"}}}


def url(path: str, query: list[dict[str, str]] | None = None) -> dict:
    value = {
        "raw": "{{base_url}}" + path,
        "host": ["{{base_url}}"],
        "path": [part for part in path.split("/") if part],
    }
    if query:
        value["query"] = query
        value["raw"] += "?" + "&".join(f"{row['key']}={row['value']}" for row in query)
    return value


def request(
    name: str,
    method: str,
    path: str,
    body: dict | None = None,
    tests: list[str] | None = None,
    headers: list[dict[str, str]] | None = None,
    query: list[dict[str, str]] | None = None,
) -> dict:
    item = {
        "name": name,
        "request": {
            "method": method,
            "header": list(headers or []),
            "url": url(path, query),
        },
        "response": [],
    }
    if body is not None:
        item["request"]["body"] = json_body(body)
        item["request"]["header"].append({"key": "Content-Type", "value": "application/json"})
    if tests:
        item["event"] = [event(tests)]
    return item


items = [
    request(
        "00 Reset mock state",
        "POST",
        "/test/reset",
        tests=[
            "pm.test('mock state reset returns 200', function () {",
            "  pm.response.to.have.status(200);",
            "});",
        ],
    ),
    request(
        "01 Request reset — registered email",
        "POST",
        "/auth/reset-request",
        body={"email": "{{test_email}}"},
        tests=[
            "pm.test('registered email receives the generic 200 response', function () {",
            "  pm.response.to.have.status(200);",
            "  pm.expect(pm.response.json().message).to.eql('If an account exists, a reset link has been sent.');",
            "});",
        ],
    ),
    request(
        "02 Request reset — unknown email",
        "POST",
        "/auth/reset-request",
        body={"email": "{{unknown_email}}"},
        tests=[
            "pm.test('unknown email exposes the same status and body', function () {",
            "  pm.response.to.have.status(200);",
            "  pm.expect(pm.response.json().message).to.eql('If an account exists, a reset link has been sent.');",
            "});",
        ],
    ),
    request(
        "03 Request reset — invalid email format",
        "POST",
        "/auth/reset-request",
        body={"email": "not-an-email"},
        tests=[
            "pm.test('malformed email is rejected before token creation', function () {",
            "  pm.response.to.have.status(400);",
            "  pm.expect(pm.response.json().error).to.eql('invalid_email');",
            "});",
        ],
    ),
    request(
        "04 Read mailbox — capture newest reset token",
        "GET",
        "/test/mailbox",
        query=[{"key": "email", "value": "{{test_email}}"}],
        tests=[
            "pm.test('mailbox contains a password reset message', function () {",
            "  pm.response.to.have.status(200);",
            "  const rows = pm.response.json().messages.filter(function (row) { return row.kind === 'password_reset'; });",
            "  pm.expect(rows.length).to.be.above(0);",
            "  const latest = rows[rows.length - 1];",
            "  pm.collectionVariables.set('reset_token', latest.token);",
            "  pm.collectionVariables.set('reset_link', latest.link);",
            "  pm.expect(latest.link).to.match(/^https:\\/\\/auth\\.qapractices\\.test\\/reset\\?token=/);",
            "  pm.expect(latest.body).to.include('15 minutes');",
            "});",
        ],
    ),
    request(
        "05 Confirm reset — valid token",
        "POST",
        "/auth/reset-confirm",
        body={"token": "{{reset_token}}", "email": "{{test_email}}", "newPassword": "{{new_password}}"},
        tests=[
            "pm.test('valid token completes the reset without auto-login', function () {",
            "  pm.response.to.have.status(200);",
            "  pm.expect(pm.response.json().status).to.eql('success');",
            "  pm.expect(pm.response.headers.has('Set-Cookie')).to.be.false;",
            "});",
        ],
    ),
    request(
        "06 Confirm reset — replay consumed token",
        "POST",
        "/auth/reset-confirm",
        body={"token": "{{reset_token}}", "email": "{{test_email}}", "newPassword": "SecondSecurePass789#"},
        tests=[
            "pm.test('consumed token replay is rejected', function () {",
            "  pm.response.to.have.status(400);",
            "  pm.expect(pm.response.json().error).to.eql('invalid_token');",
            "});",
        ],
    ),
    request(
        "07 Login — old password rejected",
        "POST",
        "/auth/login",
        body={"email": "{{test_email}}", "password": "{{old_password}}"},
        tests=[
            "pm.test('old password no longer signs in', function () {",
            "  pm.response.to.have.status(401);",
            "});",
        ],
    ),
    request(
        "08 Login — new password accepted",
        "POST",
        "/auth/login",
        body={"email": "{{test_email}}", "password": "{{new_password}}"},
        tests=[
            "pm.test('new password signs in and issues an API token', function () {",
            "  pm.response.to.have.status(200);",
            "  pm.expect(pm.response.json().api_token).to.be.a('string');",
            "});",
        ],
    ),
    request(
        "09 Request reset — hostile Host and forwarded host",
        "POST",
        "/auth/reset-request",
        body={"email": "{{test_email}}"},
        headers=[
            {"key": "Host", "value": "attacker-controlled.invalid"},
            {"key": "X-Forwarded-Host", "value": "attacker-controlled.invalid"},
        ],
        tests=[
            "pm.test('hostile host request still receives generic 200', function () {",
            "  pm.response.to.have.status(200);",
            "  pm.expect(pm.response.json().message).to.eql('If an account exists, a reset link has been sent.');",
            "});",
        ],
    ),
    request(
        "10 Read mailbox — hostile host did not poison link",
        "GET",
        "/test/mailbox",
        query=[{"key": "email", "value": "{{test_email}}"}],
        tests=[
            "pm.test('newest reset link still uses the canonical origin', function () {",
            "  const rows = pm.response.json().messages.filter(function (row) { return row.kind === 'password_reset'; });",
            "  const latest = rows[rows.length - 1];",
            "  pm.expect(latest.link).to.match(/^https:\\/\\/auth\\.qapractices\\.test\\/reset\\?token=/);",
            "  pm.expect(latest.link).to.not.include('attacker-controlled.invalid');",
            "});",
        ],
    ),
    request(
        "11 Audit log — lifecycle without raw secrets",
        "GET",
        "/test/audit",
        tests=[
            "pm.test('audit records lifecycle events without raw token or password', function () {",
            "  const events = pm.response.json().events;",
            "  const names = events.map(function (event) { return event.event; });",
            "  ['reset_request', 'reset_email_queued', 'reset_confirm_success', 'password_change_notice_queued'].forEach(function (name) {",
            "    pm.expect(names).to.include(name);",
            "  });",
            "  const serialized = JSON.stringify(events);",
            "  pm.expect(serialized).to.not.include(pm.collectionVariables.get('reset_token'));",
            "  pm.expect(serialized).to.not.include(pm.collectionVariables.get('new_password'));",
            "  pm.expect(serialized).to.not.include(pm.collectionVariables.get('test_email'));",
            "});",
        ],
    ),
]

collection = {
    "info": {
        "_postman_id": "7b455f8e-1f75-4a1c-a441-9f930d0f1a71",
        "name": "Password Reset Test Cases — executable contract",
        "description": "Runnable contract collection for the local secure mock in tests/mock_reset_server.py. Start the mock with `python tests/mock_reset_server.py`, then run this collection with Postman or Newman.",
        "schema": "https://schema.getpostman.com/json/collection/v2.1.0/collection.json",
    },
    "item": items,
    "variable": [
        {"key": "base_url", "value": "http://127.0.0.1:8766", "type": "string"},
        {"key": "test_email", "value": "qa-tester@qapractices.test", "type": "string"},
        {"key": "unknown_email", "value": "unknown@qapractices.test", "type": "string"},
        {"key": "old_password", "value": "OldPass123!", "type": "string"},
        {"key": "new_password", "value": "NewSecurePass456@", "type": "string"},
        {"key": "reset_token", "value": "", "type": "string"},
        {"key": "reset_link", "value": "", "type": "string"},
    ],
}

OUT.write_text(json.dumps(collection, indent=2) + "\n", encoding="utf-8")
print(f"wrote {OUT} ({OUT.stat().st_size} bytes)")
