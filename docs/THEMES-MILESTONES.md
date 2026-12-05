# Dynamic themes: milestones and gates

Classic remains the default until the M5 QA gate passes. Only one shell engine
and one notification server may run at a time. The dynamic reference pack is a
format example, not one of the six finished themes.

The milestone names and their order are the plan's, and M1 is *engine and runtime*:
the gate that starts a shell. Part 1 builds everything a shell would need to start
with — the decision, the pack format, the CLI, the records, the assets policy — and
builds none of the shell. So the foundation is listed as M0 below rather than
folded into M1: a milestone whose gate is "start the dynamic shell" cannot be
ticked by a part that ships no surface, and ticking it would be the exact kind of
claim this file exists to prevent.

| Milestone | Scope | Acceptance gate |
| --- | --- | --- |
| M0 | Foundations (Part 1) | The architecture, pack schema, CLI and records exist and are tested; the suite passes; the assets policy is written. **Met** — see `docs/PART-REPORT-T1.md`. It proves nothing about a running shell |
| M1 | Engine and runtime (Part 2) | Start the dynamic shell and load validated tokens; switching and rollback are verified on a live session. |
| M2 | Shared surfaces (Parts 3 and 4) | Required surfaces and service adapters run, support keyboard access, and pass their live and automated tests. |
| M3 | Six themes (Part 5) | Each pack passes validation and its screenshot-parity checklist; no theme counts as done until that checklist is complete. |
| M4 | System integration and sounds (Part 6) | Compositor, applications, wallpapers and generated sounds apply and roll back together; assets satisfy the legal policy. |
| M5 | Settings, installer, QA (Part 7) | Settings and installer flows, accessibility, upgrade, rollback and live QA pass; only then reconsider the default engine. |

Live compositor and shell behaviour cannot be established by offline tests alone.
Track unresolved integration claims in `docs/UNVERIFIED.md` and do not promote a
milestone based only on the presence of a skeleton.

M1 is **not met**, but the reason changed in Part 2. It is no longer that the
skeleton is missing: everything behind the guard now builds and runs — the
components, the motion helpers and the theme runtime load in a real Qt engine
offscreen, and the guard is the last four-line file standing between that and a
session. It is that M1 asks for switching and rollback *on a live session*, and
the entry point is still guarded because `SurfaceWindow.qml` needs
`WlrLayershell`, an attached object only a compositor can supply. Removing the
guard without that compositor would replace a clear refusal with a crash. So the
M0 line above is still the only one this part ticks, and it ticks it for documents
and tests; `docs/PART-REPORT-T2.md` states the same limit in its acceptance table.
