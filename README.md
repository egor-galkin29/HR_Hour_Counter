# HR_Hour_Counter

A Python app that tracks employee work hours by task, with a bonus and penalty system.

> 🚧 **Work in progress.** Currently building: bonus and penalty rules engine.

## Implemented so far
- **`Task` model**: a task with a name and its own hourly pay rate.
  Input is validated when a task is created:
  - empty or whitespace-only names → `ValueError`
  - rate not a `Decimal` (e.g. a float) → `TypeError`
  - NaN, infinite, or negative rate → `ValueError`
  - name not a string → `TypeError`
- Each task gets a unique UUID.
- Unit tests for all of the above (pytest).

- **`WorkSegment` model**: one continuous stretch of work on a single task.
  Validated on creation:
  - `task` must be a `Task`; `start`/`end` must be datetimes → `TypeError`
  - `start`/`end` must be timezone-aware (UTC) → `ValueError`
  - `end` must be after `start` (zero-length segments rejected) → `ValueError`
  - Overnight shifts (crossing midnight) are supported.
- `duration()` returns how long the segment lasted (`timedelta`), including overnight shifts.

- **`Employee` model**: name and unique ID (no pay rate; pay belongs to tasks). Names must be non-empty strings.

- **`Shift` model**: one employee's work session, made of one or more
  `WorkSegment`s (stored as an immutable tuple). Segments must be in
  time order and must not overlap; touching segments (task switches)
  are allowed.
    - `worked_time()` returns total time worked (breaks excluded) as a `timedelta`.

- **Timekeeping** (in progress): `ActiveShift` tracks a shift while it is running.
  - `clock_in()` starts a shift for an employee on a task.
  - `pause()` closes the running segment and starts an unpaid break.
  - `resume()` ends the break and starts a new segment, possibly on a different task.
  - `switch_task()` closes the current segment and starts a new one on another task
    (switching to the same task is allowed).
  - `clock_out()` ends the shift and returns a finished `Shift`. Clocking out on a
    break ends the shift when the break started (breaks are unpaid).
  - Invalid actions (e.g. pausing while on break) raise `ShiftStateError`; bad input
    never leaves a half-finished state; any action after clock-out raises `ShiftStateError`

## Planned features
- Pay per task, calculated per minute with `Decimal` (no floating-point money errors)
- Bonuses in money; penalties in points that convert to money weekly
- Running balance with early cash-out
- Audit trail for every adjustment
- Local storage first, cloud sync later

## Tech
Python 3.12+ · pytest · ruff · SQLite (planned)

## Roadmap
- [x] Data models and hour calculation (`Task`, `WorkSegment`, `Employee`, `Shift`)
- [x] Time entries (start/stop, tasks): `ActiveShift` state machine
- [ ] Bonus and penalty rules engine
- [ ] Local persistence + repository interface
- [ ] CLI + reports
- [ ] Tests, README, CI
- [ ] Cloud sync + auth

## Setup
    python3 -m venv .venv
    source .venv/bin/activate
    pip install -e ".[dev]"

## Running tests
    pytest -v

## Design decisions
See [docs/decisions.md](docs/decisions.md).
