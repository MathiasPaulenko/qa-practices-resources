import unittest

from api.app import create_app


class LoginApiTest(unittest.TestCase):
    def setUp(self):
        self.client = create_app().test_client()

    def create_user(self):
        return self.client.post(
            "/api/v1/test-users",
            json={"email": "qa@qapractices.com", "password": "ValidPass!2026"},
        )

    def test_health_endpoint_reports_ok(self):
        response = self.client.get("/api/v1/health")

        self.assertEqual(response.status_code, 200)
        self.assertEqual(response.get_json(), {"status": "ok"})

    def test_user_creation_is_idempotent_at_the_test_boundary(self):
        first = self.create_user()
        duplicate = self.create_user()

        self.assertEqual(first.status_code, 201)
        self.assertEqual(duplicate.status_code, 409)
        self.assertEqual(duplicate.get_json()["error"], "user-exists")

    def test_valid_user_can_log_in_and_read_dashboard(self):
        self.create_user()
        login = self.client.post(
            "/api/v1/auth/login",
            json={"email": "qa@qapractices.com", "password": "ValidPass!2026"},
        )

        self.assertEqual(login.status_code, 200)
        token = login.get_json()["token"]

        dashboard = self.client.get(
            "/api/v1/dashboard",
            headers={"Authorization": f"Bearer {token}"},
        )

        self.assertEqual(dashboard.status_code, 200)
        self.assertEqual(dashboard.get_json()["message"], "Welcome to QA Practices")

    def test_wrong_password_is_rejected(self):
        self.create_user()
        response = self.client.post(
            "/api/v1/auth/login",
            json={"email": "qa@qapractices.com", "password": "wrong"},
        )

        self.assertEqual(response.status_code, 401)
        self.assertEqual(response.get_json()["error"], "invalid-credentials")

    def test_dashboard_requires_a_valid_token(self):
        missing = self.client.get("/api/v1/dashboard")
        invalid = self.client.get(
            "/api/v1/dashboard",
            headers={"Authorization": "Bearer invalid"},
        )

        self.assertEqual(missing.status_code, 401)
        self.assertEqual(invalid.status_code, 401)


if __name__ == "__main__":
    unittest.main()
