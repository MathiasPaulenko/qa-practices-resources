# JWT Token Expiration Test Cases

Companion lab for [JWT Token Expiration Test Cases](https://qapractices.com/test-cases/jwt-token-expiration-test-cases/).

This fixture is a deterministic Flask application. It issues HS256 JWTs with fixed issuer, audience, TTL and clock-skew settings so the expiration tests can assert exact HTTP behavior instead of depending on an external identity provider.

## What it covers

- access-token expiration at and after `exp`
- `nbf` boundary behavior with a 30-second leeway
- refresh-token rotation and single-use replay detection
- concurrent refresh requests
- expired and unknown refresh tokens
- logout revocation before natural expiration
- five-second retirement grace for rotated access tokens
- in-flight requests that start before expiration and finish after it
- immediate retry behavior when a successful refresh response is lost

## Requirements

- Python 3.11+
- Flask 3.x
- PyJWT 2.x
- pytest 8.3+

Install dependencies:

```bash
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

Run the executable cases:

```bash
pytest tests/ -q
```

The test names map directly to the `TC-JWT-EXP-*` cases in the article. Run the app manually with `python app.py` if you want to inspect responses with curl or an API client; the pytest suite uses Flask's test client and does not need a running server.

## Contract used by the tests

| Item | Value |
|---|---|
| Login | `POST /oauth/token` |
| Refresh | `POST /oauth/refresh` |
| Logout | `POST /logout` |
| Protected API | `GET /api/profile` |
| Slow protected API | `GET /api/slow-report` |
| Access-token TTL | 900 seconds |
| Refresh-token TTL | 3600 seconds |
| Accepted clock skew | 30 seconds |
| Rotation race window | 0.5 seconds |
| Retired access-token grace | 5 seconds |

The lab uses HS256 only because it is a compact local fixture. Pinning one expected algorithm is the important behavior here; asymmetric-key confusion attacks belong to the separate JWT authentication resource.
