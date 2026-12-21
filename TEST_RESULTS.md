# Deployment checks

17 tests passed locally, including the hosted guest mode. A local HTTPS Gunicorn run in Chromium covered guest entry, chat, check-in, settings and sign-out. Render publication and remote services require an authorized account.

## Prior local release checks

- React production build succeeded. All 16 automated Flask and NLP tests passed.
- Chromium desktop check passed for the page title, login screen, demo account, dashboard, chat title and contextual reply about exam stress.
- Mobile viewport check passed for dashboard width, sidebar brand spacing, settings and a password-reset request. The local outbox contained the SoulSync email subject.
- The screenshots in this release were captured using a sample account.
- Live MongoDB, actual SMTP delivery, the Windows launcher and microphone transcription were not tested in this Linux build environment.
