# GPX To Trip — Revised Review and Priorities

**Sound component foundations, weaker end-to-end guarantees.** Retain the provisional grades: **code design 7/10, system architecture 6/10, overall 6.5/10**. The recommendations have changed, not the implementation evidence. The main documented weaknesses are unenforced requirements, incompatible/overwritten intermediate artifacts, and publication outside the validated data chain. [cite:1]

**Revised implementation order:** fix known correctness failures → stabilize artifact identity and publication → consolidate rule ownership → simplify models and decision context → optimize workflow. The earlier “canonical concepts first” sequence describes a desirable architecture, not the safest migration order.

## Scope and navigation

This updates the initial review of the supplied `slice-7a-map-dossier.md`. It is not a source-code audit: implementations, class fields/methods, full tests, and real runs were not supplied. **Documented** identifies a dossier finding; **Review** requires implementation verification; **Opportunity** is a proposal. Class counts and conversions alone do not prove redundancy. Original finding IDs are retained or grouped for traceability. [cite:1]

- [Design grades](#design-grades)
- [Delivery priorities](#delivery-priorities)
- [Structural responsibilities](#structural-responsibilities)
- [Data usage](#data-usage)
- [Flow organization](#flow-organization)
- [Other improvements](#other-improvements)
- [Simplification guidelines](#simplification-guidelines)

Inline citations refer to the supplied dossier; section/finding names provide locations within it. Priorities and grades are review judgments, not measured risk or implementation-quality scores.

## Design grades

Scale: 5 = workable but fragile; 7 = sound foundations with material gaps; 9 = consistently enforced and demonstrated guarantees.

| Level | Grade | Assessment and findings | Actionable improvement |
|---|---:|---|---|
| Code-level design | **7/10** | Layered imports, deterministic calculations, strict contracts, and frozen value objects are positive. Possible representation duplication, broad `places` responsibilities, and inconsistent conversion/persistence boundaries weaken cohesion. Field duplication and method/test quality remain unverified. **Evidence:** §B; Appendices 1–2; F1–F2. [cite:1] | Audit fields and conversions before merging classes. Remove copy-only adapters; share authoritative values and rule definitions. Fix unknown-density and duplicate-stop failures under regression tests. Split modules only where distinct responsibilities justify it. |
| System architecture | **6/10** | Deliberate separation of agent judgment from calculation is strong. However, request enforcement, compatible intermediate results, and publication consistency still depend too much on coordinator instructions. **Evidence:** D1–D2; F3–F5; S4–S6; D8. [cite:1] | Expose requirement coverage; reject incompatible inputs; persist schedule revisions; bind validation/report/exports to one plan/evidence snapshot. Replace competing procedural obligations with enforced contracts and concise instructions. |
| Overall | **6.5/10** | Components appear stronger than their integration. Missing future features are not the main deduction; gaps inside the supported workflow are. No new implementation evidence supports changing the previous grade. **Evidence:** Part 6; F6; S3–S6. [cite:1] | Complete the stability gates below before expanding features. Reassess against actual code, regression results, and a reproducible end-to-end run—not counts of classes, checks, or documents. |

## Delivery priorities

Implement small, tested changes rather than a broad model rewrite. Add regression tests with every phase, not as a final cleanup.

| Order | Priority | Deliverable | Acceptance gate |
|---|---|---|---|
| 1 | **P0 — stop known failures** | Fix unknown-as-zero density, unambiguous visit inclusion, and checks for mandatory requirements/locks against available evidence. Represent unresolved mandatory items rather than silently ignoring them. **Targets:** DAT-01/03, FLW-06; F6/S5/D2. [cite:1] | Unknown remains unknown; a visit contributes once; a missing/violated requirement cannot disappear behind internal consistency. Tests reproduce each failure and reject it. |
| 2 | **P1 — stabilize the evidence chain** | Run-managed immutable revisions for schedules and other derived artifacts, exact input references and relevant parameters, and version-bound validation. Generate report facts and export boundaries from the checked snapshot. **Targets:** STR-07/08; FLW-04/05/08/09/10. [cite:1] | Reruns preserve evidence; wrong schedule/stop pairings fail; relevant input changes require revalidation; published figures and GPX boundaries match the checked plan. |
| 3 | **P2 — consolidate rule ownership** | One maintained definition per enforceable rule, shared units/predicates, deterministic dates, duration provenance, and reconciled matcher/override instructions. **Targets:** STR-04/06/09; DAT-07/08/10; OTH-02/03. [cite:1] | No manual synchronization of competing rule definitions; validation still independently recomputes where needed; exploratory/partial results remain distinct from publication-ready results. |
| 4 | **P3 — simplify representations** | Field/conversion audit across place/day/stop models and wrappers. Merge copy-only representations, retain distinct invariants, and generate compact decision-facing views. **Targets:** STR-01/02/03/05; DAT-04/09/11. [cite:1] | Fewer maintained copies/conversions, no provenance or unknown-data loss, and sufficient evidence/trade-offs in each decision context. |
| 5 | **P4 — improve planning efficiency** | Provisional budget before deep research; need-aware service gaps; compatible terrain reuse; bounded trip review and diagnostics. **Targets:** DAT-02/05/06; FLW-01/02/03/07/11; OTH-01/05/06/07. [cite:1] | Demonstrable reduction in repeated work or better coverage without weakening correctness. Automatic staging, refresh, and full corrections remain separate scope decisions. |

P0 need not wait for a complete name resolver: an unresolved requirement can already be exposed and block unqualified success. P1 should extend existing run storage, not introduce a general workflow engine or event-sourcing platform. P2 consolidates the ownership of rules corrected in earlier phases; it does not delay those corrections.

## Structural responsibilities

| ID | Short name | Updated explanation |
|---|---|---|
| STR-01, STR-05 | Refactor by responsibility | **Review; P3.** Inspect `places` and CLI handlers for independently changing policies and duplicated operations. Extract cohesive deterministic logic only; leave agent coordination in the harness. Broad imports alone do not justify module splitting. **Basis:** §B; Appendix 1; §F. [cite:1] |
| STR-02 | Canonical place concepts | **Review; P3.** Compare `Place`, `ResearchCandidate`, `Candidate`, and `MergedCandidate` fields. Prefer authoritative identity/position with composed findings and selection state; merge types that only rename/copy values while retaining distinct evidence/selection semantics. **Basis:** Appendix 2. [cite:1] |
| STR-03 | Minimal day/stop types | **Review; P3.** Retain separate measured spans, computed schedules, and selected itineraries only where invariants differ. Audit wrappers and stop representations for copy-only conversions. Workflow stage alone is not enough justification for another representation. **Basis:** Appendix 2; S4. [cite:1] |
| STR-04 | Calculation versus judgment | **Documented; P2.** Derive dates outside `DayJudgement`; retain discretionary choices and reasons. Derive provisional status from unresolved dependencies while preserving explicit decisions. **Basis:** Part 6 §1/§6; D1. [cite:1] |
| STR-06, STR-09 | One rule definition | **Review/Documented; P2.** Share limit definitions and units without making validation trust previous verdicts. Test dependency direction; the omitted `assemble → schedule` edge is documentation drift, not automatically a bad dependency. **Basis:** §B; Appendix 1; Part 6 §8. [cite:1] |
| STR-07, STR-08 | One persistence/publication path | **Documented; P1.** Replace shell-owned evidence and overwrite conventions with run-managed revisions. Code generates required report sections and calculated facts; the agent supplies narrative rather than re-entering values. **Basis:** F1–F5; S3/S6. [cite:1] |

## Data usage

| ID | Short name | Updated explanation |
|---|---|---|
| DAT-01, DAT-02 | Requirement coverage | **Documented; P0/P4.** Link mandatory stops/locks to satisfied, violated, or unresolved evidence. Treat interests as preference coverage, not automatically hard constraints. Keep local name matching separate from external queries. **Basis:** D2; Part 6 §3; D-19. [cite:1] |
| DAT-03 | Unknown stays unknown | **Documented; P0.** Carry coverage through density eligibility/totals and label known subtotals. Do not turn unknown bins into measured zero or classify guarded defaults/sort keys as defects. **Basis:** F6. [cite:1] |
| DAT-04, DAT-11 | Decision-ready evidence | **Documented/Opportunity; P3.** Research occurrence is not suitability. Serialize supporting/adverse claims, sources, applicability, costs, and unknowns together; record selection reasons separately from utility weights. Preserve shared source origins without confidence scores. **Basis:** §E step 6; D-32/D-41; §F. [cite:1] |
| DAT-05, DAT-06 | Reuse and fuse data | **Opportunity; P4.** Join service gaps to actual needs/arrival context; another category's presence does not prove suitability. Share terrain calculations or compatible caches without requiring a previous inspection command. **Basis:** D-35; §C route-bins row. [cite:1] |
| DAT-07, DAT-08, DAT-10 | Trace calculation inputs | **Documented/Review; P2.** Bind dates, arrivals/hours, visit-duration origins, and speed/rest assumptions to explicit inputs. Verify time-zone/midnight behavior and validation defaults rather than inferring support from class names. **Basis:** D1/D6; Part 6 §6; Appendices 3–4. [cite:1] |
| DAT-09 | One unresolved-item record | **Opportunity; P3.** Link affected days/stops, provisional state, and verification tasks to shared unresolved records, not unrelated flags/lists. Resolving one item must not clear another. **Basis:** §D step 6; S8. [cite:1] |

## Flow organization

| ID | Short name | Updated explanation |
|---|---|---|
| FLW-01, FLW-02 | Preflight before expensive work | **Documented/Opportunity; P4 with P0 guard.** Compare request/route at compatible scopes, then resolve local constraints before research. A multi-day route exceeding a daily maximum is not itself a conflict; unknown data yields an unverifiable result. **Basis:** Part 6 §2–§4. [cite:1] |
| FLW-03 | Budget before research | **Opportunity; P4.** Compute provisional riding/rest time after boundaries are known, target material gaps/reachable visits, and finalize after selection. Keep preliminary and final timing distinguishable. **Basis:** §E step order; Part 6 §5–§6. [cite:1] |
| FLW-04, FLW-05 | Explicit revision compatibility | **Documented; P1.** Persist the first evaluation and rerun on changed inputs. Select exact revisions and compare relevant identities/parameters; “newest” is not a compatibility guarantee. Frozen Python objects do not make persisted files immutable. **Basis:** F1–F5; S3–S4; Appendix 2. [cite:1] |
| FLW-06, FLW-07 | One list, final chronology | **Documented/Review; P0/P4.** Reject duplicate visit inclusion and clarify direct versus matched paths. Verify arrival-changing inputs invalidate hour verdicts; check final ordered stops, not earlier budgets. **Basis:** S5; Part 6 §6. [cite:1] |
| FLW-08, FLW-09, FLW-10 | Publish a checked snapshot | **Documented; P1.** Saving a draft before validation is valid. Bind verdicts to inputs, require adequate evidence context for qualified publication, and generate report facts/GPX boundaries from that plan. **Basis:** D4/D8; S1/S2/S6; Part 6 §8–§9. [cite:1] |
| FLW-11 | Bounded review/correction | **Documented/Opportunity; P4.** Record whole-trip judgment and a small changed-input → affected-step mapping; preserve locks. Do not build a general re-planning engine solely because full corrections are future scope. **Basis:** Part 6 §7/§10; D9. [cite:1] |

## Other improvements

| ID | Short name | Updated explanation |
|---|---|---|
| OTH-01 | Explain policy assumptions | **Opportunity; P4.** Record units/rationale for reach, density, and budget heuristics; test sensitivity on retained runs. Favor understandable policies over unexplained scoring systems. **Basis:** §A; Appendix 4; §F. [cite:1] |
| OTH-02, OTH-03 | Fewer enforceable instructions | **Documented/Review; P2.** Replace manual completion checks with a small completion contract. Reconcile procedure/skill/help scope; distinguish matcher invariants from explicit approved overrides. Generate repeated mechanical instructions where practical. **Basis:** D5/D7; S5. [cite:1] |
| OTH-04 | Tests with every phase | **Opportunity; all phases.** Cover unknown density, requirements, duplicate visits, stale inputs, evidence context, and publication mismatch before broad refactoring. These are supported test targets, not proof of missing tests. **Basis:** F2–F6; S4–S6; D2/D8. [cite:1] |
| OTH-05, OTH-06 | Lightweight observability | **Documented/Opportunity; P4.** Reuse events for diagnostics and retain the extractor if reviews recur. Obtain fields/conversions and sanitized-run evidence before model changes; avoid a monitoring platform for a small CLI. **Basis:** S8; appendix limitations; maintenance section. [cite:1] |
| OTH-07 | Preserve trust boundaries | **Review; throughout.** Keep rider-name matching local and worker ingestion checked; retrieved content is evidence, not instructions. This is a verification target, not a demonstrated vulnerability. **Basis:** D-19; §E worker boundary. [cite:1] |

## Simplification guidelines

These are proposed implementation guidelines, not additional findings or a new rules framework.

- **One owner per fact:** reuse canonical values and identify derived inputs. Decision views may intentionally repeat values, but are generated, not maintained separately.
- **Types earn their place:** retain types for distinct invariants, operations, or meaningful contracts. Conversion alone neither proves redundancy nor justifies separation; copy-only conversions are deletion candidates.
- **Serialize for a decision:** include relevant options, constraints, support/contradictions, cost, and unknowns. “Complete” means sufficient for the step, not the entire run or every raw source.
- **Enforce at the owning boundary:** deterministic rules belong in code, interpretation in the agent, and concise usage in the procedure. Avoid one-off checks scattered across handlers/prompts.
- **Separate policy from constraints:** hard limits, matcher rules, defaults, and recommendations differ. Explicit overrides carry reasons and trigger checks; user hard limits are not quietly overridden.
- **Use a small revision contract:** extend existing storage with exact references and compatibility checks. Prefer explicit dependencies and conservative revalidation to a new framework.
- **Migrate incrementally:** test behavior, change one path/concept at a time, version incompatible serialization, preserve evidence, and remove obsolete adapters/guidance after migration.
