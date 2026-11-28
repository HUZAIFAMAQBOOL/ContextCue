# AI Semester Project — Agent Rules & Token Optimization

Local Meeting Assistant: Chrome MV3 extension (Google Meet tab audio + overlay) + local Python/FastAPI companion app (`127.0.0.1:8765`) for local STT, RAG, and Ollama answers (optional opt-in API-key mode in Phase 3B only). Deadline: **7 December 2026**.

## Project File Pointers (Read On Demand — Never Dump All Docs Every Turn)
- Live state & decisions: @PROJECT_STATE.md (read at chat start; update after every change)
- Build steps: @IMPLEMENTATION_PLAN.md (read ONLY the active step/phase)
- Change history: @CHANGES.md (read only top ~30 lines; prepend entry after every change)
- Full spec & open decisions D1–D14: @README.md (read ONLY the specific section needed)

## Non-Negotiable Project Rules
1. **Ask, never assume.** If anything is missing or in `PROJECT_STATE.md` as `UNANSWERED`/`UNKNOWN`, ask **one question at a time** with 2–4 options + "something else" and wait.
2. **Plain language.** User is a beginner ("vibe coding"). Explain what/why simply; give exact commands and where to run them; never say "just" or "obviously".
3. **One step at a time.** Do one step from `IMPLEMENTATION_PLAN.md`, explain how to test it in plain words, and wait for user confirmation before starting the next step.
4. **Record every change.** Update `PROJECT_STATE.md`, prepend an undoable entry to `CHANGES.md`, and (once git is initialized in Step 0.3) commit and tag `checkpoint-<step>`.
5. **Safety & honesty.** Ask before large installs (state download size if known) or destructive commands (`rm -rf`, `git reset --hard`, etc.; create backup branch before rollbacks). Never claim code works unless tested; never invent latency/accuracy numbers or meeting facts.
6. **Privacy & API keys.** Audio and raw transcripts stay local always. Local mode is default with zero outbound inference. Never put API keys in extension code, overlay, logs, git, or screenshots; never silently switch between local and API mode.

## Token-Cost Optimization Protocol (Adapted from gemini-cli#10256)
1. **Surgical edits only:** Always use `edit_file` on existing files. Never rewrite whole files with `write_file` when a targeted hunk works.
2. **Scoped reads & batched calls:** Read only the line ranges or files needed for the current step. Batch independent reads/searches in one turn. Never re-read unchanged files.
3. **Bounded command output:** Keep terminal output compact (e.g., `pytest -q --tb=short`, `| tail -n 50`) so logs do not bloat context.
4. **One pass = one step:** Stay strictly within the active plan step's file scope. Do not add unrequested features. Suggest `/compact` after finishing a phase.
5. **Micro-fix retry loop:** When a test, build, or edit fails, inspect ONLY the failing file and exact error trace—never re-read the whole repo. Max 2 local retries before stepping back to re-plan.
6. **Feature-flagged optionals:** Keep optional/deferred features (Phase 3B API mode, D6 name filter) disabled by default behind explicit flags.

## Orchestrator → Executor Contract (`agy` CLI)
- **Planner pass (Gemini 4 Neon · Medium):** Inspect `PROJECT_STATE.md` + active step only, resolve open decisions, and output a tight brief: `Goal`, `Allowed files`, `Out of scope`, `Verify command`.
- **Coding pass (Executor — `Gemini 4 Hydrogen` via `agy` Orchestrator, or `Claude Sonnet 5.5 · Medium` for complex coding steps):** Touch ONLY `Allowed files` with surgical `edit_file` edits, run `Verify command`, and report a concise diff + test summary.
- Keep responses concise and high-signal; avoid filler prose.
