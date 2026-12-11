# AGENTS.md: Standing Rules for the SwarmFork Build

Auto-loaded every session. These rules override convenience. Source of truth for design: `docs/SAD.md`. Source of truth for progress: `HANDOFF.md`.

## 1. Mission
Build SwarmFork exactly as specified in `docs/SAD.md`. The human is a student who wants to **learn** how each step works and who may continue in another tool when your quota runs out. Work must be reproducible, documented and saved in git after every milestone.

## 2. Environment (fixed)
- WSL2 Ubuntu. Work only inside `~/swarmfork` (Linux filesystem, never `/mnt/c`).
- Python 3.10 or newer is acceptable (this overrides the SAD's 3.11). Use `python3 -m venv .venv`.
- **No API key and no budget.** Default `llm.mode: off`. Never ask for a key, never call a paid or networked LLM, never write code that fails when no key exists. The LLM adapter exists as a stub and a cache reader only.
- No GPU, no browser automation, no Playwright, no Docker.
- Dashboard is viewed by the human in a Windows browser at `http://localhost:8000`. Serve with `python3 -m http.server` or uvicorn (no `--reload`).
- Do not run destructive commands outside the repo. Do not use `sudo` unless the human approves. Do not pipe remote scripts into a shell except the official `pip` installs.

## 3. Work loop (repeat for every task in SAD §12.4)
1. Read `HANDOFF.md`, then only the SAD sections needed for this task.
2. State the task ID, the plan, and the "done when" condition in one short block.
3. Write the test first for any pure function (engine, metrics, schema, clamp).
4. Implement. Keep files small and commented for a beginner.
5. Run `make test` (or `pytest -q`). Run the feature itself and read the real output.
6. Fix until green. Timebox 1.5× the estimate; then use Plan B from the task table, then Plan C. Log the switch in `HANDOFF.md`.
7. Commit: `git commit -m "[T2.3] short message"`.
8. Update `HANDOFF.md` (see §7). Continue to the next task. **Do not stop to ask for permission between tasks.**

## 4. No-mistakes protocol
- Never say "done" without showing the command output that proves it.
- Never invent facts, numbers, citations or results. If a fact is unknown, write `UNVERIFIED` and move on.
- Every printed or plotted number carries a mode label: `live`, `replay`, `template`, `scripted`, `manual`.
- Do not tune any parameter after the git tag `S-freeze`. Backtest cases B2 and B3 are scored once.
- Launch impact vectors for case briefs are written and committed **before** any scoring code runs on them (pre-registration). Commit hash goes into `results/backtest_protocol.md`.
- Case facts in `data/cases/*.json` start with `"verified": false`. Only the human flips it to true.
- If a test fails twice for the same reason, stop patching; write down the cause in `HANDOFF.md > Known issues`, then read the code path from the top.
- Prefer small diffs. Never rewrite a whole file to change a few lines.
- Never delete tests to make the suite pass.

## 5. Never-stop protocol
- The system must always produce an output (SAD §4.4). Every stage returns a valid fallback instead of raising.
- Degrade ladder (SAD §4.3) is implemented early and tested.
- If blocked on one task, take the next task. If git push fails, keep working, commit locally, and retry at the next milestone.
- If you hit your own usage limit, the last thing you do is make sure the working tree is committed and `HANDOFF.md` is current.

## 6. Learning requirement
After **every gate** (G0 to G6) write `docs/learn/Gx_<topic>.md` with exactly these headings:
1. **What we built** (3 to 5 sentences, plain words)
2. **Why it exists** (the problem it solves)
3. **How it works, step by step** (numbered, one idea per step)
4. **Worked example with real numbers** (a tiny run, printed from actual code output)
5. **Code map** (file → what it does, in one line each)
6. **Try it yourself** (3 commands the human can run, with expected output)
7. **Common mistakes and how we avoided them**
8. **Check yourself** (5 short questions, answers at the bottom)

Maintain these living files:
- `docs/PIPELINE.md`: the end-to-end flow with an ASCII diagram, updated whenever data flow changes. Show the **actual data shape** at each arrow (field names, array sizes).
- `docs/GLOSSARY.md`: every term (persona, trait, stance, diffusion, tree node, bundle, degrade ladder, etc.).
- `docs/MATH.md`: each formula from SAD §7.3 with a one-line intuition and a numeric example.

At each gate, also print in chat a 10-line "what just happened" summary.

## 7. HANDOFF.md (rewrite at every commit; this is what lets another tool continue)
Sections, always in this order:
1. **Status**: current phase, last gate passed, last task done, date and time.
2. **Next 3 tasks** with IDs and "done when".
3. **How to run**: exact commands (setup, test, run, demo, static bundle).
4. **File map**: path → purpose.
5. **Decisions made** (and why), including every fallback taken.
6. **Known issues** and unverified items.
7. **Open questions for the human** (max 5).
8. **Resume prompt**: a paste-ready paragraph that tells a fresh assistant what to read and what to do next.

## 8. Git rules
- Remote is a **public** GitHub repo. Never commit secrets, `.env`, tokens, personal data. Keep `.env` and `cache/private/` in `.gitignore`.
- Commit after every task. Push after every gate and at least every 2 hours of work.
- Tags: `S0` (contracts frozen), `S-freeze` (parameters frozen), `G1` to `G6` at each gate, `v1.0-submit` at the end.
- Commit messages: `[Task ID] imperative sentence`.
- Large generated files (bundles) are allowed if under 5 MB each.

## 9. Style
- Code: type hints, short functions, docstrings that explain the idea, not just the signature.
- Plain Python, NumPy, NetworkX, pydantic, FastAPI. No heavy frameworks. No build step for the dashboard.
- Dashboard must work by opening a bundle with no backend.

## 10. Final deliverables
Everything in SAD §12.6 and §15, plus `docs/learn/*`, `docs/PIPELINE.md`, `docs/GLOSSARY.md`, `docs/MATH.md`, and a current `HANDOFF.md`.
