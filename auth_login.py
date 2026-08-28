"""One-time (or renew-when-expired) sign-in. Run: python auth_login.py"""
import os
import msal
from dotenv import load_dotenv

load_dotenv()

CLIENT_ID = os.environ["CLIENT_ID"]
TENANT_ID = os.environ.get("TENANT_ID", "common")
AUTHORITY = f"https://login.microsoftonline.com/{TENANT_ID}"
SCOPES = ["Mail.ReadWrite", "Mail.Send", "Calendars.Read", "User.Read"]
CACHE_PATH = "token_cache.bin"


def main():
    cache = msal.SerializableTokenCache()
    if os.path.exists(CACHE_PATH):
        cache.deserialize(open(CACHE_PATH, "r").read())

    app = msal.PublicClientApplication(CLIENT_ID, authority=AUTHORITY, token_cache=cache)

    flow = app.initiate_device_flow(scopes=SCOPES)
    if "user_code" not in flow:
        raise RuntimeError(f"Failed to start device flow: {flow}")

    print(flow["message"])
    result = app.acquire_token_by_device_flow(flow)

    if "access_token" in result:
        open(CACHE_PATH, "w").write(cache.serialize())
        print("Signed in successfully. Token cached in token_cache.bin.")
    else:
        print(f"Sign-in failed: {result.get('error_description')}")


if __name__ == "__main__":
    main()
