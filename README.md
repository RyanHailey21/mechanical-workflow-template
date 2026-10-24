# Reusable CAD build workflow

Start with `python workflow.py status`. This reports the active project, stale/missing builds,
required practical checks and the next action. It runs no CAD or analysis.

## Start a project

```sh
python workflow.py init ../my-project
cd ../my-project
python workflow.py status
```

Set the build contract in requirements.md and project.json before detailed CAD:
manufacturing capability, budget, owned hardware, interfaces, loads/motion, stage and done criteria.
The synthetic coupon is a worked starter; it is not a manufacturing approval.
Use examples/belt-drive for a complete component/instance/mate example.

Keep a single active configuration. project.json references facts and source; it does not accumulate
historical analysis results. Avoid copying completion status into multiple files.

## Iterate

1. Lay out the whole design with simple purchased-part envelopes and explicit coordinate frames.
2. Finish one representative mechanism, including retention, adjustment, fastener and tool access.
3. `python workflow.py build --target coupon` generates only changed constructor source and writes
   build-request.json. Call **build123d MCP build_project** with that manifest's absolute path.
   It executes/exports affected jobs and reuses receipts only when inputs and artifacts match.
4. For a mated assembly, define assembly_spec in the CAD source and call
   `send_to_freecad(assembly_json="@assembly_spec")`. No label-based group reconstruction or
   model-authored GUI repair script is needed. The local FreeCAD addon must be running.
5. Check changed interfaces or observed failures. Record a practical check using
   `python workflow.py record-check practical_review pass --note "Actual observations and file/pose inspected"`.
6. `python workflow.py package prototype-001` copies current outputs into a new immutable package.
   Use `--stage release` for assumption-free release checks. Higher-risk projects must explicitly
   declare their additional acceptance checks; neither mode implies certification.

The build command plans MCP work; it does not secretly run a CAD kernel. The MCP build tool
replaces its live geometry with the last rebuilt model. Use a separate session if preserving an
interactive model matters. Source files must declare imported files in model.inputs so caching is sound.
Never use timestamp-only cache checks.

Use model.inputs for external files and model.depends_on for other model IDs. Selecting an assembly
includes its prerequisites; generated exports are hashed after their producers finish. Set assembly=true
on the root assembly model and set project.json assembly_model to its ID. Packaging then derives
bill-of-materials.json from its registry receipt, and includes editable sources and declared inputs.

## Structure

For renders, animations and PCB/mechanical assembly handoffs, use [PRESENTATION.md](PRESENTATION.md).
It covers native populated-board exports, reusable versus project-specific code, and bounded checks.

- README.md / AGENTS.md: entry point and short operating rules.
- project.json / requirements.md: active facts, decisions, outputs and finite completion criteria.
- cad/: editable constructors; larger projects use parts/, assemblies/ and parameters/ as needed.
- purchased/: supplier records and source geometry, created when needed.
- build/: disposable generated source, exports, receipts and observations.
- deliverables/: versioned print/fabrication/assembly packages, never overwritten.
- notes/ and archive/: physical feedback and superseded studies, created when needed.
- skills/cad-build-workflow/: reusable instructions for other agents.

Do not add empty hierarchy or a database for a small part. Extend model.formats for STEP/STL/3MF or
DXF/SVG as appropriate. Quantities/orientations live with model definitions; assembly quantities and
purchased references come from the component/instance registry.

## Bounded verification

`plan` reports dependencies; `check` evaluates cheap declared numeric contracts.
Assumed dimensions produce provisional layout results. Numeric failures block affected source
generation, not unrelated components. Release blocks unresolved assumptions and required checks.
Manual observations are invalidated only by their listed models changing.
`package` requires current exported file hashes and required practical checks.

No automatic full structural audit, exhaustive motion sweep, or historical study replay.
Physical fit, heating, backlash and durability are recorded from hardware. Timeout/error is unknown.
Do not reopen a passing decision without a relevant change or concrete failure.

## Tooling and portability

Use existing MCP servers pinned in servers.json; no new workflow server is required.
The pinned MCP revisions are published on the listed branches. Install those revisions and restart
your MCP connections; use toolchain_status to confirm activation rather than assuming it from config.
See VALIDATION.md for the bounded test results and MIGRATION.md for adoption into an existing project.
`toolchain_status(expected_revision=..., probe_freecad=true)` distinguishes running and installed
code and performs an optional bounded ping. Config changes alone do not prove a running update.
The build123d exporter and registry use millimetres and pos/quaternion placements.

Sources are project-relative. Machine paths and tokens remain local. init excludes environments,
Git metadata and generated packages and records template provenance. Never inherit example passes.

Run the standard-library suite with `python -m unittest discover -s tests -v`.
CAD integration uses the MCP tools on the synthetic examples; it is separate from routine status.
