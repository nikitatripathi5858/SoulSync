"""Start the built React/Flask app. No JavaScript build required for the release ZIP."""
import os, sys, threading, webbrowser
from pathlib import Path
os.chdir(Path(__file__).resolve().parent)
from backend.app import create_app
port=int(os.environ.get("PORT","5000"))
url=f"http://localhost:{port}"
print(f"\nSoulSync is starting: {url}\nPress Ctrl+C to stop.\n")
if "--no-browser" not in sys.argv:
    threading.Timer(1.5,lambda:webbrowser.open(url)).start()
create_app().run(host="127.0.0.1",port=port,debug=False)
