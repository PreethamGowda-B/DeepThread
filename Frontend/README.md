# DeepThread Frontend

Next.js 14 (App Router) + TypeScript + Three.js research studio for **DeepThread**.

- **Live Deployment:** [https://multithreadai.vercel.app](https://multithreadai.vercel.app)
- **Full Documentation:** See the root [README.md](../README.md)

## Features
- **Obsidian & Indigo Studio UI** with `Inter`, `Newsreader`, and `JetBrains Mono` typography
- **Live Backend Health Telemetry** (`/health`) in the navigation sidebar
- **Real-Time SSE Progress Tracker** consuming `POST /api/research/stream` with automatic fallback to `POST /api/research`
- **Interactive 3D Multi-Agent Graph** (`@react-three/fiber` + `three`) in `/control-room`
- **Dedicated Views**: `/`, `/new`, `/control-room`, `/evidence`, `/analysis`, `/debate`, `/report`, `/history`

## Run Locally

```powershell
npm install
Copy-Item .env.example .env.local
npm run dev
```

Open `http://localhost:3000`. Set `NEXT_PUBLIC_API_URL` in `.env.local` (defaults to `http://localhost:8000`).

## Checks

```powershell
npm run typecheck
npm run lint
npm test
npm run build
```
