# Design Decisions — HR_Hour_Counter

A short record of key design choices and why they were made.
Status: **Decided**, **Temporary** (revisit later), or **Open**.

---

## Architecture

### D1. Layered structure, one responsibility per part — Decided
Parts: `models`, `timekeeping`, `payroll`, `rules`, `storage`, `config`, `reports`, `cli`.
Dependencies point inward toward `models`. Business logic depends on the storage *interface*, never on a concrete storage class.
**Why:** each part has one reason to change, can be tested alone, and storage can move to the cloud without touching logic.

### D2. Repository interface for storage — Decided
JSON first, then SQLite, later cloud. The interface includes `update()` from day one, even before the edit feature exists.
**Why:** swapping storage is a one-class change; edits later won't require changing the interface.

---

## Data model

### D3. Shifts are made of work segments — Decided
A `Shift` holds a list of `WorkSegment`s (task, start, end; stored in UTC).
- Pause (freeze) closes the current segment; resume opens a new one.
- Switching task mid-shift = close the segment, open a new one with the new task.
- Worked time = sum of segments. Breaks are the gaps between segments.

**Why:** one concept covers both breaks and task switching.
**Rejected:** shift + list of breaks (awkward with task switches); pure event log (over-engineering for now).

### D4. Pay rate belongs to the task — Decided
Hourly pay only, with a rate per `Task` (e.g. homework pays less than a personal project). `Employee` has no rate.
Pay is per minute, using `Decimal`, rounded once at the end.

### D5. Every record has a UUID; calculated totals are never stored — Decided
Hours, pay and balance are always computed from the raw records.
**Why:** makes the edit feature (planned after the CLI) cheap: editing a record automatically fixes every total.
**Exception:** weekly penalties are snapshotted at week close (see D11), so history stays fixed.

### D6. Staff and task rates hardcoded for the prototype — Temporary
Kept in one module (e.g. `seed_data.py`) so moving to `config/staff.toml` later is a one-file change. Revisit before building the edit feature. Fake data only.

### D12. A `WorkSegment` is always complete (`end` is required) — Decided
`WorkSegment.end` is a required `datetime`, never `None`. A segment that is still running is not a `WorkSegment` yet: the timekeeping layer keeps track of the open start time and creates the `WorkSegment` only when the segment ends.
**Why:** the model stays simple, and duration/pay math never has to handle a missing end. A forgotten clock-out becomes a timekeeping problem, not a data-model problem.
**Rejected:** `end: datetime | None` (one class for running and finished segments, but every calculation would need a `None` check).

### D13. A `Shift` is complete, ordered and overlap-free — Decided
`Shift` holds an `employee` and a **tuple** of `WorkSegment`s (not a list: `frozen=True` does not stop a list from being changed after validation).
- A shift must have **at least one** segment; an empty shift is rejected.
- Segments must be in time order and must not overlap. One rule checks both: for each pair of neighbors, `next.start >= previous.end`. Touching segments (`next.start == previous.end`, e.g. a task switch) are allowed.
- Like `WorkSegment` (D12), a `Shift` is a complete record; a shift in progress lives in the timekeeping layer.

**Why:** worked time is the sum of the segments, so an overlap would count the same minutes twice and overpay. The normal clock-in/out flow can't create overlaps, but edits, stored data and bugs can, so the model checks anyway (defense in depth). Out-of-order input means a bug upstream, so it is rejected rather than silently fixed.
**Rejected:** sorting segments inside `Shift` (hides bugs and needs a workaround in a frozen dataclass); allowing empty shifts.

---

## Timekeeping

### D14. A shift in progress is a mutable `ActiveShift` state machine — Decided
`timekeeping.py` has a regular (not frozen) dataclass `ActiveShift` holding the employee, a list of finished `WorkSegment`s, and the current task and start time (both `None` while on break).
- States: clocked out (no `ActiveShift` exists), working, on break.
- Allowed moves: clock in → working; working → pause / switch task / clock out; on break → resume / clock out. Any other action raises an error.
- `clock_out()` returns a frozen `Shift`. Clocking out while on break ends the shift at the end of the last segment (breaks are unpaid, D10).
- Every method takes `now: datetime` as a parameter instead of calling `datetime.now()` (injected clock), so tests are repeatable.
- The state holds only plain fields, so it can be saved between CLI runs in roadmap step 4.

**Why:** all transition rules live in one readable class; records are mutable only while in progress and frozen once finished.
**Rejected:** frozen state + pure functions (cleaner, but more boilerplate and forgetting `state = ...` silently loses an action); event log (already rejected in D3).

### D15. Switching to the same task is allowed — Decided
`switch_task()` to the task the employee is already on is not an error: it closes the current segment and opens a new one with the same task at the same moment. The CLI (roadmap step 5) will show a warning ("you are already on this task") instead of blocking the action.
**Why:** it is harmless (pay is the same) and the employee is never blocked by an error for a simple action; user feedback belongs in the interface layer, not the model.
**Trade-off accepted:** the shift may contain extra touching segments with the same task.
**Rejected:** raising `ValueError` (cleaner data, but treats a harmless action as an error).

### D16. Actions are atomic: validate first, then change state — Decided
Every `ActiveShift` method does all checks that can fail before changing any field. Example: `switch_task()` checks the task type before closing the current segment, so a bad input never leaves the employee stuck on break.
**Why:** an action either fully happens or doesn't happen at all; no half-finished state.

### D17. A clocked-out `ActiveShift` rejects every action — Decided
`ActiveShift` has a `closed` flag declared with `field(default=False, init=False)`, so nobody can create a shift that is already closed. `clock_out()` sets it only after the `Shift` was built successfully (atomic, D16). Every public method first calls the private helper `_require_open()`, which raises `ShiftStateError("Shift is already clocked out")`.
**Why:** before this fix, a second `clock_out()` returned the same `Shift` again, so once saved the same hours would be paid twice; `pause()`, `resume()` and `switch_task()` also still worked. The class now protects itself instead of trusting the CLI (defense in depth).
**Rejected:** clearing the state on clock-out (fails by accident, with the wrong error type and misleading messages); leaving it to the caller (one CLI bug means double pay).

### D18. Forgotten clock-out while working: auto clock-out, flagged for review — Decided (threshold Open)
If a work segment is still running longer than a configurable max shift length after clock-in (e.g. 12 h), the startup catch-up (D11) clocks the shift out at clock-in + max length and marks it as needing review. Payroll skips flagged shifts until a manager approves or edits them; the approval or edit is logged with a reason and timestamp (audit trail, D7).
**Why:** nobody is paid for hours they didn't work, nothing is changed silently, and every correction is traceable.
**Rejected:** plain auto clock-out (pays up to the limit even if the employee left early); blocking the next clock-in until the employee enters the real end time (relies on honesty and blocks work).
**When:** the auto clock-out is built in roadmap step 4 (it needs storage); the manager review comes with the edit feature.
---

## Money, points and balance

### D7. Bonuses are money, penalties are points — Decided
Separate types: `Adjustment` (`Decimal` money) and `PenaltyPoints` (`int`).
Bonuses hit the balance **as soon as they are earned**.
**Why:** the type system prevents ever adding dollars to points by mistake.

### D8. Points reset weekly; money penalty at a threshold — Decided (amounts Open)
- Weeks start Monday (configurable).
- Employees cannot choose between points and a money deduction.
- When a week's points reach the threshold, a money penalty applies; each point above the threshold adds an extra deduction.
- The penalty lands on the following week's balance.
  Example: 6 points in the week of Nov 9 → −$10, so the employee starts the week of Nov 16 at −$10.
- Threshold, base penalty and per-extra-point rate: **Open**.

### D9. Running balance with early cash-out — Decided
`balance = earnings + bonuses − money penalties − payouts`
- The balance can go negative; the employee works back to positive.
- Cash-out is a `Payout` record, with no limit on frequency.
- A cash-out **can never exceed the current balance**; no cash-out at all while the balance is zero or negative (input validation).

### D11. Week close is a snapshot, run as an idempotent catch-up — Decided
When the program starts, it finds every finished week that hasn't been closed yet and closes it:
- converts that week's points into a money penalty `Adjustment` with a reason (e.g. "week of Nov 9: 6 pts → −$10"),
- stores a `WeekClose` record so the same week is never closed twice (idempotent: running it again changes nothing).

The same catch-up step applies the break → clock-out rule (D10) and the forgotten clock-out rule (D18).
**Why:** payroll history must not change when the rules config changes later; gives a real audit trail.
**Rejected:** computing penalties on the fly every time (simpler, but editing the rules would silently rewrite past weeks).

---

## Breaks

### D10. Breaks are unpaid; a long break becomes a clock-out — Decided (threshold Open)
Because breaks are unpaid, forgetting to resume costs nothing. A break longer than a configurable threshold (e.g. 3 hours) is treated as a clock-out at the moment the break started.

---

## Configuration

### D19. Rules config is a TOML file read with `tomllib` — Decided
Rule settings (penalty threshold and amounts from D8, the thresholds from D10 and D18, later bonus rules) live in one TOML file, e.g. `config/rules.toml`, read with Python's built-in `tomllib`.
- Money is read with `parse_float=Decimal`, so it never passes through `float`.
- The loaded config is validated like any other input (types, no negative amounts, required keys present); a bad config stops the program with a clear error instead of running with wrong rules.

**Why:** no new dependency (built into Python 3.11+); comments can explain each number (useful for audits); same format as `pyproject.toml`. The program only reads its rules, so `tomllib` being read-only is fine.
**Rejected:** JSON (no comments; used for storage instead, D2); YAML (needs PyYAML, loose syntax surprises such as `no` becoming `false`).

---

## Open decisions
- Penalty threshold, base penalty, per-extra-point rate
- Break → clock-out threshold
- Max shift length for the auto clock-out (D18)
- Overtime (postponed)
- "Minimum 1 hour paid" rule: per shift, per day or per pay period? Keep configurable

## Planned later
- Edit feature: after roadmap step 5 (CLI); edits to closed or paid weeks create correction adjustments rather than changing history
- Auth: hashed PIN per employee (roadmap step 7)
- CLI warning when switching to the task the employee is already on (D15)
- Manager review of auto-clocked-out shifts (D18): together with the edit feature
