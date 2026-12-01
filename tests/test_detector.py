import httpx
from src.models import Site
from src.detector import evaluate_response


def test_status_check_found():
    site = Site(name="Example", url="https://example.com/{username}", check_type="status")
    response = httpx.Response(200)
    assert evaluate_response(response, site) is True


def test_status_check_not_found():
    site = Site(name="Example", url="https://example.com/{username}", check_type="status")
    response = httpx.Response(404)
    assert evaluate_response(response, site) is False


def test_message_check_missing_keyword_absent():
    site = Site(
        name="Forum",
        url="https://forum.example.com/{username}",
        check_type="message",
        missing_keyword="User does not exist",
    )
    response = httpx.Response(200, text="<html>Welcome to Alice's profile!</html>")
    assert evaluate_response(response, site) is True


def test_message_check_missing_keyword_present():
    site = Site(
        name="Forum",
        url="https://forum.example.com/{username}",
        check_type="message",
        missing_keyword="User does not exist",
    )
    response = httpx.Response(200, text="<html>Error: User does not exist</html>")
    assert evaluate_response(response, site) is False


def test_message_check_found_keyword():
    site = Site(
        name="Social",
        url="https://social.example.com/{username}",
        check_type="message",
        found_keyword="Joined in",
    )
    response = httpx.Response(200, text="<html>Profile: Joined in 2024</html>")
    assert evaluate_response(response, site) is True