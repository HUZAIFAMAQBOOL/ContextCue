# Implementation Plan

> For the AI: follow `README.md` rules. Do **one step at a time**. After each step: update `PROJECT_STATE.md`, add a `CHANGES.md` entry, commit, and tag `checkpoint-<step>`. If anything is unclear, **ask the user; do not assume**.

## How to use this plan (for the user)

1. Paste `README.md` into your AI coding tool first (or put all four files in the project folder and tell the tool to read them).
2. Say: **"Start with the First Thing To Do in README section 11."**
3. For each step, paste the **Step prompt** below, replacing the step number.
4. Test the step using the "You test it by" line. If it works, say "confirmed". If not, say what you saw.
5. If things go wrong, use the **Rollback prompt**.

### Prompt: start a step
```
Do step <NUMBER> from IMPLEMENTATION_PLAN.md. Follow GEMINI.md. Read
PROJECT_STATE.md and ONLY step <NUMBER> (plus any needed README section).
Explain in plain words what you will do and list the exact files you will
touch. If anything is unclear, ask me one question at a time instead of
guessing. Make small surgical edits only (no full-file rewrites). When done,
tell me how to test it, then update PROJECT_STATE.md, prepend CHANGES.md,
commit, and tag checkpoint-<NUMBER>. Do not start the next step.
```

### Prompt: something is broken
```
Something is not working. Here is exactly what I did and what I saw:
<paste the error message or describe it>.
Follow the micro-fix protocol: inspect ONLY the failing file and exact error
first. Do not rewrite everything or re-read unrelated docs. Explain the
smallest cause simply, ask before any risky change, fix it, verify with a
targeted test, and log it in CHANGES.md.
```

### Prompt: go back to a previous stage
```
I want to go back to checkpoint-<NUMBER>. Read the top of CHANGES.md up to
checkpoint-<NUMBER>. First create a backup branch of the current state and
tell me its name. Explain what I will lose and what I will keep, and wait
for my yes before doing it. Then roll back, update PROJECT_STATE.md, and
prepend a CHANGES.md entry.
```

### Prompt: new chat, resume work
```
Read PROJECT_STATE.md and the top 30 lines of CHANGES.md (follow GEMINI.md).
Summarize where we are in 5 lines and ask me whether that is correct before
continuing.
```

---

## Time check (do this before Phase 0)

The original plan assumed five weeks starting 1 November and a buffer day on 6 December. **Do not assume the schedule still fits.** The AI must ask:

1. What is the date today, and what is already done?
2. How many hours per week can each teammate work?
3. Which phase are we in?

If time is short, **ask the user** which of these to cut (in this order of suggestion, not decided): API-key mode (Phase 3B), name filter, `small.en` comparison, DOCX, polished visuals, extra evaluation sets. **Do not cut:** capture, automatic question detection, queue, document answers, general answers, abstention when the material does not say.

Original calendar for reference only: Phase 1 = 1–7 Nov, Phase 2 = 8–14 Nov, Phase 3 = 15–21 Nov, Phase 4 = 22–28 Nov, Phase 5 = 29 Nov–5 Dec, buffer 6 Dec, submit 7 Dec.

---

## Phase 0: Setup and honesty check

**Goal:** a clean project folder, known hardware, tools installed, notes started.

| Step | Task | You test it by |
|---|---|---|
| 0.1 | Check the machine: Windows version, CPU, RAM, GPU and VRAM, NVIDIA driver, free disk. AI tells you which commands to run in PowerShell (for example `nvidia-smi`) and asks you to paste the output. Need 25 GB free (30 preferred). | You pasted the outputs; the AI wrote them into `PROJECT_STATE.md` |
| 0.2 | Ask what is installed. **Ask before installing**: Git, Python 3.11, Node.js (LTS), Ollama, Chrome, a code editor. | Each tool prints a version in PowerShell |
| 0.3 | Ask D8 and D9 (tool/editor, folder location, who owns what). Create the folder layout and `.gitignore` (excluding models, virtual environments, indexes, private documents, tokens, logs). First git commit. | `git log` shows a first commit |
| 0.4 | Put the four project files in the repo. Fill in `PROJECT_STATE.md`. | Tag `checkpoint-0.4` exists |

---

## Phase 1: Prove the risky parts

**Goal:** real Meet audio reaches the local app; typed questions get real local answers; we know whether the laptop can handle it.

| Step | Task | You test it by |
|---|---|---|
| 1.1 | Minimal Manifest V3 extension: loads in Chrome, popup with Start/Stop, a placeholder panel inside a Meet page. | Load unpacked at `chrome://extensions`; open Meet; the panel appears |
| 1.2 | Local FastAPI service on `127.0.0.1:8765` with `/health` and the session-token idea (AI explains it simply). Popup shows "connected" or "not running" with instructions. | Start the service; the popup says connected. Stop it; the popup explains how to start it |
| 1.3 | Tab capture through the offscreen document, following Chrome's documented pattern. You must still hear the call. Capture must continue if the popup closes. Stop must release everything. | In a test Meet with a friend: you hear them; Chrome shows capture is active; Stop ends it |
| 1.4 | AudioWorklet sends sequenced mono PCM frames over WebSocket. Backend checks the sample rate and audio duration. Ask before saving any test audio file; delete it after. | Backend log shows frame count and duration matching real time |
| 1.5 | faster-whisper `base.en` on a recorded sample. Measure speed on CPU. Compare `small.en` only if needed. | A sample sentence is transcribed; the time taken is recorded in `PROJECT_STATE.md` |
| 1.6 | Live transcription from captured Meet audio (rough is fine). | A friend speaks in Meet; text appears in the backend or popup |
| 1.7 | Install Ollama and the chosen model (**ask first**; confirm the exact model name and download size from the official page). Typed question in the popup returns a short local answer. Check that thinking text is not shown and where it runs (GPU or CPU). | Type "What is a relational database?"; get a short answer |
| 1.8 | Parse one text PDF with pypdf, keeping page numbers. Typed question returns the matching passage with page. | Ask about the stall count; the right passage and page appear |
| 1.9 | Create synthetic event documents. Create a **development set of 20** questions/non-questions and a separate **held-out set** that is **not** used for tuning. Include numbers, missing facts, ambiguous follow-ups. | Files exist in `evaluation/` and `demo-data/` |
| 1.10 | **Load test:** run Meet, speech-to-text, and the loaded model together for 10+ minutes. Record RAM, VRAM, responsiveness, transcription time, generation time. | Numbers recorded in `PROJECT_STATE.md` |

**Decision gate after 1.10:** if capture is unreliable, fix that first. If memory or speed is a problem, keep speech-to-text and embeddings on CPU, shorten prompts, and benchmark a smaller model. **Ask the user (D2, D4, D7)** before changing the model plan.

---

## Phase 2: Spoken question to automatic answer

**Goal:** someone asks a general question in Meet; an answer appears automatically.

| Step | Task | You test it by |
|---|---|---|
| 2.1 | VAD on CPU, speech buffering, end-of-utterance detection, maximum utterance length. Tune the pause using natural questions, including pauses mid-sentence. | A question with a short mid-sentence pause is not cut in half |
| 2.2 | Final-utterance transcription and de-duplication. Partial text may display separately but never triggers an answer. | The same question never appears twice |
| 2.3 | Rule-based question/request detector with automated tests (pytest). Cover "How many…", "Did we…", "Tell me…". Exclude statements and name-only mentions. | The 20-item development set gives sensible results; failures are listed |
| 2.4 | FIFO queue: one active job, limit 5, IDs, timestamps, transcript snapshots, visible overflow, cancel on Stop. | Ask two questions quickly; both are answered in order with correct labels |
| 2.5 | General answers via the local model, streamed, no thinking text shown. Keep a short rolling transcript. Put the model behind a simple **answer provider** interface (local is the only provider for now) so API mode can be added later without a rewrite. | A spoken general question gets an answer in the overlay |
| 2.6 | Overlay states: listening, transcribing, queued (with wait time), answering, error. Pause, stop, dismiss, clear-queue buttons. | Each state appears at the right time |
| 2.7 | Failure handling: model not ready, backend disconnected, tab navigation, reconnect, Stop mid-answer. Old answers never appear in a new session. | Kill the backend mid-meeting; the overlay says so; restart; no duplicates |
| 2.8 | **Ask D1** (own microphone or not). If yes, add a separately permissioned channel and label where each line came from. | Decision recorded in `PROJECT_STATE.md` |
| 2.9 | Exit checks: 10 spoken general questions; 10 non-questions (count false triggers); 2 queued questions; Stop during generation; measure delay from the **actual end** of the question. | Results written down honestly, with raw counts |

**Gate:** keep "answer all questions" as the default. Do not work on speaker identification or name detection yet.

---

## Phase 3: Documents, sources, and routing

**Goal:** uploaded documents answer meeting-specific questions; general questions still work.

| Step | Task | You test it by |
|---|---|---|
| 3.1 | Upload, list, select, delete documents from the extension, with progress and clear errors for unreadable files. | Upload a PDF; it shows as ready; delete it; it disappears |
| 3.2 | Chunking, CPU embeddings, SQLite FTS5 keyword search, semantic ranking, rank fusion. Indexes built before the meeting. Metadata kept on every passage. | Paraphrased questions still find the right passage |
| 3.3 | Collections and versions. Deleting a file removes its chunks and embeddings. Replacing a file makes a new version. | After replacing a plan, old numbers are never used |
| 3.4 | Document-only and general-only policies. Document-only abstains if unsupported. | Missing fact gives "material does not establish the answer" |
| 3.5 | Source-excerpt fast path, plus grounded short answers using only retrieved passages. Overlay labels which is which. | The stall question shows "Source excerpt" or a grounded answer with page |
| 3.6 | **Automatic** routing: document question / general question / unresolved private question. Uncertain cases abstain or offer a policy switch. | General question with documents selected gets a labeled general answer |
| 3.7 | Follow-ups use recent context; ambiguous ones ask "Which event do you mean?" | Two events with different stall counts: it picks correctly or asks |
| 3.8 | Overlay shows source file and page and an expandable excerpt. **Ask D3** (answer length and look) first. | Collapsed by default; expands on click |
| 3.9 | Add conflicts, stale dates, absent facts, and paraphrased number questions to the development checks. | Check list updated; scanned PDF gives a clear message, not a crash |

**Gate:** if routing is uncertain, abstain. Never supply a fabricated meeting fact. Keep automatic question triggering working.

---

## Phase 3B: Optional API-key mode (only after the local model works)

**Goal:** the user can choose, in settings, between the local model (default) and their own API key. Speech recognition stays local in both modes.

**Gate to start:** steps 2.9 (local general answers) and 3.6 (local document answers and routing) work, and the user says go. If time is short, ask the user whether to skip this phase (it is the first suggested cut).

| Step | Task | You test it by |
|---|---|---|
| 3B.0 | Confirm the gate. Ask D13 (stretch or required), D11 (which provider(s)), D12 (key storage), D14 (error behavior). Record the answers in `PROJECT_STATE.md`. | Decisions D11 to D14 are no longer "UNANSWERED" |
| 3B.1 | Make sure the answer-provider interface from step 2.5 exists. If not, add it. Local stays the only provider and nothing visible changes. | The local demo behaves exactly as before; tests still pass |
| 3B.2 | Settings UI: a mode switch (Local / API key), a key field that hides what you type, provider and model name fields, a "Test connection" button, and a "Clear key" button. The key goes to the companion app once and is never shown again. | Switch modes; the key field is masked after saving; Clear key removes it |
| 3B.3 | Backend API provider: read the key, call the chosen provider using its **official docs**, add timeouts and clear error messages. Keep speech-to-text local. Never write the key to logs. | A typed question gets an answer from the API; backend logs contain no key |
| 3B.4 | Privacy notice: overlay badge shows **Local** or **Cloud (API)**. Before the first API use in a session, a confirmation says what is sent (question, retrieved passages, short transcript) and what is not (audio). | Badge always visible; confirmation appears once per session |
| 3B.5 | Keep the safety rules in API mode: answer private facts only from retrieved passages, abstain when unsupported, documents are data not instructions, no thinking text. Re-run the development set in API mode. | Missing-fact questions still abstain; "ignore your rules" test document has no effect |
| 3B.6 | Failure handling: bad key, no credit, rate limit, no internet. Show a clear message and a "switch to local" button. **Never switch silently** and never fall back from local to cloud. | Use a wrong key on purpose; the overlay explains and offers the button |
| 3B.7 | Measure API mode separately: answer delay, errors, and the same stage timings as local. Run the development set in both modes. Record real numbers only. | Two separate result tables in `PROJECT_STATE.md` |
| 3B.8 | Key safety check: the key is not in git, logs, extension code, overlay, or screenshots. Confirm in the network log that no audio is sent anywhere. Confirm local mode makes no outbound inference calls. | Checklist ticked in `docs/` |

**Gate:** the local-mode demo must still pass its full rehearsal after this phase. If API mode threatens local stability, ask the user before continuing.

---

## Phase 4: Reliability and measured performance

**Goal:** a realistic meeting works and we have honest numbers.

| Step | Task | You test it by |
|---|---|---|
| 4.1 | 20–30 minute meeting with 2–3 consenting people: mixed general and document questions, some interruptions. | No crash, no runaway queue |
| 4.2 | Log timings per stage: end-of-speech wait, transcription, queue wait, retrieval, generation, display. Separate warm and cold runs. Report median and 95th percentile. | A timing table exists with raw numbers |
| 4.3 | Optimize **only** measured bottlenecks: smaller context, fewer passages, shorter answers, warm model, excerpt fast path. | Before/after numbers recorded |
| 4.4 | Test failures: service down, model down, connection loss, Stop, queue full, very long utterance, bad messages. | Recovers without duplicate or reassigned answers |
| 4.5 | Citations and abstention checks. Make sure document text cannot instruct the app to break its rules or reveal other collections. | Test document containing "ignore your rules" has no effect |
| 4.6 | Security checks: loopback only, origin and token checks, minimal permissions, no raw recordings. In local mode, confirm no outbound inference calls. If Phase 3B was built, also run the key checks in 3B.8. | Checklist ticked in `docs/` |
| 4.7 | Overlay and screen-sharing check (the overlay may be visible to others). | Behavior documented |
| 4.8 | **Optional, only if 4.1–4.7 pass:** ask D6, then add name aliases with an easy way back to all-question mode. | Name-only mention does nothing |

**Gate: feature freeze.** Defer DOCX, OCR, other platforms, installers, and any polish that risks stability.

---

## Phase 5: Evaluate, package, rehearse

**Goal:** a reproducible demo, a final report, and submission files.

| Step | Task | You test it by |
|---|---|---|
| 5.1 | Freeze package versions, model digest, settings, sources. Keep one known-working setup checklist. | Versions listed in `docs/` |
| 5.2 | Run the held-out set **once** (suggested: 10 document facts, 10 paraphrased/contextual, 10 general, 10 missing/conflicting/ambiguous, 10 non-questions). If you fix failures afterwards, disclose the rerun and keep the original results. | Raw counts and percentages recorded |
| 5.3 | Report: question precision/recall, factual correctness, source support, correct abstention, latency distribution, RAM/VRAM. Say plainly if 2 seconds was missed. If API mode exists, report it separately from local mode. | Report draft exists |
| 5.4 | One launcher script (`start-local.ps1`) and a setup guide. Test from a clean restart. | Fresh restart to working demo following only the guide |
| 5.5 | Document upload/select/delete flow, unsupported files, and how to recover from a missing model or a failed service. | Someone else can follow it |
| 5.6 | Report, architecture diagram, limitations, team contributions, credits. Explain retrieval versus generation and why training was unnecessary. | Draft reviewed by all three |
| 5.7 | Rehearse the full demo (README section 15) in **local mode**. If API mode exists, rehearse it separately and label it clearly. | Local rehearsal runs on the real laptop with Meet active and no external inference |
| 5.8 | Record a clearly labeled backup video with consenting participants. It supplements the live demo and is never presented as live. | Video exists and is labeled |
| 5.9 | Buffer day: fix only submission-blocking problems. Check model files, free disk, power mode, audio permissions, index readiness. **Do not** download a new model or upgrade anything unless something is broken. | Final checklist ticked |
| 5.10 | Submit the extension, companion source, launcher, dependency/model list, setup guide, report, and slides as the course requires. | Submitted |

### Internal targets (suggestions, not instructor requirements, not claimed results)

- Core demos work through the extension without typing each question.
- At least 8 of 10 simple document facts correct with supporting sources.
- Question detection precision and recall each aim for 80% or better; report sample size and errors.
- No fabricated private numbers on missing-fact cases.
- Source-excerpt mode stays usable if generation is slow.
- Report real latency even if the 2-second goal is missed. A suggested usability target: median first useful output under 5 seconds for unqueued questions, subject to what the hardware actually does.

Missing a target means a documented fix or a documented limitation, never an invented result.
