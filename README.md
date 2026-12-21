# SoulSync

**See how your week felt without scrolling through chat history.** SoulSync combines a wellbeing chat companion with a daily record of mood, sleep, small wins and personal notes. Select any logged day in the weekly view to revisit it.

![A sample week in SoulSync. Thursday shows a good mood, 7.5 hours of sleep, movement, connection and a note about walking with a friend after an exam.](screenshots/weekly-check-in.png)

*Illustration with fictional entries. The weekly view lets you compare your own observations. It cannot tell you what caused a change in mood.*

## Try SoulSync in a minute

1. Choose **Try the interactive demo** and open **Daily check-in**.
2. Pick a mood, enter hours of sleep, select a small win and save the check-in.
3. In **Weekly progress**, select an earlier day and return to today. Your saved notes and habits give each mood some context.
4. Open **Companion** and try “I feel stressed about exams.” Follow up with “What can I do tonight?” Choose **Just listen** when you want space to talk without suggestions.

[Dashboard](screenshots/dashboard.png) · [Companion](screenshots/companion.png) · [Mobile view](screenshots/mobile.png)

## What the app does

| Feature | What you can do |
| --- | --- |
| Daily check-ins | Record a mood, sleep duration, small wins and an optional note. Update a day without creating duplicate entries. |
| Weekly progress | Revisit individual days, count check-ins and follow your streak. |
| Companion | Type or dictate a message, share how you feel and ask for practical suggestions. The conversation engine uses recent messages and optional preferences. |
| Text insights | Paste text or upload a plain-text file with consent. Explore a fictional feed separately from your own indicator. |
| Data controls | Clear conversations or remove saved wellbeing entries from Settings. |

## Public demo and local accounts

| | Render demo | Local app |
| --- | --- | --- |
| Access | Anyone with the link can start an isolated guest session. | Sign up, sign in or try a sample account. |
| Storage | Temporary server memory. Sign-out clears the session. Sessions expire after an hour of inactivity or a service restart. | SQLite by default, or MongoDB when configured. |
| Email | Disabled. No real email address or password is required. | Single-use reset links through a local test outbox or configured SMTP. |
| Suitable data | Fictional examples only. | Use test data while evaluating the project. |

## Run locally

Install Python 3.12 and clone this repository. The bundled React build lets you launch the app without installing Node.js. The first setup downloads Python dependencies.

**Windows** — double-click `START_WINDOWS.bat` in the project folder, or run it from PowerShell.

```powershell
.\START_WINDOWS.bat
```

**macOS and Linux**

```bash
bash start.sh
```

Open [localhost:5000](http://localhost:5000). Keep the terminal open while using the app. Press Ctrl+C to stop it.

<details>
<summary>Manual setup, MongoDB and email configuration</summary>

Create a virtual environment with `python -m venv .venv`. Activate it with `.\.venv\Scripts\Activate.ps1` on Windows or `source .venv/bin/activate` on macOS or Linux. Then run the following commands from the project root.

```bash
python -m pip install -r backend/requirements.txt
python start.py
```

To configure optional services, copy `backend/.env.example` to `backend/.env`. Keep the copy private.

- **MongoDB** — set `MONGO_URI` and optionally `MONGO_DB`. Without a URI the local app uses SQLite.
- **Password recovery** — in local demo mode, use **Forgot password** and open the most recent link in `backend/data/outbox.txt`. Links expire after 30 minutes and work once. Keep this file private.
- **SMTP** — set the host, port, username, password and sender fields in the example configuration. Set `APP_URL` to the origin where users open the app.

</details>

## How it works

React renders the interface and Chart.js draws the charts. Flask serves both the compiled frontend and the API. The Python engine uses NLTK tokenization, phrase matching and recent conversation history to select replies. It runs without an external language-model key.

| Path | Purpose |
| --- | --- |
| `frontend/src/` | React views and styles |
| `frontend/dist/` | Compiled UI served by Flask |
| `backend/app.py` | Authentication, chat, check-ins, text analysis and API routes |
| `backend/companion.py` | Emotion rules, context and response selection |
| `backend/store.py` | Guest sessions, SQLite and MongoDB storage |
| `tests/` | Automated API and conversation tests |
| `render.yaml` and `wsgi.py` | Render Blueprint and Gunicorn entry point |

### Development and testing

For frontend changes, use Node.js 24. Start Flask from the repository root with `python -m backend.app`. In a second terminal run the following commands.

```bash
cd frontend
npm ci
npm run dev
```

Run `npm run build` inside `frontend` after edits and commit the updated `dist` files. The deployment serves that build.

With the Python environment active, run the tests from the repository root.

```bash
python -m pip install pytest
python -m pytest tests -q
```

See the [Render deployment guide](DEPLOY.md) for setup, configuration and troubleshooting.

## Privacy and limitations

The hosted demo processes entries on the server. Text analysis retains summaries instead of the uploaded text. Saved chat messages and daily notes remain available for the lifetime of their session or account. Voice input requires browser support and may use a browser provider’s speech service.

SoulSync is a wellbeing prototype. Rule-based replies can misread tone, mixed emotions or distress. The dashboard indicator is a heuristic, not a clinical assessment. SoulSync cannot diagnose conditions, predict a crisis or contact emergency services.
