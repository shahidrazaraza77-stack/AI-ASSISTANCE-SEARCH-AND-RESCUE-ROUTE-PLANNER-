# Vercel Frontend Deployment Guide

## Dashboard Settings

- **Framework Preset:** `Vite`
- **Root Directory:** `frontend`
- **Build Command:** `npm run build`
- **Output Directory:** `dist`
- **SPA Routing:** Configured in `frontend/vercel.json` (`/(.*)` → `/index.html`) so `/`, `/dashboard`, and browser refreshes resolve cleanly.

## Required Environment Variables

Set in **Vercel Project Settings → Environment Variables**:

- `VITE_API_BASE_URL`: `https://<your-render-service>.onrender.com` (no trailing slash)

> **Important:** Never put secret keys in `VITE_*` variables; they are embedded in client JavaScript.

## Post-Deploy Checks

1. Open `/` and confirm the 3D Earth landing page loads without console errors.
2. Click **ENTER COMMAND CENTER** and verify `/dashboard` loads data from the Render backend.
3. Refresh `/dashboard` to confirm `vercel.json` SPA rewrite works.
4. Update `CORS_ORIGINS` on Render to include your exact `https://<project>.vercel.app` origin.
