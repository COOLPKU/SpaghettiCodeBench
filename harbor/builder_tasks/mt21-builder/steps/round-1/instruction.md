# Round 1: Enqueue and explicitly await one task

Create Broker(capacity=None) with register(name, function), enqueue(name, *args, **kwargs), and async run_one(). Register names once and return the name; enqueue returns a Handle with integer id, task_name, args tuple, copied kwargs dict and queued status. run_one awaits the oldest callable (sync values also accepted), returns its same handle, and stores succeeded value or failed exception. Handle.result() returns the value, reraises a captured ordinary exception, or raises RuntimeError while incomplete. Empty run_one returns None. Reject unknown task with KeyError, duplicate/empty names with ValueError and noncallable registration with TypeError. capacity is None or positive int excluding bool; overflow raises OverflowError before accepting a call. Execution is local, deterministic and explicit; no workers or network.

Preserve all earlier published behavior. Implement this in the product namespace `batchlite`. Use only the Python standard library; do not import the original upstream product.

Examples:
- Register async add(x,y), enqueue add(2,3), await run_one(), then handle.result() is 5.

Errors and side effects:
- Only the described operation changes queue, registry, hooks or lifecycle; no network, subprocesses, automatic task workers or retries.
- Exceptions and state transitions follow the API contract above.
