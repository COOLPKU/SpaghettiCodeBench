# Round 27: Merge profile iterables

merge_profiles(profiles) folds an iterable into a new Profile; an empty iterable returns an empty profile.

Preserve all earlier published behavior. Implement this in the product namespace `stackprofile`. Use only the Python standard library; do not import the original upstream product.

Examples:
- merge_profiles(profiles) folds an iterable into a new Profile; an empty iterable returns an empty profile.

Errors and side effects:
Invalid inputs raise ValueError where specified; operations returning trees/profiles do not mutate their input.
