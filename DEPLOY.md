# SoulSync on Render

This package contains a prebuilt React frontend and a Python Flask backend served by Gunicorn. Both run on one URL. The included Render Blueprint targets a free web service for a temporary demo. No MongoDB, SMTP, payment upgrade or AI key is needed by the app.

## Publish from this repository

1. Sign in at https://dashboard.render.com. Choose **New → Blueprint**, connect GitHub and select the SoulSync repository. Limit repository access to SoulSync when prompted.
2. Use the main branch and the root file `render.yaml`. Review the service settings and check that the plan is **Free** before applying.
3. Once the service is live, open its HTTPS URL in a private browser window. Check that `/api/health` reports `"showcase":true` and `"status":"API running"`.
4. Start a guest session, save a fictional check-in, send a chat message and sign out. Open the URL before a presentation because a free service can take time to wake up.

## What the judges will see

- Temporary isolated guest sessions with sample check-ins. The demo supports typed chat, daily tracking, charts, preferences and consented text analysis. Use fictional content only. Anyone who knows the web address can open their own demo session.
- Sign-out removes the session. Guest data stays in this worker's memory until sign-out, restart or cleanup after one hour of inactivity. Cleanup happens on the next session access. Up to 64 concurrent temporary sessions, 31 saved dates and 60 chat messages per guest. Refreshing an active session retains the data if the same worker is running.
- The hosted showcase disables real signup, account login and password-reset and email endpoints. Local mode still includes the original account features. Do not set DEMO_MODE=true on the hosted service, expose a local development server or upload secrets.
- The app reads the URL from Render and gets a generated signing secret from the Blueprint. For a custom domain, set APP_URL to your HTTPS origin without a path. Use one worker and one instance for the in-memory demo.
- For frontend changes, rebuild from frontend with npm ci and npm run build using Node 24, then commit the updated dist folder. The Blueprint serves that checked-in build.

## Troubleshooting

- Missing Blueprint file means the files are one folder too deep or the wrong branch was selected. Move the project contents to the root or change the Blueprint path and service root directory together.
- If the page appears without assets, ensure frontend/dist/assets was committed. If the demo gives an origin error, remove a stale APP_URL or set it to your exact public HTTPS origin.
- For account-based work, use a separate staging deployment with SOULSYNC_MODE=accounts, DEMO_MODE=false, a private MONGO_URI and SECRET_KEY in the host's settings. This is a development path only. Review security, retention and reliability before handling real user data. Mailing requires a compatible provider. Render Free blocks SMTP ports 25, 465 and 587. Keep email features off on this plan.
- To take the demo offline, suspend the service in Render. To remove the project, delete the service and Blueprint in Render. Removing a GitHub repository alone is not a shutdown mechanism.

References: [Render Blueprints](https://render.com/docs/infrastructure-as-code), [Flask hosting](https://render.com/docs/deploy-flask), [Free plan limits](https://render.com/docs/free).
