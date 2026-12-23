import os

import requests

BASE_URL = os.environ.get("BASE_URL", "https://auth.staging.local")

response = requests.get(f"{BASE_URL}/login")

assert response.headers.get("X-Frame-Options") in ["DENY", "SAMEORIGIN"]
assert "no-store" in response.headers.get("Cache-Control", "")
assert response.headers.get("X-Content-Type-Options") == "nosniff"
