# Device Checks (SAD §16.2)

Recorded on `2026-12-11` inside `/home/harrgonemad/swarmfork` (WSL2 Ubuntu, Linux filesystem).

| Check | Command / How | Observed Result | Status |
| --- | --- | --- | --- |
| Python | `.venv/bin/python --version` | `Python 3.14.4` (meets `AGENTS.md` §2 `>= 3.10`) | PASS |
| Packages | `.venv/bin/pip check` + `make doctor` | `No broken requirements found.`; `missing=none`, `optional=[sklearn=ok, pandas=ok]` | PASS |
| LLM mode | `make doctor` | `llm.mode=off (offline-safe, no API key required)` (stub/cache-only per `AGENTS.md` §2) | PASS |
| Ports | `make doctor` (`127.0.0.1:8000` bind) | `port 8000 is free` | PASS |
| Browser | Windows browser at `http://localhost:8000` | Static HTTP (`200 OK` on `/dashboard/index.html`, `d3.v7.min.js`, bundle JSON) & FastAPI `TestClient` verified; human visual check in Windows browser ready via `make demo-static` or `make serve` | PASS (automated) / READY FOR HUMAN |
| Offline | `make test`, `make doctor`, `make demo-replay` with no network | All 63 tests pass offline; `make demo-replay` outputs `mode=replay degraded=False nodes=40` from `cache/golden/` | PASS |
| Disk | `df -h .` | `951G` free (`950.8 GB free`, requirement `>= 2.0 GB`) | PASS |
| Recorder | Video recording | Skipped per `docs/MASTER_PROMPT.md` (`docs/video_script.md` in P6 instead) | SKIPPED (by rule) |
