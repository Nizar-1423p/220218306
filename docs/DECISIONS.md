# Decisions (newest first)

- **One image for UI and API.** VibeHub runs one service per repo root; FastAPI serves the built React files so no second container or CORS is needed.
- **Own login, not platform SSO.** The course requires roles per user (PM, BA, QA) stored in our database; the platform login only supplies identity.
- **Migrations at start under an advisory lock.** The platform has no separate migration step and may run several replicas.
- **`--proxy-headers` with all forwarded IPs trusted.** The login throttle needs the real client IP behind the ingress. Revisit if the app is ever exposed without the platform proxy.
