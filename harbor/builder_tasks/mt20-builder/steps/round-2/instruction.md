# Round 2: Qualify an identifier with its controller

Add qualify_operation_id(operation): when router_controller is a nonempty string, prefix a bare operation name; keep already dotted ids unchanged.

Preserve all earlier published behavior. Implement this in the product namespace `routekit`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert qualify_operation_id(SimpleNamespace(operation_id='show', router_controller='pets')) == 'pets.show'
- assert qualify_operation_id(SimpleNamespace(operation_id='pets.show', router_controller='x')) == 'pets.show'
- assert qualify_operation_id(SimpleNamespace(operation_id='show',router_controller=None)) == 'show'

Errors and side effects:
Missing modules raise ModuleNotFoundError, missing operations raise LookupError, invalid registrations and declarations raise ValueError, and signature mismatches raise TypeError. Never mutate request source mappings.
