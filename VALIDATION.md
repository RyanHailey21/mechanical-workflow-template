# Bounded validation — 2026-10-23

## Presentation workflow addition — 2026-10-24

Added `PRESENTATION.md` and README navigation only. It documents native PCB exports, project
adapters versus reusable tools, scratch scenes, provenance and finite presentation checks.
`workflow.py status` still reports the unchanged synthetic starter; no geometry or example passes
were generated. The related EasyEDA branch adds the native export wrapper with four synthetic
tests, TypeScript checking, a distribution build and the existing 36-case execution regression suite.

Scope: reusable workflow/template and MCP tooling only. No robot or PCB sources, released
geometry, manufacturing files or installed MCP configuration were edited.

- Template unit suite: 15 passing tests. Covers affected-only generation, provisional layout versus
  release assumptions, stale/tampered artifacts, protected output paths, immutable packages,
  registry BOM/source inclusion and prerequisite expansion.
- build123d focused suite: 21 passing tests. Covers instance transforms and source preservation,
  registry error rollback/counts, incremental caching and generated dependencies, failure receipts,
  runtime provenance, and direct handoff behavior.
- FreeCAD runtime-status unit test: passed.
- Reusable skill frontmatter/name validation: passed.

One disposable MCP workflow exercised constructor generation, STEP/STL export, unchanged reuse,
parameter-change rebuilding, prototype packaging, instance-derived BOM, and native Assembly
export with a successful solver result. Final GUI delivery was unconfirmed: the receiving FreeCAD
addon reported a navigation drag and timed out its GUI queue after 15 seconds. The solved FCStd
was retained; the tool did not retry or touch an existing document. This is recorded as a receiving
UI limitation, not a successful GUI-open claim. No full CAD rerun was performed to chase it.

The generated-dependency ordering extension is covered by a focused test that submits jobs in
reverse order, changes the upstream source, and confirms both affected jobs rebuild. It was not
followed by another complete CAD run.

No physical fabrication, stress qualification, continuous collision certification or cross-platform
CAD execution is claimed. The existing Windows/Linux template CI remains available for portable
standard-library tests. The tested MCP revisions are now published on the branches in servers.json.
Installation and live activation are separate: confirm the loaded revision with toolchain_status.

