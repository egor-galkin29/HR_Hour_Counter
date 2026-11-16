# HR_Hour_Counter

A Python app that tracks employee work hours by task, with a bonus and penalty system.

> 🚧 **Work in progress.** Currently building the core data models.

## Planned features
- Clock in/out with pause (unpaid breaks) and task switching mid-shift
- Pay per task, calculated per minute with `Decimal` (no floating-point money errors)
- Bonuses in money; penalties in points that convert to money weekly
- Running balance with early cash-out
- Audit trail for every adjustment
- Local storage first, cloud sync later

## Tech
Python 3.12 · pytest · ruff · SQLite (planned)

## Roadmap
- [ ] Data models and hour calculation
- [ ] Time entries (start/stop, tasks)
- [ ] Bonus and penalty rules engine
- [ ] Local persistence + repository interface
- [ ] CLI + reports
- [ ] Tests, README, CI
- [ ] Cloud sync + auth

## Design decisions
See [docs/decisions.md](docs/decisions.md).
