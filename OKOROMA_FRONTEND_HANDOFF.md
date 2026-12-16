# Okoroma Associates — Frontend API Handoff

## Base URLs & Tooling

**API Base (Local)**
```text
http://127.0.0.1:8000/v1
```

**API Base (Production)**
```text
https://api.okoroma.com/v1
```

**Swagger Documentation**
```text
https://api.okoroma.com/docs/
```

**OpenAPI Schema**
```text
https://api.okoroma.com/schema/
```

**Health Check**
```text
https://api.okoroma.com/healthz
```

**Frontend Environment Variable**
```env
NEXT_PUBLIC_API_URL=https://api.okoroma.com/v1
# or for Vite CMS:
VITE_API_URL=https://api.okoroma.com/v1
```

---

## API Data Conventions

- JSON uses `camelCase`
- IDs are UUIDs
- Timestamps are UTC ISO-8601 strings (e.g. `2026-12-16T10:00:00Z`)
- Unknown or read-only fields on write requests are rejected (`400`)
- List endpoints support `?page=1&pageSize=20` (default `20`, max `100`) and return:

```json
{
  "items": [],
  "pagination": {
    "page": 1,
    "pageSize": 20,
    "total": 0,
    "pageCount": 0
  }
}
```

---

## Authentication (CMS)

Authentication uses **Django server-side sessions** (`okoroma_sessionid`).
- Do **not** use JWT.
- Do **not** store credentials or session tokens in `localStorage` or `sessionStorage`.
- Always pass `credentials: "include"` on authenticated requests.

### Auth Endpoints

```text
GET  /v1/auth/csrf
POST /v1/auth/login
GET  /v1/auth/me
POST /v1/auth/activity
POST /v1/auth/logout
POST /v1/auth/change-password
```

There is intentionally **no** forgot-password, reset-password, or backend email endpoint.

### 1. Bootstrap CSRF

```js
await fetch(`${API}/auth/csrf`, { credentials: "include" });
```
Sets the `okoroma_csrftoken` cookie and returns `{ "csrfToken": "..." }`.

For all authenticated `POST`, `PATCH`, and `DELETE` requests:
- Include `credentials: "include"`
- Send `X-CSRFToken: <okoroma_csrftoken>`

### 2. Login Flow

```text
POST /v1/auth/login
```

Body:
```json
{
  "email": "admin@okoroma.com",
  "password": "your-password"
}
```

**Success (`200 OK`):**
```json
{
  "user": {
    "id": "3fa85f64-5717-4562-b3fc-2c963f66afa6",
    "name": "Okoroma Admin",
    "email": "admin@okoroma.com",
    "role": "administrator"
  },
  "session": {
    "idleTimeoutSeconds": 1800,
    "expiresAt": "2026-12-16T10:30:00Z",
    "absoluteExpiresAt": "2026-12-16T18:00:00Z"
  }
}
```

**Invalid Credentials (`401 Unauthorized`):**
```json
{
  "error": {
    "code": "INVALID_CREDENTIALS",
    "message": "Email or password is incorrect.",
    "remainingAttempts": 3
  }
}
```
(`remainingAttempts` counts down `3 → 2 → 1`; the 4th failed attempt locks the email/IP pair for 1 hour.)

**Locked (`429 Too Many Requests` + `Retry-After` header):**
```json
{
  "error": {
    "code": "LOGIN_LOCKED",
    "message": "Too many unsuccessful attempts. Try again later.",
    "remainingAttempts": 0,
    "retryAfterSeconds": 3600,
    "lockedUntil": "2026-12-16T11:00:00Z"
  }
}
```

### 3. Session Expiry & Activity Heartbeat

- **Idle timeout:** 30 minutes (`1800` seconds)
- **Absolute lifetime:** 8 hours (`28800` seconds)
- Expired sessions return **`401 Unauthorized`**:
```json
{
  "error": {
    "code": "SESSION_EXPIRED",
    "message": "Your session expired after 30 minutes of inactivity."
  }
}
```
- Only report meaningful user activity (pointer, keyboard, form edits)—never send keepalives just because a tab is open:
```text
POST /v1/auth/activity   (no request body, CSRF required)
```
Returns `{ "session": { "idleTimeoutSeconds": 1800, "expiresAt": "...", "absoluteExpiresAt": "..." } }`.

### 4. Logout

```text
POST /v1/auth/logout
```
Idempotent; returns `204 No Content` and revokes the server-side session.

---

## Public Website Endpoints (No Auth Required)

### Contact & Enquiries

```text
POST /v1/public/enquiries
GET  /v1/public/enquiries/interests
```

**`POST /v1/public/enquiries` Body (`application/json`):**
```json
{
  "fullName": "Jane Doe",
  "workEmail": "jane@example.com",
  "organisation": "Aberdeen Energy Ltd",
  "jobTitle": "Director",
  "country": "United Kingdom",
  "interest": "energy-corridor",
  "message": "Interested in discussing partnership.",
  "privacyAcknowledged": true,
  "honeypot": "",
  "website": ""
}
```
- `jobTitle`, `honeypot`, and `website` are optional (non-empty `honeypot`/`website` rejects as `400`).
- `privacyAcknowledged` accepts `true`, `"true"`, or `"on"`.
- Rate-limited to **5 requests per minute per IP** (`429 RATE_LIMITED`).
- **Success (`201 Created`):** `{ "ok": true, "id": "<uuid>", "message": "Your enquiry has been recorded." }`

### Journal / Insights (`/insights`, `/blog/[slug]`)

```text
GET /v1/public/articles?page=1&pageSize=20&category=&featured=true&q=&sort=latest
GET /v1/public/articles/{slug}
```

### Events & Delegations (`/events`, `/events/[slug]`)

```text
GET /v1/public/events?page=1&pageSize=20&status=upcoming|past&category=
GET /v1/public/events/{slug}
```

### Press & News (`/news`, `/news/[slug]`)

```text
GET /v1/public/news?page=1&pageSize=20&category=
GET /v1/public/news/{slug}
```

### Media Videos (`/media`, `/media/video/[id]`)

```text
GET /v1/public/videos?page=1&pageSize=20
GET /v1/public/videos/{videoId}
```

---

## CMS Endpoints (Authenticated Staff/Admin)

All CMS routes require an active session (`credentials: "include"`) and `X-CSRFToken` on mutations.

### Articles & Categories
```text
GET    /v1/articles
POST   /v1/articles
GET    /v1/articles/{id}
PATCH  /v1/articles/{id}
DELETE /v1/articles/{id}

GET    /v1/categories
POST   /v1/categories
GET    /v1/categories/{id}
PATCH  /v1/categories/{id}
DELETE /v1/categories/{id}
```

### Events
```text
GET    /v1/events
POST   /v1/events
GET    /v1/events/{id}
PATCH  /v1/events/{id}
DELETE /v1/events/{id}
```

### News & Videos
```text
GET    /v1/news
POST   /v1/news
GET    /v1/news/{id}
PATCH  /v1/news/{id}
DELETE /v1/news/{id}

GET    /v1/videos
POST   /v1/videos
GET    /v1/videos/{id}
PATCH  /v1/videos/{id}
DELETE /v1/videos/{id}
```

### Enquiries Review
```text
GET    /v1/enquiries?status=new|in_review|resolved|archived
GET    /v1/enquiries/{id}
PATCH  /v1/enquiries/{id}/review
DELETE /v1/enquiries/{id}
```

### Dashboard Summary
```text
GET /v1/dashboard/summary
```

### Image Upload
```text
POST /v1/media/images   (multipart/form-data)
```
Fields: `file` (JPEG, PNG, or WebP, max **4 MB**), `purpose` (optional), `alt` (optional).  
Accepted images are re-encoded to **WebP** by the backend and returned with `id`, `src`, `purpose`, `alt`, `width`, `height`, and `createdAt`.

---

## Optimistic Concurrency (`409 Conflict`)

When `PATCH`ing editable records, include the record's latest `updatedAt` timestamp. If another edit occurred first, the backend returns `409 Conflict` (`CONFLICT`)—refresh the record and notify the user before retrying.

---

## HTTP Status Codes & Error Envelope

```text
200 = Success
201 = Created
204 = Successful delete / logout / password change
400 = Validation error
401 = Unauthenticated / INVALID_CREDENTIALS / SESSION_EXPIRED
403 = Forbidden / CSRF failure
404 = Not found
409 = Conflict (stale updatedAt)
413 = Uploaded file too large (> 4 MB)
429 = Rate limited / LOGIN_LOCKED
```

Structured error format:
```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Validation failed.",
    "fields": {}
  }
}
```
Display field-level messages from `error.fields` when present, and keep `401 INVALID_CREDENTIALS` on login separate from the global `401 SESSION_EXPIRED` handler.
