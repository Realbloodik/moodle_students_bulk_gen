import config.settings as cfg
import requests


def _send_request(function, params):
    payload = {
        "wstoken": cfg.MOODLE_API_TOKEN,
        "wsfunction": function,
        "moodlewsrestformat": "json",
        **params
    }

    response = requests.post(
        cfg.MOODLE_REST_URL, data=payload, timeout=cfg.request_timeout)
    response.raise_for_status()

    return response.json()


def call_function(function, params):
    while True:
        try:
            result = _send_request(function, params)
            # Moodle reports its errors as a normal response with these fields
            if not isinstance(result, dict) or "exception" not in result:
                return result
            error = f"{result.get('message')} ({result.get('errorcode')})"
        except (requests.RequestException, ValueError) as e:
            result = {}
            error = e

        # Moodle does not accept this email, so there is no such user
        if (
            function == "core_user_get_users_by_field"
            and result.get("errorcode") == "invalidparameter"
        ):
            return []

        print(f"ERROR - Moodle API, {function}: {error}")
        input("Press Enter to try again or Ctrl+C to stop the program: ")


def check_if_user_exists(email):
    params = {"field": "email", "values[0]": email}
    # Some databases are case-sensitive
    if email != email.lower():
        params["values[1]"] = email.lower()

    users = call_function("core_user_get_users_by_field", params)
    if users:
        # Moodle hides the username if the token has not enough permissions
        return users[0].get("username", "unknown")

    return None


def check_if_cohort_exists(cohort):
    result = call_function(
        "core_cohort_search_cohorts",
        {
            "query": cohort,
            "context[contextid]": 1,
            # No limit, by default Moodle returns only the first 25 cohorts
            "limitnum": 0,
        }
    )

    # Moodle also finds partial matches, so compare the names exactly
    return any(
        cohort in (found.get("name"), found.get("idnumber"))
        for found in result["cohorts"]
    )


def check_api_access():
    # Test requests to find problems with the token before the work begins
    check_if_user_exists("test@example.com")
    check_if_cohort_exists("test")
