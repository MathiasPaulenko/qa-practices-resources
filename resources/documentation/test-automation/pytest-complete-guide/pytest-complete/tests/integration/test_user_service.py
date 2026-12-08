import pytest
from src.user_service import UserService


@pytest.mark.integration
class TestUserServiceIntegration:
    def test_health_against_staging_host(self):
        service = UserService(base_url="https://staging.qapractices.com")
        with pytest.raises(Exception):
            service.health()
