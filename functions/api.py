import config.settings as cfg
import requests


def api_status_check(session, api_url, api_name):
    try:
        response = session.get(api_url, timeout=cfg.request_timeout)
        if response.status_code in [200, 400, 401, 403]:
            print(f"{api_name} API status: OK")
        else:
            print(f"{api_name} API status: DOWN")
            print("Try again later or check the network connection.")
            exit(1)
    except requests.RequestException as e:
        print(f"ERROR while checking {api_name} API status:", e)
        exit(1)
