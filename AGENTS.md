# Portable mechanical workflow

Read README.md. project.json is the authority for project facts, assumptions,
frames and contract requirements. CAD constructors consume declared parameters.
Run cheap contracts before geometry. Use existing build123d/FreeCAD MCP servers;
do not add a workflow server. Keep exploratory logs separate from source.
Use stable component IDs and explicit transforms. Check one part/interface/pose
at a time in isolated bounded jobs. Timeout/error is unknown, never a pass.
Keep receipts and exact input/artifact hashes. Do not repeat unaffected passes.
Numeric checks and source reuse do not approve CAD, motion, strength or printing.
Document unresolved hardware assumptions. Never inherit example validation passes.
