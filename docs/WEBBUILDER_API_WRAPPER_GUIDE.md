# WebBuilder API — user-api Wrapper Guide

This document lists all Frontend_Builder endpoints and shows how to wrap them in `Evi_User_Management/user-api` for authenticated frontend consumption.

---

## Architecture

```
Frontend (Ginie)  →  user-api (/u/wb/*)  →  Frontend_Builder (localhost:8000)
   (cookie auth)      (session + CSRF)        (raw endpoints, no auth)
```

- **user-api** authenticates the request via `evium_access` cookie, resolves `userId`, and proxies to Frontend_Builder with `?user_id=<id>` where needed.
- **Frontend_Builder** trusts the caller and returns data. No auth enforcement on its side.

---

## Endpoint Mapping

### Project Metrics & Management

| user-api Wrapper Route | Method | Frontend_Builder Upstream | Notes |
|---|---|---|---|
| `/u/wb/projects/:id/metrics` | GET | `GET /projects/:id/metrics` | Full project detail: dates, prompt, links, file/msg counts |
| `/u/wb/projects/:id/activity` | GET | `GET /projects/:id/activity?limit=&offset=` | Build event timeline (paginated) |
| `/u/wb/projects/:id` | PATCH | `PATCH /projects/:id` | Update title. Body: `{ "title": "..." }` |
| `/u/wb/projects/:id` | DELETE | `DELETE /projects/:id` | Delete project + all data (CASCADE) |
| `/u/wb/projects/search` | GET | `GET /projects/search?q=&status=&deployed=&sort=&limit=&offset=` | Search/filter projects |

### User Dashboard

| user-api Wrapper Route | Method | Frontend_Builder Upstream | Notes |
|---|---|---|---|
| `/u/wb/user/stats` | GET | `GET /user/stats?user_id=<userId>` | Dashboard stats: totals, breakdown, tokens |
| `/u/wb/user/projects` | GET | `GET /user/projects?user_id=<userId>&limit=&offset=&sort=&status=` | Enhanced project list with counts |
| `/u/wb/user/tokens` | GET | `GET /user/tokens?user_id=<userId>` | Token balance + reset timing |

### Existing Endpoints (already working)

| user-api Wrapper Route | Method | Frontend_Builder Upstream | Notes |
|---|---|---|---|
| `/u/wb/chat` | POST | `POST /chat` | Create project (body: `{ prompt, model }`) |
| `/u/wb/chats/:id/messages` | GET | `GET /chats/:id/messages` | Chat message history |
| `/u/wb/chats/:id/build-status` | GET | `GET /chats/:id/build-status` | Build status + task state |
| `/u/wb/projects` | GET | `GET /projects` | List all projects (basic) |
| `/u/wb/projects/:id/files` | GET | `GET /projects/:id/files` | File tree (sandbox or DB) |
| `/u/wb/projects/:id/files/:path` | GET | `GET /projects/:id/files/:path` | Single file content |
| `/u/wb/projects/:id/download` | GET | `GET /projects/:id/download` | ZIP download (sandbox) |
| `/u/wb/projects/:id/contracts` | GET | `GET /projects/:id/contracts` | Smart contracts for project |
| `/u/wb/projects/:id/export-github` | POST | `POST /api/projects/:id/export-github` | GitHub export |
| `/u/wb/projects/:id/download-db` | GET | `GET /api/projects/:id/download-db` | ZIP download (DB) |
| `/u/wb/projects/:id/files-list` | GET | `GET /api/projects/:id/files-list` | File list from DB |
| `/u/wb/projects/:id/file-content/:path` | GET | `GET /api/projects/:id/file-content/:path` | File content from DB |
| `/u/wb/dapp/create` | POST | `POST /dapp/create` | Full DApp creation |
| `/u/wb/dapp/frontend-for-contract` | POST | `POST /dapp/frontend-for-contract` | Frontend for existing contract |

### WebSocket

| user-api Route | Frontend_Builder Upstream | Notes |
|---|---|---|
| `/u/ws/webbuilder/:id` | `ws://localhost:8000/ws/:id` | Real-time build events. Auth via cookie before upgrade. |

---

## user-api Wrapper Implementation Pattern

```typescript
// src/routes/webbuilder.ts

import { Router } from 'express';
import { requireAuth } from '../authz.js';
import { env } from '../env.js';

const router = Router();
const WB_BASE = env.WEBBUILDER_BASE_URL || 'http://localhost:8000';

// Helper: proxy GET with optional user_id injection
async function proxyGet(upstreamPath: string, req: any, res: any, injectUserId = false) {
  const url = new URL(upstreamPath, WB_BASE);

  // Forward query params
  for (const [k, v] of Object.entries(req.query)) {
    if (typeof v === 'string') url.searchParams.set(k, v);
  }

  // Inject authenticated user_id
  if (injectUserId && req.auth?.userId) {
    url.searchParams.set('user_id', String(req.auth.userId));
  }

  const resp = await fetch(url.toString());
  const data = await resp.json();
  res.status(resp.status).json(data);
}

// ── User Dashboard ──
router.get('/user/stats', requireAuth, (req, res) =>
  proxyGet('/user/stats', req, res, true));

router.get('/user/projects', requireAuth, (req, res) =>
  proxyGet('/user/projects', req, res, true));

router.get('/user/tokens', requireAuth, (req, res) =>
  proxyGet('/user/tokens', req, res, true));

// ── Project Metrics ──
router.get('/projects/:id/metrics', requireAuth, (req, res) =>
  proxyGet(`/projects/${req.params.id}/metrics`, req, res));

router.get('/projects/:id/activity', requireAuth, (req, res) =>
  proxyGet(`/projects/${req.params.id}/activity`, req, res));

router.get('/projects/search', requireAuth, (req, res) =>
  proxyGet('/projects/search', req, res));

// ── Project CRUD ──
router.patch('/projects/:id', requireAuth, async (req, res) => {
  const resp = await fetch(`${WB_BASE}/projects/${req.params.id}`, {
    method: 'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(req.body),
  });
  res.status(resp.status).json(await resp.json());
});

router.delete('/projects/:id', requireAuth, async (req, res) => {
  const resp = await fetch(`${WB_BASE}/projects/${req.params.id}`, {
    method: 'DELETE',
  });
  res.status(resp.status).json(await resp.json());
});

export default router;

// Mount in src/index.ts:
// app.use('/u/wb', webbuilderRouter);
```

---

## Response Schemas

### GET /projects/{id}/metrics

```json
{
  "project_id": "uuid",
  "title": "Snake Game",
  "original_prompt": "Build me a snake game with...",
  "created_at": "2026-02-25T10:00:00Z",
  "build_started_at": "2026-02-25T10:00:05Z",
  "build_duration_seconds": 45.2,
  "app_url": "http://localhost:5174",
  "vercel_url": "https://snake-game-abc.vercel.app",
  "github_repo_url": "https://github.com/user/snake-game-abc",
  "build_status": "completed",
  "deployment_status": "deployed",
  "last_build_event": null,
  "file_count": 12,
  "total_size_bytes": 24560,
  "message_count": 8,
  "contracts": [],
  "last_activity_at": "2026-02-25T10:01:00Z"
}
```

### GET /user/stats

```json
{
  "user_id": 1,
  "total_projects": 15,
  "deployed_count": 12,
  "github_exported_count": 3,
  "total_files": 180,
  "total_contracts": 2,
  "build_status_breakdown": {
    "completed": 12,
    "failed": 2,
    "building": 1
  },
  "token_info": {
    "tokens_remaining": 7,
    "tokens_reset_at": "2026-02-26T10:00:00Z",
    "hours_until_reset": 18.5
  },
  "most_recent_project": {
    "id": "uuid",
    "title": "My Portfolio",
    "created_at": "2026-02-25T09:00:00Z",
    "build_status": "completed"
  }
}
```

### GET /user/tokens

```json
{
  "user_id": 1,
  "email": "user@example.com",
  "tokens_remaining": 7,
  "tokens_per_day": 10,
  "tokens_reset_at": "2026-02-26T10:00:00Z",
  "hours_until_reset": 18.5,
  "can_make_query": true
}
```

---

## Environment Variable

Add to `user-api/.env`:

```
WEBBUILDER_BASE_URL=http://localhost:8000
```

Production:
```
WEBBUILDER_BASE_URL=https://your-webbuilder-backend.railway.app
```
