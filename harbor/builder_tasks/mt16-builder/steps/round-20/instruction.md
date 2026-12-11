# Round 20: Read explicit JSON configuration

load_config_file() reads a JSON object of settings with the same normalization as TOML.

Preserve all earlier published behavior. Implement this in the product namespace `isortconfig`. Use only the Python standard library; do not import the original upstream product.

Examples:
- isort.json line_length 99

Errors and side effects:
- ValueError for unsupported file formats.
