# Mated mechanism example

Synthetic geometry only. Run `python workflow.py --root examples/belt-drive build` from the template.
Pass the returned manifest to build123d `build_project`. Then call
`send_to_freecad(assembly_json="@assembly_spec")` while this model is live.
If a cached build skipped execution, use `execute_file` on the generated source first.

The instance graph contains one support and two pulley instances, in three rigid groups.
Two revolutes support an equal-radius Belt mate. BOM quantity is derived from the two instances,
not separately typed. This example demonstrates modeling/transfer, not a printable belt-drive product.
