# Mechanical workflow template

A project-local source of truth and executable numeric contracts. Standard-library
Python 3.11+; no service, MCP server, database or Python dependencies required.
The bundled coupon is synthetic. No robot dimensions or hardware claims are included.

## Start

```sh
git clone https://github.com/RyanHailey21/mechanical-workflow-template.git
cd mechanical-workflow-template
python workflow.py init ../my-project
cd ../my-project
python workflow.py check
python workflow.py plan
python workflow.py generate coupon
python -m unittest discover -s tests -v
```

init refuses existing destinations and excludes Git metadata, environments and
artifacts. Your project owns its copied scripts; record the template commit used
and update deliberately. Replace the synthetic facts, constructor and tests.
Use uv run --python 3.12 python in place of python if you manage Python with uv.

## Declare before building

project.json is the authority. project.schema.json describes the structural format;
the runner enforces references, units, cycles, finite numbers and model parameters.
Facts contain value, unit, status and source. documented means a nominal source exists,
not that hardware was measured. assumed blocks dependent contracts and CAD generation.
Derived sum/sub/min/max expressions refer to facts by ID. Contracts compare named
values with eq/ge/le and a named tolerance. Models map source placeholders to facts
and explicit units. Manual checks record work beyond numeric coverage.

Define frames, mating faces, purchased hardware, screw stacks, insert entry,
driver access and swept clearances where relevant. Keep unresolved dimensions
explicit. Do not add checks unrelated to the deliverable.

## Execute with existing servers

Use the build123d and FreeCAD forks pinned in servers.json. Installation instructions
are in each fork's docs/portable-workflow.md. FreeCAD is separately installed; set
FREECAD_MCP_EXECUTABLE to a literal executable path when autodiscovery is ambiguous.
Paths are local configuration, not committed machine-specific settings.

1. check: cheap numeric contracts. Exit 0 pass, 1 failed/blocked, 2 configuration error.
2. plan: dependency fingerprints select affected contracts and source generation.
3. generate MODEL: write a standalone constructor and source-hash manifest.
4. Call build123d cad_capabilities, then execute_file on the generated file in a fresh
   session. Save its receipt. Export the named result immediately in the same session.
5. Call export_bundle on the saved STEP. It uses isolated workers and immutable jobs.
6. Call FreeCAD cad_capabilities and diagnose_saved_assembly on that STEP. Save the
   reports. Compare identity through explicit mappings, validity, counts, bounds,
   volume and any required transforms. Start with one representative interface.
7. Keep all evidence beside the exact artifacts. Add project-specific motion,
   access, slice and physical checks before claiming a manufacturing release.

Both servers emit cad-evidence/1 envelopes on saved-file jobs. Paths within the
job are relative; moving a whole job preserves its hash checks. evidence.py verifies
those hashes without CAD and compares component metrics through an explicit map.
Do not equate source reuse with CAD validity. A STEP job cannot establish script
provenance on its own; keep the actual execute/export sequence as evidence.

Timeouts/crashes are unknown. Missing capabilities are unsupported. Stop after two
failed repairs unless new evidence changes the approach. Never refresh hashes to
make stale results look current. Do not rerun unchanged expensive checks.

## Tests and portability

GitHub Actions runs the generic tests on Windows and Linux. CAD/FreeCAD integration
requires installed kernels and is intentionally separate. The arm-specific clean
checkout integration harness and its results stay in the arm project, not here.
See servers.json for pinned forks. A passing template test is not a print approval.
