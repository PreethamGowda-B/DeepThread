# DeepThread Frontend

Next.js 14 (App Router) + TypeScript + Three.js frontend for the DeepThread Multi-Agent Research System.

See the root [README.md](../README.md) for full architecture, Docker Compose, and backend setup instructions.

## Run Locally

```powershell
npm install
Copy-Item .env.example .env.local
npm run dev
```

Open `http://localhost:3000`. The client connects to `NEXT_PUBLIC_API_URL` (default `http://localhost:8000`) and consumes real-time SSE updates from `POST /api/research/stream` with automatic fallback to `POST /api/research`.

## Checks

```powershell
npm run typecheck
npm run lint
npm test
npm run build
```
