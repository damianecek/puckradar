# web

The public PuckRadar site (Next.js, App Router), in Slovak (`/sk`) and English (`/en`). Every page
is rendered on the server from the API, so search engines get the full HTML.

```bash
npm ci
npm run dev            # http://localhost:3000, needs the API on API_URL (default http://localhost:8000)
npm run gen:api        # regenerate src/api/schema.d.ts after the API changed (from ../api/openapi.json)
npm run lint && npm run typecheck && npm test && npm run build
```

`npm run typecheck` needs the route types Next generates: run `npx next typegen` (or a build) first.
