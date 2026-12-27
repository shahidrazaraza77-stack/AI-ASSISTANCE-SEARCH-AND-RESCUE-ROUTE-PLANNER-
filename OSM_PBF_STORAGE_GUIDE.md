# India-Wide OSM PBF & Regional Graph Storage Guide

## Storage Options Evaluated

| Option | Description | Pros | Trade-offs / Cost |
| :--- | :--- | :--- | :--- |
| **A. Persistent Disk (Recommended)** | Attach a persistent disk (e.g. Render Disk >= 5 GB) mounted at `/var/data/osm` (`OSM_DATA_DIR=/var/data/osm`). | Survives deploys; fast local streaming extraction via PyOsmium; caches `.graphml` files locally. | Requires a paid Render service + persistent disk (~$0.25/GB/month). |
| **B. Object Storage + Local Cache** | Store `india-latest.osm.pbf` (1.61 GB) in S3/R2 and download on demand to local disk. | Low storage cost (~$0.015–0.02/GB/month). | Slow cold-start download (1.61 GB); ephemeral disk wipes cache on restart. |
| **C. Prebuilt Regional GraphMLs** | Upload pre-extracted regional `.graphml` + `.meta.json` caches (e.g. Bhopal, Dehradun) to persistent/bundled cache without PBF. | Tiny footprint (~8–12 MB per city); instant routing without 1.61 GB PBF. | New arbitrary regions cannot be extracted without the PBF. |

## Environment Variables

- `OSM_STORAGE_MODE`: `local` (default), `persistent_disk`, or `object_storage_cache`
- `OSM_DATA_DIR`: Base data directory (default: `backend/data`)
- `OSM_PBF_PATH`: Path to `india-latest.osm.pbf` (default: `<OSM_DATA_DIR>/raw/india-latest.osm.pbf`)
- `OSM_GRAPH_CACHE_DIR`: Path to regional `.graphml` caches (default: `<OSM_DATA_DIR>/processed/india_regions`)

## Rules Enforced by Code

- `india-latest.osm.pbf` is excluded from Git via `.gitignore`.
- The PBF is streamed in two passes (`pbf_extractor.py`) and never loaded into RAM at startup.
- Atomic `.tmp` → `os.replace()` writes protect GraphML caches from corruption.
