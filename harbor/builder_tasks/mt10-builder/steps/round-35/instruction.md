# Round 35: CLI output file

main routes output to the requested path when -o is supplied.

Preserve all earlier published behavior. Implement this in the product namespace `profilerpt`. Use only the Python standard library; do not import the original upstream product.

Examples:
- assert main([str(p),'-o',str(out)])==0 and out.exists()

Errors and side effects:
- Invalid input raises ValueError where the requirement says so.
- Rendering and filtering do not mutate the caller's report.
