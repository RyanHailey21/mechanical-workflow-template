# CAD build workflow

Read README.md, then run workflow.py status. project.json selects the active configuration;
status is derived, not copied into another checklist. Read only the files needed for the next deliverable.

Establish manufacturing, purchased/owned hardware, cost, essential interfaces, intended motion
and basic load assumptions before detailed parts. Use the user's requested deliverable stage.
For prototypes, allow declared assumptions during layout; block only affected decisions and releases.
Finish a simplified whole assembly before refining detailed components.

Use existing build123d/FreeCAD MCPs, not another server or standalone CAD subprocess.
Declare component/instance IDs, rigid groups and mates in assembly_spec when creating the assembly.
Do not infer motion relationships from labels at export time. Record supplier/model provenance.

workflow.py build emits affected source/export jobs; pass its manifest to build_project.
Use prepare_assembly or send_to_freecad(assembly_json="@assembly_spec") for mated assemblies.
Read toolchain_status once when starting or deploying tools; do not repeatedly probe a healthy session.

Check changed interfaces and concrete failures. Every extra analysis must name a decision it changes.
Reuse unaffected passes. A timeout is unknown, not pass. After two failed attempts, change the
hypothesis or report the exact blocker. No repeated aggregate-manifold checks on inspection assemblies.
Manufacturing/high-risk requirements remain explicit; prototype mode does not waive necessary safety.

Keep generated files in build/, immutable packages in deliverables/, and obsolete studies in archive/.
Never overwrite a released design to prove tooling. Test generic changes on synthetic examples.
Package readiness does not claim physical testing. Skill: skills/cad-build-workflow/SKILL.md.
