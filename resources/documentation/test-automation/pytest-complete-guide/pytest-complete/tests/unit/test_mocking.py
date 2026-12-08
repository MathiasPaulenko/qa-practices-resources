import pytest
from src.user_service import UserService


def test_get_user_with_mock(mocker):
    mock_response = {"id": 1, "name": "Jane Doe", "email": "jane@qapractices.test"}
    mocker.patch.object(UserService, "get_user", return_value=mock_response)

    user = UserService().get_user(1)
    assert user["name"] == "Jane Doe"
    assert user["email"] == "jane@qapractices.test"


def test_health_api_down(mocker):
    mock_get = mocker.patch("src.user_service.requests.get")
    mock_get.side_effect = ConnectionError("API unreachable")

    with pytest.raises(ConnectionError):
        UserService().health()


def test_health_retry(mocker):
    mock_get = mocker.patch("src.user_service.requests.get")
    unavailable = mocker.Mock(status_code=503)
    unavailable.json.return_value = {"status": "down"}
    unavailable.raise_for_status.return_value = None

    available = mocker.Mock(status_code=200)
    available.json.return_value = {"status": "ok"}
    available.raise_for_status.return_value = None

    mock_get.side_effect = [unavailable, available]

    status = UserService().health()
    assert status == "ok"
    assert mock_get.call_count == 2
