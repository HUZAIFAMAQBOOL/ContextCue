# Team Git & Branching Workflow (4 People: Ubuntu + Windows 11)

This guide explains how to turn this folder into a shared Git repository later and let all 4 teammates work independently without stepping on each other's files.

## 1. Suggested Module Ownership (Avoid Merge Conflicts)

Each person owns a clean folder boundary and communicates through `shared/protocol.md`:

| Member | Suggested Branch Name | Primary Folders Owned |
|---|---|---|
| Person 1 | `feat/extension-capture` | `extension/src/background/`, `extension/src/offscreen/`, `extension/public/` |
| Person 2 (Ubuntu CPU) | `feat/extension-ui-or-backend-core` | `extension/src/popup/`, `extension/src/content/` *(or `backend/app/api/`, `backend/app/sessions/`)* |
| Person 3 | `feat/audio-stt-queue` | `backend/app/audio/`, `backend/app/detection/`, `backend/tests/` |
| Person 4 | `feat/rag-providers-eval` | `backend/app/retrieval/`, `backend/app/providers/`, `demo-data/`, `evaluation/` |

*(Adjust who takes which row once your team agrees in Decision D9.)*

## 2. Initializing the Repository Later (One-Time Setup)

When you are ready to push to GitHub/GitLab:

```bash
# Run from the project root folder
git init -b main
git config core.fileMode false   # Important on Ubuntu when accessing a Windows NTFS drive
git add .
git commit -m "chore: initial project structure and shared protocol"
```

Then connect your remote repository and push `main`:

```bash
git remote add origin <YOUR_REPO_URL>
git push -u origin main
```

## 3. Daily Branch Workflow (4 Independent Branches)

1. **Create your branch once from `main`:**
   ```bash
   git checkout main
   git pull origin main
   git checkout -b feat/<your-part>
   ```
2. **Work only inside your owned folders** and keep `shared/protocol.md` updated if a message shape changes.
3. **Commit small working steps** and push your branch:
   ```bash
   git status
   git add <files-you-changed>
   git commit -m "feat: short description of step"
   git push -u origin feat/<your-part>
   ```
4. **Open a Pull Request (PR)** into `main`. Merge only after teammate review and approval.
5. **Stay up to date** after another teammate merges to `main`:
   ```bash
   git checkout main
   git pull origin main
   git checkout feat/<your-part>
   git merge main
   ```

## 4. Cross-OS Safety Rules (Ubuntu + Windows 11)

- `.gitattributes` keeps LF line endings automatically so Windows and Ubuntu do not create fake full-file diffs.
- **Never commit** `.env`, `.venv/`, `extension/node_modules/`, `extension/dist/`, downloaded models, SQLite `.db` files, or private documents (`.gitignore` already blocks these).
- Keep the default config lightweight so every teammate can test on **CPU only** as well as on GPU machines.
