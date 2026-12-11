# Round 31: Report profile tree costs

profile_report(profile, **options) reports the profile's tree using tree_report behavior.

Preserve all earlier published behavior. Implement this in the product namespace `stackprofile`. Use only the Python standard library; do not import the original upstream product.

Examples:
- profile_report(profile, **options) reports the profile's tree using tree_report behavior.

Errors and side effects:
Invalid inputs raise ValueError where specified; operations returning trees/profiles do not mutate their input.
