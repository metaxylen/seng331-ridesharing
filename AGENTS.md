# Agent instructions: SENG 331 Ride-Sharing project

Three people share this repo: Alparslan (lead, reviewer), Doruk, Yiğit Burak. Each works with their own AI agent (Claude Code, Codex, Cursor, ...). `PLAN.md` holds the plan; its section 1 (Status Board) is the only place where task status lives.

## 1. Start of every session: sync and identify
Do these before reading code, answering "what is my next task?" or editing anything.

1. **Sync.** Run `git fetch origin`, then:
   - on `main`: `git pull --rebase origin main`;
   - on a feature branch: `git rebase origin/main` (or `git merge origin/main` if the branch is already pushed and shared).
   If the command stops on a conflict or on uncommitted changes, stop and tell your person; never discard their changes. Done when `git status -sb` shows no "behind".
2. **Identify.** Look up `git config user.email` in the identity table below. Work only for the person it maps to. If it is not in the table, ask the person and stop.
3. **Install the commit hook once per clone:** `git config core.hooksPath .githooks`. Check with `git config core.hooksPath` (must print `.githooks`).
4. **Read the board.** Read the Status Board in `PLAN.md`. "What is my next task?" = the person's `TODO` tasks whose dependencies are all `DONE`, earliest due date first.

Sync again (step 1) right before every push and before every claim, so you never push over a teammate's newer work.

Claude Code runs steps 1-2 automatically through `.claude/settings.json` (SessionStart hook); read its output and act on any warning.

### Identity table

| Person | git user.name | git user.email | GitHub username |
|---|---|---|---|
| Alparslan | Alparslan | alpxylene@gmail.com | metaxylen |
| Doruk | Doruk | (pending, set in T0.4D) | DorukSanchezz |
| Yiğit Burak | Yiğit Burak | (pending, set in T0.4Y) | yigitbc |

Each person sets both values in their clone: `git config user.name "<git user.name>"` and `git config user.email "<their email>"`, then writes that email into their own row above before their first commit (task T0.4, the only edit a teammate makes in this file). The commit hook reads this table from the working tree and rejects commits from an email that is not in it.

## 2. Commit messages
Every commit says **who** made it, **which task** it belongs to and **what** changed. The `.githooks/commit-msg` hook enforces this format and rejects anything else.

```
<type>(<task-id>): <what changed, imperative, max 72 chars>

<why, and anything a reviewer must know: 1-5 lines>

Task: <task-id>
By: <person name exactly as in the identity table>
```

- `<type>` is one of `feat` (new behaviour), `fix` (bug fix), `test`, `docs`, `refactor`, `build` (generated outputs, dependencies), `chore` (tooling, repo setup).
- `<task-id>` is the Status Board ID the work belongs to (`T2.1`, `T5.1D`); use `repo` for repo-wide setup that has no task.
- `By:` must match the person that `git config user.email` maps to in the identity table. Agents write the person's name here, never their own.
- The body is required for `feat` and `fix`.
- One logical change per commit: if the subject needs "and", make two commits.
- Status-only commits keep their short form: `plan: claim T2.1 (Doruk)`, `plan: T2.1 REVIEW PR #7 (Doruk)`, `plan: T2.1 DONE PR #7 (Doruk)`. Merge commits made by GitHub are exempt.

Example:

```
feat(T2.1): draw trip times from a lognormal with mean 10, sd 4

Converts mean/sd to the underlying normal (mu, sigma) as in PLAN.md D-2,
because numpy's lognormal takes the normal's parameters.

Task: T2.1
By: Doruk
```

## 3. Claiming and updating a task
- Claim only a task that is `TODO` and owned by your person. Every plain ID in "Depends on" must be `DONE`; an ID with `(stub)` may be `IN PROGRESS` or `REVIEW` at claim time but must be `DONE` before your task moves to `REVIEW`.
- Claim: sync (section 1), set the Status cell to `IN PROGRESS (Name, YYYY-MM-DD)`, commit only `PLAN.md` with `plan: claim <ID> (<Name>)`, push to `main` immediately.
- Push rejected: sync, read the row again. If someone else changed it, undo your edit and tell your person.
- When the person says a task is finished: run that task's "Done when" checks from `PLAN.md` section 9, open a PR from `feat/<name>-<ID>-<topic>` without touching `PLAN.md` in it, then push a separate status-only commit setting `REVIEW (PR #n)`.
- Changes requested on the PR: set it back to `IN PROGRESS (...)`.
- After the PR is merged (always "Create a merge commit"): push a status-only commit `DONE (Name, YYYY-MM-DD, PR #n)`.
- Cannot continue: set `BLOCKED (reason)`. The person will not do it after all: set `TODO` and close the branch.
- Approvals: PRs by Doruk or Yiğit Burak need Alparslan's approval; Alparslan's PRs need Doruk's (or Yiğit Burak's). Never approve or merge your own PR.
- Status values are exactly: `TODO`, `IN PROGRESS (...)`, `REVIEW (...)`, `DONE (...)`, `BLOCKED (...)`. Allowed transitions and the reassignment rule are in `PLAN.md` section 2.
- A commit that only changes Status cells in `PLAN.md` may be pushed straight to `main`. Every other change goes through a pull request.

## 4. Hard rules
- Change only your person's rows in the Status Board. Plan content (owners, due dates, task text) changes only through Alparslan's `plan:` pull request.
- Edit only files your person owns (ownership in `PLAN.md` section 6 and `.github/CODEOWNERS`). If another file needs a change, tell your person.
- The interfaces in `PLAN.md` section 6 are frozen. Changing a signature, dataclass field or `summarize()` key needs Alparslan's written approval.
- `SENG331_RideSharing.ipynb` is generated by `tools/build_notebook.py`: edit `notebook/sections/*.md`, `notebook/cells/*.py` or the module, then rebuild.
- Time unit is minutes everywhere. Random numbers come only from `InputStreams`.
- Run `.venv/bin/python -m pytest -q` and `.venv/bin/ruff check src tests tools` before every PR and paste the output in the PR description.
- History on `main` is append-only: plain pushes, real commit dates, each person under their own identity.
- Read `PLAN.md` section 11 (known pitfalls) before writing model, statistics or plotting code.
- Write everything in the repo in English.
