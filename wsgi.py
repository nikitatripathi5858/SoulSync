"""WSGI entry for one Gunicorn worker behind a TLS reverse proxy."""
import os
from backend.app import create_app

mode = os.getenv("SOULSYNC_MODE", "showcase")
if mode not in ("showcase", "accounts"):
    raise RuntimeError("SOULSYNC_MODE must be showcase or accounts")
if not os.getenv("SECRET_KEY") or len(os.environ["SECRET_KEY"]) < 32:
    raise RuntimeError("Configure a random SECRET_KEY with at least 32 characters")
if mode == "accounts" and not os.getenv("MONGO_URI"):
    raise RuntimeError("Accounts require persistent storage. Set MONGO_URI.")
origin = (os.getenv("APP_URL") or os.getenv("RENDER_EXTERNAL_URL") or "").rstrip("/")
if not origin.startswith("https://") or "/" in origin[8:]:
    raise RuntimeError("Set APP_URL to your public HTTPS origin")
os.environ["APP_URL"] = origin
app = create_app({"DEMO_MODE":False, "SHOWCASE":mode == "showcase",
                  "SESSION_COOKIE_SECURE":True, "SESSION_COOKIE_NAME":"__Host-soulsync",
                  "SESSION_COOKIE_PATH":"/"})
