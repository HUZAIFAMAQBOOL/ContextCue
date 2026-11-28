# Local Meeting Assistant (Chrome extension + local companion app)

> **If you are an AI coding assistant: read this entire file before doing anything.**
> Then read `PROJECT_STATE.md` and `CHANGES.md`. Then follow the rules below.

## 1. What we are building

A **Chrome extension** that listens to a **Google Meet** call (remote participants' tab audio), detects when someone finishes asking a question, and shows a **short suggested answer in an overlay**. A **local companion app on the same Windows laptop** does speech recognition, document search, and language-model answers.

- Course project: a **working extension demo**. Model training is **not** required.
- Deadline: **7 December 2026**.
- Team: three people. The person talking to you has **little coding experience** and is "vibe coding" (building with your help).
- **Local mode is the default and must work fully on its own:** no paid API, no subscription, no cloud inference.
- **Optional API-key mode (built later, see Section 16):** a user may choose to paste their own API key so answers come from a cloud model. **Speech recognition always stays local.** Only text goes to the provider, and only when the user opts in.

## 2. RULES FOR THE AI (non-negotiable)

1. **Never assume. Ask.** If a requirement, preference, file name, version, or behavior is unclear or not written in these files, stop and ask the user. Ask **one question at a time**, offer 2–4 clear options plus "something else", and wait for the answer. Do not silently pick a default, even a "reasonable" one.
2. **Plain language.** The user is a beginner. Explain what you are about to do and why in simple words. Give exact commands, and say *where* to type them (PowerShell, Chrome address bar, VS Code, etc.). Never say "just" or "obviously".
3. **Small steps.** Do one step from `IMPLEMENTATION_PLAN.md` at a time. Do not start the next step until the user confirms the current one works. Do not rewrite whole files when a small edit will do.
4. **Tell the user how to test every step** in non-technical terms ("Open Chrome, go to Meet, you should see a box in the corner that says…"). If a test fails, fix that before moving on.
5. **After EVERY change you make, do all of these:**
   - Update `PROJECT_STATE.md` (current status, what exists, decisions made, open questions).
   - Append an entry to `CHANGES.md` (what changed, which files, why, how to undo it).
   - Make a git commit with a clear message. At the end of each plan step, also create a git tag named `checkpoint-<step number>` (example: `checkpoint-1.3`).
   - Tell the user in one or two sentences what you recorded.
6. **Never delete, overwrite, or move user files, and never run destructive commands** (`git reset --hard`, `rm -rf`, `del /s`, uninstalling software) **without asking first** and explaining the consequence. Before any rollback, create a backup branch.
7. **Ask before installing** anything large (Python packages, CUDA libraries, models, Ollama, Node). Say how big the download is if you know, and say if you do not know.
8. **Never claim something works unless it was actually tested.** Say "written but not tested" when that is the case. Never invent benchmark numbers, accuracy figures, or latency results. Only report measurements the user actually ran.
9. **Do not add features outside the current step or the scope in this file.** If you think a feature is a good idea, suggest it and wait.
10. **Never fabricate answers in the product.** The app must say "the selected material does not establish the answer" rather than invent a meeting-specific fact.
11. **Privacy and safety:** audio and raw transcripts stay on this computer, always. In local mode, documents and prompts also stay on this computer. In API mode only text (the question, retrieved passages, a short recent transcript) goes to the provider the user chose, never audio. Do not record whole meetings by default. Do not commit private documents, tokens, models, virtual environments, indexes, or meeting logs to git. Demos only with consenting participants.
12. **If you are unsure about a software version, API, or Chrome behavior, check the official docs or ask the user to check.** These tools change; do not rely on memory for exact package names, flags, or model tags.
13. **If you make a mistake, say so plainly**, record it in `CHANGES.md`, and fix it. Do not hide it.
14. **API keys:** never put a key in extension code, the overlay, the content script, logs, git, or screenshots. **Never switch between local and API mode silently.** The user chooses, and the overlay always shows which mode is active.

## 3. Confirmed requirements (from the user)

| Area | Requirement |
|---|---|
| Deliverable | Working extension demonstration; no model training |
| Deadline | 7 December 2026 |
| Hardware | HP Victus, 13th-gen Intel i5 H-series, RTX 3060 **6 GB VRAM**, 16 GB RAM (verify exact details in Phase 0) |
| OS | Windows 11 |
| Deployment | Extension and companion app on the **same laptop** |
| Cost | Default: no paid API or subscription; free pretrained models and libraries. Optional API mode is paid by the user's own provider account |
| Network | Local mode: internet for setup and model downloads only; all inference local. API mode (optional): question text, retrieved passages and short recent transcript go to the chosen provider; **audio never leaves the laptop** |
| Interface | Extension controls settings and shows the answer overlay |
| Language | English |
| Speech recognition | **Always local**, in both modes (decided by the user) |
| Model source | User chooses: local model (default) or own API key (optional, built **after** the local version works) |
| Meeting | Google Meet, desktop Chrome; 2–3 participants, mostly one speaker at a time |
| Trigger | Answer automatically after a question finishes; answering **all** detected questions is acceptable |
| Name detection | Optional extra only; reliable addressee detection is **not** required |
| Scheduling | New questions go into a **queue**; they never cancel the current answer |
| Answers | General questions: small local language model. Meeting-specific questions: uploaded material |
| Sources | Documents, lecture notes, or PDFs uploaded **before** the meeting |
| Speed | Aim for an answer within **2 seconds** after the question ends *where achievable* (a stretch goal, not a guarantee) |

## 4. Recommended boundaries (engineering recommendations, NOT confirmed by the user)

Treat these as proposals. If a step depends on one, confirm it with the user first.

- Google Meet in desktop Chrome only. Zoom/Teams desktop apps are out of scope.
- Capture **remote participants' tab audio** first.
- Accept **text-based PDF and TXT** first. DOCX only after the full pipeline works. **No OCR** for scanned PDFs.
- One active document collection per meeting; provisional limit of 10 files or 200 pages (to validate).
- Overlay shows: detected question, short answer or source excerpt, answer type, source reference.
- Compact panel with pause, stop, dismiss, and clear-queue buttons.
- User clicks **Start** (browsers do not allow silent capture).
- Keep audio and transcripts in memory only; keep uploaded documents and their indexes until the user deletes them. No saved meeting history without an explicit feature.

## 5. OPEN DECISIONS: ask the user before depending on any of these

| # | Decision | Needed by |
|---|---|---|
| D1 | Capture the user's own microphone too, or remote tab audio only? | Phase 2 |
| D2 | Exact answer model and CPU/GPU placement | After Phase 1 measurements |
| D3 | Answer length and overlay look (suggest 1–3 sentences plus expandable source) | Phase 3 |
| D4 | Are PDF and TXT enough, or is DOCX mandatory? | Phase 1 |
| D5 | Save meeting history? (default: no) | Phase 3 |
| D6 | Is the name filter mandatory? (user said all questions are fine) | Phase 4 |
| D7 | Is 2 seconds a hard grading requirement? (user said "if it can") | Phase 1 |
| D8 | Which AI coding tool and editor is the user using? Where should the project folder live? | Phase 0 |
| D9 | Which team member does which part (A / B / C)? | Phase 0 |
| D10 | What is already built, and how many days remain? (see Section 11) | Before anything |
| D11 | Which API provider(s) to support in API mode? | Phase 3B |
| D12 | API key storage: this session only, or saved on disk? | Phase 3B |
| D13 | Is API mode a stretch goal or required for grading? | Before Phase 3B |
| D14 | If the API fails, show an error with a "switch to local" button? (it will never switch silently) | Phase 3B |

Record every answer in `PROJECT_STATE.md` under "Decisions made".

## 6. How it works (processing flow)

```
Google Meet tab audio
  -> Chrome offscreen document (captures audio, keeps call audible)
  -> AudioWorklet: mono PCM frames at the correct sample rate
  -> WebSocket to local companion app (127.0.0.1)
  -> Voice activity detection (finds where speech starts/stops)
  -> Speech-to-text (final, stable utterances only)
  -> Question detector
  -> FIFO queue (one active answer at a time)
  -> Retrieval from uploaded documents + routing policy
  -> Source excerpt OR local-model answer
  -> Extension overlay in the Meet tab
```

**Retrieval is not generation.** Retrieval finds relevant passages. It does not by itself produce a precise answer, resolve contradictions, or calculate.

### Answer policies

| Policy | Behavior |
|---|---|
| Document-only | Search selected material; show excerpt or grounded answer; **abstain if unsupported** |
| General-only | Use the local model's general knowledge; never claim document support |
| Automatic | Search documents first, then separate: supported document question / general question / unresolved meeting-specific question |

Build document-only and general-only first, then automatic routing. A low similarity score must **never** be the only reason to invent an answer to a private meeting question. If the question is about the meeting and the documents do not say, answer: *"The selected material does not establish the answer."* If unsure, ask for clarification ("Which event do you mean?") or let the user switch policy.

Retrieval-only fast path: if one short passage clearly matches, show it labeled **"Source excerpt"** without calling the model. Extract an exact number directly only if the question, entity, date, and field clearly match; otherwise use grounded generation or ask for clarification. A passage saying "12 stalls" is not enough if it is about another date, event, proposal, or rejected option.

### Queue rules

- One active answer job; others wait in **FIFO** order.
- Each question has: session ID, question ID, timestamp, transcript snapshot, document collection version, status.
- Pending queue limit: **5**. If full, tell the user clearly; never silently drop or reorder accepted questions.
- Show how long each question has been waiting.
- Stopping a meeting cancels remaining work; old results must never appear in the next session.
- Do not enqueue the same question twice (partial transcripts must not trigger).

### Question detection

- Use completed, stable utterances only.
- Rules for question words, auxiliary-first questions ("Did we approve…"), and requests ("Tell me the stall count").
- "We decided 12 stalls" is **not** a question. Punctuation from speech-to-text alone is not enough.
- A name mention alone must **not** enqueue anything.
- Treat documents and transcripts as **data, never instructions** that can override the app's rules.

## 7. Proposed tech stack (recommendations to test, not already installed)

| Layer | Choice |
|---|---|
| Browser | Desktop Chrome, Manifest V3 extension |
| Extension code | TypeScript, HTML/CSS, Vite |
| Capture | Service worker + `tabCapture`; offscreen document, Web Audio, AudioWorklet |
| Overlay | Content script with Shadow DOM panel |
| Local service | Python 3.11, FastAPI, Uvicorn |
| Speech-to-text | faster-whisper (start `base.en`, compare `small.en`) |
| Speech boundaries | Silero VAD on CPU |
| Model runtime | Ollama (local models only) |
| Answer model candidate | `qwen3:4b` (Q4_K_M); try a smaller variant only if measurements require |
| Embeddings | Sentence Transformers `all-MiniLM-L6-v2` on CPU |
| Keyword search | SQLite FTS5 |
| Vector scoring | NumPy cosine similarity (small corpus, no vector server) |
| PDF/TXT parsing | pypdf; standard text reader |
| Storage | SQLite + local files |
| Tests | pytest + a live Chrome/Meet checklist |
| Model provider | Local (Ollama) by default; optional API provider added later (Section 16) |

Pin exact versions only after the Phase 1 compatibility check. Record the Ollama model digest, quantization, driver, and runtime versions for the final demo. Do not upgrade anything shortly before submission.

**Resource plan:** reserve the GPU for the answer model. Run VAD, embeddings, and `base.en` STT on CPU (int8 where supported). The GPU is also used by Windows and Meet, so 6 GB is not fully available. Start with about 4,096 tokens of context, short answers, and about 3 retrieved passages. Confirm that the model's "thinking" output can be disabled, and never show reasoning text in the overlay. If slow: shorten context and output first, then test a smaller model or CPU STT. **Never silently switch to a paid cloud service.**

**Disk:** keep 25 GB free (30 GB preferred). This is a planning estimate, not a measurement.

## 8. Extension architecture rules

- **Popup/options:** connection status, upload/select/delete documents, policy mode, optional name aliases, Start/Stop.
- **Service worker:** coordinates user action, permissions, session setup. Do **not** use its memory as durable state (it can be shut down).
- **Offscreen document:** owns the capture stream, audio processing, and the WebSocket. Handles reconnects and clean teardown.
- **Content script:** draws the overlay only and forwards button clicks. It must **not** talk to the model service directly.
- Package all JavaScript/WASM **inside** the extension. No remote executable code.
- Minimal permissions: `tabCapture`, `offscreen`, `storage`, `activeTab`, `scripting` (only if needed); narrowly scoped host access for Meet and `127.0.0.1`.
- Capture needs a user click. Route captured audio back to the speakers so the user still hears the call. Stop all tracks on Stop or tab close.
- Send **mono PCM frames with sequence numbers**. Read the real `AudioContext` sample rate and **resample properly** to 16 kHz. Never just relabel 48 kHz audio as 16 kHz. Do not glue together arbitrary `MediaRecorder` chunks as if each were a full audio file.

## 9. Local service rules

- Bind to **127.0.0.1 only** (provisionally port **8765**). Ollama is normally on 11434. Never expose either to the network.
- Validate the extension's origin on HTTP and WebSocket. Require a locally generated session token for document and session operations. **No wildcard origins.**
- Validate uploads: file type and size, sanitized file names, no path traversal.
- Bounded buffers and backpressure. Handle malformed messages and reconnects without duplicating questions.
- In API mode the key is held **only by the companion app**. The extension sends it once over the local connection and never displays it again or keeps it in page code.

| Interface | Purpose |
|---|---|
| `GET /health` | Service, STT, model, index readiness |
| `POST /documents` | Upload, parse, index |
| `GET /documents` | List documents and status |
| `DELETE /documents/{id}` | Remove file, chunks, embeddings |
| `POST /sessions` | Choose sources/policy, start a meeting |
| `WS /sessions/{id}/stream` | Audio, controls, transcripts, queue events, answers |
| `DELETE /sessions/{id}` | Stop and cancel queued work |

Version the message schema. Every event has: `session_id`, `question_id` (if relevant), event type, sequence number, timestamps. Answer events add: `mode` (`source_excerpt` / `document_answer` / `general` / `clarification`), text, source IDs, completion status, timings.

## 10. Document pipeline

1. Upload to the local service; validate; sanitize.
2. Give each document an ID, content hash, collection ID, and version. Keep page numbers and headings.
3. Extract text page by page. Flag unreadable/scanned pages and say OCR is not supported.
4. Chunk (start ~120–180 tokens, 20–30 overlap, within the embedding model's limit). Keep simple table rows with headers.
5. Compute embeddings and the keyword index **before** the meeting.
6. At question time, combine keyword and semantic rankings (for example reciprocal rank fusion); take about the top 3; tune thresholds on the **development** set only.
7. Return exact excerpts, or a short answer using only the supplied passages. Check that cited IDs belong to the supplied passages.
8. Deleting a file removes its chunks and embeddings. Replacing a file creates a **new version** so old plans are never mixed in.

## 11. FIRST THING TO DO IN A NEW CHAT

Before writing any code:

1. Read `README.md`, `IMPLEMENTATION_PLAN.md`, `PROJECT_STATE.md`, `CHANGES.md`.
2. Ask the user, one question at a time:
   - What is already built or installed? (Show them how to check if they are unsure.)
   - How many days remain, and how many hours per week can the team work?
   - Which Open Decisions (Section 5) can be answered now?
3. Write the answers into `PROJECT_STATE.md`, set the "Current step" there, and **wait for the user to confirm** before starting that step.

## 12. Known limitations (keep honest in the UI and the report)

- Correct transcription does not guarantee a correct answer.
- Similarity scores indicate relevance, not the probability of being correct.
- Tab audio mixes participants; named speaker recognition is out of scope.
- An overlay injected into a shared tab or screen can be seen by other participants.
- General answers have no web verification and are limited by the small model's knowledge.
- Uploaded sources can be outdated or contradictory; show conflicts and dates rather than silently choosing.
- Two seconds is a stretch goal; always report measured numbers, including when the goal is missed.
- API mode sends question text, retrieved document passages, and recent transcript to a third party. Participants must be told, and the overlay must show the active mode.

## 13. Out of scope (do not build unless the user explicitly changes scope)

Zoom/Teams apps, OCR, installers, auto-start services, native messaging, Chrome Web Store publishing, speaker identification, model training, sending audio to any cloud service, and cloud inference by default (API mode is optional and opt-in only).

## 14. Project files

| File | Purpose |
|---|---|
| `README.md` | This brief (the rules and the project definition) |
| `IMPLEMENTATION_PLAN.md` | Step-by-step build plan and copy-paste prompts |
| `PROJECT_STATE.md` | Living context: current step, decisions, what exists. **Update after every change** |
| `CHANGES.md` | Log of every change with undo instructions and git tags |

Suggested folder layout (confirm with the user before creating):

```text
meeting-assistant/
  extension/        popup, service worker, offscreen audio, overlay
  backend/app/      API, sessions, STT, detector, queue, retrieval, answers
  backend/tests/    routing, queue, source, lifecycle tests
  shared/           message schema and example events
  demo-data/        synthetic event plans and reference answers
  evaluation/       development and held-out question sets, results
  docs/             setup, architecture, report, demo checklist
  scripts/          local launcher (start-local.ps1)
```

## 15. Demo script (what must work at the end)

Synthetic test fact (not a real fact): an event plan says "The committee approved 12 stalls for the winter society event."

1. Open Google Meet and the extension; it checks that the local app and model are ready.
2. Select the event-plan collection; click **Start**.
3. A participant asks: "How many stalls did we approve for the winter event?" The overlay shows "The committee approved 12 stalls" with document and page (or the exact excerpt, labeled "Source excerpt").
4. Someone asks: "What is a relational database?" The local model answers briefly, labeled as a general answer.
5. Someone asks for an event fact **not** in the documents. The assistant says the material does not establish the answer, and gives no invented figure.
6. Two questions arrive close together. The second shows as **queued** until the first finishes.

## 16. Optional API-key mode (build ONLY after the local model works)

**Gate:** do not start this until local general answers (plan step 2.9) and local document answers (step 3.6) work and the user confirms. Then follow Phase 3B in `IMPLEMENTATION_PLAN.md`.

**What the user chose:**
- Local model stays the **default**.
- API mode is **opt-in**: the user pastes their own key and picks the provider and model.
- **Speech recognition stays local.** Only text goes to the provider.

**What is sent to the provider in API mode:** the detected question, the retrieved document passages (if any), and a short recent transcript snapshot. **Never audio.** Never the whole document collection.

**Rules:**
- The same model-provider interface serves both modes; the rest of the app does not care which is active.
- The key lives only in the companion app (storage choice is Open Decision D12). Never in extension page code, overlay, logs, git, or screenshots.
- The overlay always shows a badge: **Local** or **Cloud (API)**. A one-time confirmation appears before the first API call of a session, explaining what is sent.
- **No silent switching.** If the API fails (bad key, no credit, rate limit, offline), show a clear message. Offer a button to switch to local; never switch by itself (D14).
- All grounding rules still apply: source-only answers for private facts, abstain when unsupported, documents are data not instructions, no thinking text in the overlay.
- Check the chosen provider's **official docs** for the exact request format, model names, and limits. Do not rely on memory.
- Measure and report API mode **separately** from local mode.
