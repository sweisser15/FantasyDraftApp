# DraftApp Client

React + TypeScript + Vite frontend for the fantasy football projections app.

## Setup

Place this folder at `C:\DraftApp\client` (alongside `FantasyFootball.Api` and
`fantasy-ingestion`), then:

```
npm install
npm run dev
```

Opens at `http://localhost:3000`. The dev server proxies `/api/*` requests to
`http://localhost:5080` (your ASP.NET API's default dev port — adjust in
`vite.config.ts` if yours runs elsewhere).

## What's here

- `src/api/client.ts` — typed fetch wrappers for `/api/projections` and `/api/players`
- `src/types/index.ts` — TypeScript interfaces matching the ASP.NET API's JSON shapes
- `src/components/ProjectionsTable.tsx` — ranked projections table
- `src/components/PositionBadge.tsx` — color-coded position tag (QB/RB/WR/TE/K/DEF)
- `src/components/WeekSelector.tsx` — season/week/position filter controls
- `src/App.tsx` — wires it all together, fetches on filter change

## Design system

Dark "war room" theme — tokens are defined as CSS custom properties in
`src/index.css` (colors, fonts). If you add more components, pull from those
variables (`var(--accent)`, `var(--font-mono)`, etc.) rather than hardcoding
new values, so the look stays consistent as the app grows.

## Next steps

This currently only calls `GET /api/projections` and `GET /api/players`. As you
add endpoints (trade analyzer, start/sit comparisons, etc.), add a typed
function in `api/client.ts` per endpoint and a matching interface in `types/`.
