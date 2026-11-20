# Plan history

One line per slice or planning document that closed and was deleted, from
2026-11-14 on (docs/documentation.md: a slice closes by emptying its file). The
text is in git at the commit named — `git show <commit>:docs/plan/<file>`
opens it — and *Last changed* is the file's last commit date. What a closed
slice decided is in the `D-` entries it names; what it left open moved to the
slice or document that owns it before the file was deleted.

| File | What it was | Last changed | Full text at | Decisions it produced or rests on |
|---|---|---|---|---|
| `slice-4.md` | A stop is a place, or says why not | 2026-11-04 | `2a69747` | D-19–D-27 |
| `slice-5.md` | The plan says why, and nothing in it was hand-copied | 2026-11-05 | `2a69747` | D-28, D-30–D-35 |
| `slice-6.md` | The second research worker; milestone 3 closed | 2026-11-08 | `2a69747` | D-36, D-37 |
| `slice-6a.md` | What a day's stop time may contain | 2026-11-05 | `2a69747` | D-38–D-41 |
| `slice-7c.md` | What the contract states, what the run can show; dissolved into 7d, 7e and 7f | 2026-11-10 | `2a69747` | — |
| `slice-7d.md` | An artifact is addressable, §3 collects, three wrong figures go | 2026-11-14 | `2a69747` | D-43–D-48 |
| `slice-7a.md` | The system reviewed and its decisions written down | 2026-11-14 | `2a69747` | D-02e, D-04a |
| `slice-7e.md` | §3.1 resolves what the rider named, §4 proposes stages; closing run `20261114T110140Z-single-day` | 2026-11-14 | `2a69747` | D-49, D-51–D-64 |
| `slice-7b.md` | A break's position read against what is near it; closing run `20261114T144756Z-single-day`, the owner's own request at 15 km/h rather than scenario 1: break and purpose readings reported (the lake meal listed three food places), breaks settled by the agent (no `move` used), three numbered proposals, plan v3 valid; the scenario-1 cluster is shown by `tests/test_stages.py` only | 2026-11-14 | `b3d0d0d` | D-65 |
| `slice-7f.md` | Two decided rules (the checkpoint before research, the spare-time rule), FLW-08/09 and the test suite's layout; closing run `20261115T075629Z-single-day`, Bardo–Świdnica to a 17:00 train: closed `complete`, plan v3, two places declined by name held out of both research plans, its findings slice 8's register | 2026-11-15 | `f13372e` | D-66–D-68 |
| `slice-7.md` | The rider drives the run, and what they say reaches the record; closed for bookkeeping, its tasks answered by passes 1 and 2, 7e, 8 and D-42 | 2026-11-18 | `2b7086d` | D-42 |
| `slice-7g.md` | Development checks, document budgets and the first consolidation: the budget warnings and the line-count method (`tests/repo/test_doc_budget.py`), the skill's commands checked against the parsers, the untracked state summary, the slice-closing rule (docs/documentation.md), the planning load at 96,535 bytes | 2026-11-18 | `2b7086d` | — |
| `slice-8.md` | A second route, `example/single-day-alt.gpx`, and a verdict on every constant fitted to one; two runs driven by the owner (`20261116T120150Z-single-day-alt`, `20261116T161840Z-single-day-alt`), both closed `complete`, the second with one correction after the plan existed; verdicts in docs/plan/slice-9.md, open findings triaged to 8a, 8b, 8c, engineering.md and future.md | 2026-11-16 | `098f48d` | D-69–D-75 |
| `slice-8a.md` | The research funnel and the controlled brief: the claim vocabulary and the floor and cap per candidate, `rank-candidates`, the prefetch, the derived brief, `RiderPreferences` and the services' triggers, the workers' path hook; two runs driven by the owner on route 2 (`20261118T073335Z-single-day-alt`, `20261118T111127Z-single-day-alt`), both closed `complete`; fixes in 0.10.0 and 0.11.0; the four figures kept unfitted; the token baseline handed to slice 9 | 2026-11-18 | `a965f0d` | D-76–D-82; D-62, D-67, D-77–D-80 amended |
| `slice-8b.md` | The settlement as a label, the discovery request as tag groups with a first pass and categories fetched on demand, water answered from supplies and food, and stop lines that name a town; closing run driven by the owner on route 1 (`20261118T172107Z-single-day`, closed `complete`; cache re-checked in `20261118T181259Z-single-day`), whose findings became tasks 10–16, checked by an offline replay; 0.12.0 and 0.13.0; `amenity=fuel` to engineering.md | 2026-11-18 | `d815f94` | D-83, D-84; D-24, D-35, D-53, D-55 amended |
| `slice-8d.md` | Stop placement: the rider's rhythm, one merge of marks, the detour as time, the weight per purpose, backups between stops, the visit's origin and spare time's typed record; closing run driven by the owner on route 2 (`20261120T075846Z-single-day-alt`, closed `complete`), whose six placement findings were built in 0.15.0 and 0.16.0 or decided, checked by offline replays; four research findings to slice 9b, the unexercised checks to slice 8c, what it left out to engineering.md | 2026-11-20 | `13e56fa` | D-85–D-90, A-19, A-20; D-31, D-32, D-63, D-82 superseded; A-12, A-18, D-54, D-67, D-86 amended |
| `docs/executive-summary.md` | The product scope as first proposed (version 0.5), outside docs/plan/, so opened as `git show ef83d47:docs/executive-summary.md`; superseded by docs/vision.md and docs/specification.md; its overnight-suggestion contents (§5.1) moved into R-04 | 2026-11-01 | `ef83d47` | R-04 amended |
| `pass-1.md` | The owner plans a trip by hand against the procedure; findings sent to the slices that fixed them | 2026-11-06 | `2a69747` | — |
| `pass-2.md` | The same track from a heavily constrained request; findings sent on likewise | 2026-11-06 | `2a69747` | — |
| `pass-8b-1.md` | The owner's route 1 run after slice 8b tasks 1–9 (`20261118T172107Z-single-day`), its 25 findings triaged: 8b tasks 10–16, 8c, 8d task 11, 9b, engineering.md | 2026-11-18 | `d815f94` | — |
| `slice-7a-map.md` | Slice 7a task 1's dependency and flow map, frozen at 2026-11-09 | 2026-11-09 | `2a69747` | — |
| `slice-7a-map-dossier.md` | The dossier the 2026-11-08 external review was written from | 2026-11-08 | `2a69747` | — |
| `slice-x.md` | The tasks procedure 1.2v implied, distributed to 7a, 7b, 7d, 7e and 7f | 2026-11-13 | `2a69747` | — |
