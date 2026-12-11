# Round 32: Argument parser

build_parser() defines one positional input path and output options. The input is available as `args.input`; output is available as `args.output` with default `-`, and both `-o PATH` and `--output PATH` must be accepted.

Preserve all earlier published behavior. Implement this in the product namespace `profilerpt`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert args.input=='in.json' and args.output=='out.txt'

Errors and side effects:
- Invalid input raises ValueError where the requirement says so.
- Rendering and filtering do not mutate the caller's report.
