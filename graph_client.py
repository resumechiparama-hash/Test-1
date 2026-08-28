import os
import atexit
from datetime import datetime, timedelta, timezone
import msal
import requests
from dotenv import load_dotenv

load_dotenv()

CLIENT_ID = os.environ["CLIENT_ID"]
TENANT_ID = os.environ.get("TENANT_ID", "common")
AUTHORITY = f"https://login.microsoftonline.com/{TENANT_ID}"
SCOPES = ["Mail.ReadWrite", "Mail.Send", "Calendars.Read", "User.Read"]
CACHE_PATH = "token_cache.bin"
GRAPH_ROOT = "https://graph.microsoft.com/v1.0"


def _load_cache():
    cache = msal.SerializableTokenCache()
    if os.path.exists(CACHE_PATH):
        cache.deserialize(open(CACHE_PATH, "r").read())
    atexit.register(lambda: open(CACHE_PATH, "w").write(cache.serialize()) if cache.has_state_changed else None)
    return cache


def _app():
    return msal.PublicClientApplication(CLIENT_ID, authority=AUTHORITY, token_cache=_load_cache())


def get_access_token():
    app = _app()
    accounts = app.get_accounts()
    if not accounts:
        raise RuntimeError("No signed-in account found. Run `python auth_login.py` first.")
    result = app.acquire_token_silent(SCOPES, account=accounts[0])
    if not result:
        raise RuntimeError("Session expired. Run `python auth_login.py` again.")
    if "access_token" not in result:
        raise RuntimeError(f"Auth failed: {result.get('error_description')}")
    return result["access_token"]


def _headers():
    return {"Authorization": f"Bearer {get_access_token()}", "Content-Type": "application/json"}


def _raise_for_status(resp):
    if not resp.ok:
        raise RuntimeError(f"Graph API error {resp.status_code}: {resp.text}")


def list_messages(folder="inbox", search=None, unread_only=False, top=25):
    params = {"$top": top, "$orderby": "receivedDateTime desc",
              "$select": "id,subject,from,receivedDateTime,isRead,flag,bodyPreview"}
    filters = []
    if unread_only:
        filters.append("isRead eq false")
    if filters:
        params["$filter"] = " and ".join(filters)
    if search:
        params["$search"] = f'"{search}"'
        params.pop("$orderby", None)
        params.pop("$filter", None)
    resp = requests.get(f"{GRAPH_ROOT}/me/mailFolders/{folder}/messages", headers=_headers(), params=params)
    _raise_for_status(resp)
    return resp.json().get("value", [])


def get_message(message_id):
    resp = requests.get(f"{GRAPH_ROOT}/me/messages/{message_id}", headers=_headers())
    _raise_for_status(resp)
    return resp.json()


def mark_read(message_id, is_read=True):
    resp = requests.patch(f"{GRAPH_ROOT}/me/messages/{message_id}", headers=_headers(),
                           json={"isRead": is_read})
    _raise_for_status(resp)


def flag_message(message_id, flagged=True):
    status = "flagged" if flagged else "notFlagged"
    resp = requests.patch(f"{GRAPH_ROOT}/me/messages/{message_id}", headers=_headers(),
                           json={"flag": {"flagStatus": status}})
    _raise_for_status(resp)


def delete_message(message_id):
    resp = requests.delete(f"{GRAPH_ROOT}/me/messages/{message_id}", headers=_headers())
    _raise_for_status(resp)


def move_message(message_id, destination_folder="archive"):
    resp = requests.post(f"{GRAPH_ROOT}/me/messages/{message_id}/move", headers=_headers(),
                          json={"destinationId": destination_folder})
    _raise_for_status(resp)


def reply_message(message_id, comment):
    resp = requests.post(f"{GRAPH_ROOT}/me/messages/{message_id}/reply", headers=_headers(),
                          json={"comment": comment})
    _raise_for_status(resp)


def list_events(days_ahead=7):
    now = datetime.now(timezone.utc)
    params = {
        "startDateTime": now.isoformat(),
        "endDateTime": (now + timedelta(days=days_ahead)).isoformat(),
        "$select": "subject,start,end,location,organizer,isAllDay,webLink",
        "$orderby": "start/dateTime",
        "$top": 50,
    }
    headers = _headers()
    headers["Prefer"] = 'outlook.timezone="UTC"'
    resp = requests.get(f"{GRAPH_ROOT}/me/calendarView", headers=headers, params=params)
    _raise_for_status(resp)
    return resp.json().get("value", [])


def send_mail(to, subject, body):
    payload = {
        "message": {
            "subject": subject,
            "body": {"contentType": "Text", "content": body},
            "toRecipients": [{"emailAddress": {"address": to}}],
        }
    }
    resp = requests.post(f"{GRAPH_ROOT}/me/sendMail", headers=_headers(), json=payload)
    _raise_for_status(resp)
