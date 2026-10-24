# CAD presentation and mixed PCB/mechanical assemblies

Keep project poses, component mapping and input identities beside presentation recipes.
Keep reusable exporters and renderers in tools/. Store disposable meshes/frames in ignored build
directories and final media in a versioned deliverables directory. Preserve established filenames
when reorganizing an existing project; update navigation rather than breaking CAD imports.

For populated PCBs, export native STEP and OBJ/materials before considering placement-derived
package approximations. EasyEDA's `export_populated_pcb_3d` provides both formats using the current
document's expected UUID. Its height-generated fallback is distinct from a vendor-backed model.
Retain native exports, source identity, coordinate transform and limitations in the scene receipt.
Do not assume STEP and OBJ use the same Z origin. OBJ is often faster for rendering than importing
and retessellating a detailed STEP assembly.

Render a scratch scene. Never save presentation poses/materials into the finished design.
Materials, camera views and overrides are scene data, not hard-coded assumptions about part size
or designator names in a reusable renderer. Preserve supplied component geometry and mates.

Bounded completion: confirm required objects and framing once, confirm protected source hashes,
and decode the final media. Correct a concrete defect if found; do not rerun DRC/FEM/motion analysis
for a presentation-only change. Test new exporter wrappers with a fake native API and binary fixtures,
not repeated exports or edits of finished hardware. Report installed versus running tool status.
