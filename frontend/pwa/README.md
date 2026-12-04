# Smart Comrade PWA

This React and Vite app implements the browser side of Smart Comrade. The
canonical product separation in `../Smart_Comrade_Smart.pdf` assigns day to
day student collaboration to the native app, while the PWA provides controlled
assessment execution, formal evaluation, project showcase, external engagement,
and administration. Students may open an assessment in the PWA; the PWA is the
assessment execution environment. Native Flutter/Dart application code does
not belong in this React project.

## Run locally

```sh
npm install
npm run dev
```

The Vite development server forwards `/api` to `http://127.0.0.1:8000`. Set
`VITE_PROXY_TARGET` in a local `.env` file to point at another backend.

For a production build:

```sh
npm run build
```

Set `VITE_API_URL` to the HTTPS API origin at production build time. The app
rejects a non-HTTPS API origin in production. If the PWA and API share an
origin, leave `VITE_API_URL` empty. Set `VITE_TURNSTILE_SITE_KEY` to the
Cloudflare Turnstile site key; configure the matching secret and
`CAPTCHA_PROVIDER=turnstile` on the backend. The backend requests CAPTCHA only
after repeated failed logins.

## Protected browser areas

- `/app` contains role-aware assessment, teaching, and external engagement
  workspaces. Assessment routes require a signed-in student, lecturer, or
  administrator.
- `/admin` requires an authenticated administrator. Regional administrators
  are redirected to `/admin/regional`, with approval queues at
  `/admin/regional/approvals`. The backend limits regional rollout status and
  club approvals to the user's assigned jurisdiction; unit proposals are
  limited to the signed-in approver's queue.
- Login tokens are kept in browser session storage and cleared when a session
  expires or the user signs out. API authorization is enforced by the backend
  as well as the browser route guards.

## Visual system

The browser app uses the shared teal brand (`#0F766E`, dark teal `#115E59`,
accent `#2DD4BF`) and the semantic background, text, border, and status tokens
defined in `src/index.css`. Keep new pages on these tokens so public, external,
and regional admin surfaces stay consistent.
