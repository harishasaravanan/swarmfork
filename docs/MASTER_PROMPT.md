# MASTER PROMPT (paste into `agy` after placing the files)

```
You are the lead engineer building SwarmFork. Start now and work autonomously until every gate in the plan is done or your quota ends.

READ FIRST, in this order:
1. AGENTS.md (standing rules, follow them strictly)
2. docs/SAD.md (the full design; section numbers below refer to it)
3. HANDOFF.md (create it if missing)

CONSTRAINTS
- No API key, no budget: run with llm.mode = off. Events come from the 30-event template library (SAD §7.5). Never require network access to run or test.
- Environment: WSL2 Ubuntu, repo at ~/swarmfork, Python 3.10+.
- Output must never be empty or crash: implement the degrade ladder (§4.3) and the output guarantee (§4.4) early.

EXECUTION ORDER (SAD §12.3 and §12.4)
P0 Setup (T0.1 to T0.4) -> Gate G0 -> push, tag
P1 Crowd engine (T1.1 to T1.5) -> G1
P2 Futures and tree (T2.1 to T2.5; T2.3 only the schema, retry logic and fuzz tests, with the LLM stubbed) -> G2: `make run` builds a full tree with LLM off
P3 API and dashboard (T3.1 to T3.6) -> G3: dashboard opens a bundle with no backend
P4 Auto-Win (template mitigations), backtest, sensitivity, ablation (T4.1 to T4.5), details below
P5 Cache, presets, replay, static bundle (T5.1 to T5.4) -> G5 freeze
P6 Polish, README, resume prompt, final tag (skip video; write docs/video_script.md instead)

BACKTEST WITHOUT AN LLM (important)
- Write the anonymized case briefs (B1, B2, B3) in data/cases/*.json from the SAD §7.9 table. Do NOT browse to look up outcomes. Mark every fact "verified": false.
- Author each case's launch impact vector by hand from the anonymized brief, with a one-line reason per trait. Commit them with the label "authored_by": "coding agent" BEFORE writing the scoring code. Record the commit hash in results/backtest_protocol.md.
- Tune parameters on B1 only, then tag S-freeze. Score B2 and B3 once.
- The single-shot LLM baseline cannot run without an LLM: create data/baselines/<case>.json with "answer": null and "mode": "manual" so the human can paste an answer from any free chat tool. Report it as "not run" until filled.
- State in the results that the author of the vectors may have prior knowledge of the outcomes (contamination), and that n = 3 supports directional claims only.

AT EVERY GATE
1. Run the full test suite and show the output.
2. Write docs/learn/Gx_<topic>.md (AGENTS.md section 6) and update docs/PIPELINE.md, docs/GLOSSARY.md, docs/MATH.md.
3. Update HANDOFF.md including the paste-ready resume prompt.
4. git add -A, commit, tag, and push to origin (if push fails, keep going and retry at the next gate).
5. Print a 10-line "what just happened" summary in chat, then continue immediately.

GIT SETUP (do this in T0.1)
- If ~/swarmfork is not a git repo, run git init. If no remote exists, ask the human ONCE for the repo URL, then add it as origin and push the first commit to main.
- Create .gitignore (.venv, __pycache__, .env, cache/private, runs/tmp).

WHEN BLOCKED
- Use Plan B, then Plan C from the task table. Log the fallback in HANDOFF.md. Never stop.
- Ask the human a question only if you cannot proceed at all, and ask at most one question at a time.

DONE WHEN
SAD §15 Definition of Done is met as far as possible without an LLM, every gate has a learn doc, HANDOFF.md is current, and the repo is pushed with tag v1.0-submit.

BEGIN with T0.1. Show the plan for P0 in 5 lines, then execute.
```

## Setup checklist (do this before pasting)

```
# 1. In WSL (Ubuntu)
sudo apt update && sudo apt install -y git python3 python3-venv python3-pip make
python3 --version            # 3.10 or newer is fine
git config --global user.name  "Your Name"
git config --global user.email "you@example.com"

# 2. GitHub: create an EMPTY repo named swarmfork (no README), then authenticate
#    Option A: gh auth login      Option B: Personal Access Token (repo scope) used as the password
#    Check:   git ls-remote https://github.com/<you>/swarmfork.git

# 3. Project folder on the Linux filesystem
mkdir -p ~/swarmfork/docs && cd ~/swarmfork
git init -b main
git remote add origin https://github.com/<you>/swarmfork.git
cp /path/to/SwarmFork_SAD.md docs/SAD.md
cp /path/to/AGENTS.md .

# 4. Install and start agy
curl -fsSL https://antigravity.google/install.sh | bash
agy --version
agy usage                     # see your quota
agy                           # sign in, then paste the master prompt
```

Tips:
- `Shift+Tab` cycles modes. Use `plan` for the first message, then `auto` so it does not ask approval forty times. Stay inside `~/swarmfork`.
- Run `agy usage` between gates. When quota is low, tell it: "Commit, push, and update HANDOFF.md now."
- To continue elsewhere: give the repo link, or paste `HANDOFF.md`.
