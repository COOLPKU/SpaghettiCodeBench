# Round 19: Read explicit TOML configuration

load_config_file() reads [tool.isort] values from a TOML file.

Preserve all earlier published behavior. Implement this in the product namespace `isortconfig`. Use only the Python standard library; do not import the original upstream product.

Examples:
- pyproject.toml line_length 91

Errors and side effects:
- ValueError for unsupported file formats.
