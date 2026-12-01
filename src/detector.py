import httpx
from src.models import Site


def evaluate_response(response: httpx.Response, site: Site) -> bool:
    """
    Analyzes an HTTP response against a Site's detection rules
    to determine if the username exists.
    """
    if site.check_type == "status":
        return response.status_code == 200

    if site.check_type == "message":
        if response.status_code != 200:
            return False

        body = response.text

        if site.found_keyword and site.found_keyword in body:
            return True

        if site.missing_keyword and site.missing_keyword not in body:
            return True

        return False

    return False