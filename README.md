# Recruitment-Candidate-Workflow

# Task 01: Candidate workflow (recruitment portal, simulated)

## Tools
- Python 3 standard library (`csv`, `json`, `sqlite3`, `datetime`)
- SQLite for the schema and permission triggers
- Mermaid for the workflow diagram
- AI assistant (Claude) for help with design and code

**Data:** all input and test data is synthetic (fictional practice data from the course, plus made-up test IDs).

## Run
`python3 run.py` (Python 3.8+, no packages). It rewrites the two CSVs in `output/`.

## Workflow

```mermaid
stateDiagram-v2
    [*] --> draft
    draft --> pending: candidate submit
    pending --> open: recruiter start_review
    pending --> closed: candidate withdraw / recruiter reject
    open --> closed: candidate withdraw / recruiter close
    closed --> [*]
```

| State | Candidate sees | Candidate can | Recruiter sees | Recruiter can | Viewer |
|---|---|---|---|---|---|
| draft | Not submitted | submit | Hidden | nothing | Hidden |
| pending | Submitted | withdraw | Awaiting review | start_review, reject | read |
| open | Under review | withdraw | In review | close | read |
| closed | Closed | nothing | Closed | nothing | read |

Candidates act only on their own applications. The visibility columns are design rules for the application layer; the database does not enforce reading rights.

## Schema (`schema.sql`, SQLite)

- `users`: identity and actor role.
- `applications`: owner, current status, submission time.
- `transitions`: the permission matrix.
- `application_events`: append-only history. Inserting an event is the only way to change status.

## Original to output
1. `input/practice-data.csv` (unchanged copy, 24 rows, 5 fields).
2. Check for missing values, unknown values, duplicate IDs and non-ISO dates.
3. `output/applications_checked.csv`: original values plus `recruiter_actions` (what that row's `reviewer_role` may do), `import_result` and `notes`.

The practice rows are checked, not loaded into the database: they have no candidate ID and no usable date.

## Assumptions and decisions
- `pending` means submitted and awaiting review; `open` means under review. The inputs don't define either.
- `draft` is a state I added. It does not occur in the practice data.
- `reviewer_role` is read as the reviewer's permission level: `recruiter` can act, `viewer` is read-only.
- `role` (owner, agent, requester) is preserved but not used for permissions, because nothing says how it relates to candidates.
- `closed` is final. Reapplying needs a new application.
- `CAND-*`, `REC-1`, `VIEW-1` and `SYN-1` are synthetic test examples.
- `mock-input.json` holds the same 24 records as the CSV, so only the CSV is processed.

## Limitations
- All 24 `submitted_date` values are placeholders (`Submitted Date N`), although the dictionary says ISO date/time. They are flagged, not replaced.
- There is no close reason field; withdraw, reject and close are told apart by the event's `action`.
- There is no login, API or UI. The caller's `actor_id` is trusted, so a real server must take it from an authenticated session.
- Tests run on an in-memory SQLite database, not under concurrent load.

## Evidence
See `output/validation-results.csv` and `output/run-log.txt`.
