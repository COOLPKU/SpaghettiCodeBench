# Round 15: Register using a module and function name

Add registry.register_module(module_name, module): register each public callable in the supplied module as module_name.attribute; return added ids.

Preserve all earlier published behavior. Implement this in the product namespace `routekit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert r.register_module('fixture', SimpleNamespace(run=fn, label='x')) == ('fixture.run',)
- assert r.operation_ids == ('fixture.run',)

Errors and side effects:
Missing modules raise ModuleNotFoundError, missing operations raise LookupError, invalid registrations and declarations raise ValueError, and signature mismatches raise TypeError. Never mutate request source mappings.
