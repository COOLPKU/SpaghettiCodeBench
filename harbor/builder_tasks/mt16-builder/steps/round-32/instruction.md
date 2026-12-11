# Round 32: Discover configuration by filename

discover_config() finds a supported configuration file in the starting directory.

Preserve all earlier published behavior. Implement this in the product namespace `isortconfig`. Use only the Python standard library; do not import the original upstream product.

Examples:
- pyproject.toml in the directory

Errors and side effects:
- Returns None when no configuration file is found.
