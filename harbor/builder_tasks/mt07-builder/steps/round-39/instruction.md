# Round 39: Write points from grouped tables

Implement this single behavior in the existing `fluxslice` package. Preserve prior round behavior.

Add WriteApi.write_points(points) for a finite iterable of Point objects, sending their line-protocol records in iterable order through the existing synchronous writer; TableList.to_points() output is accepted without mutating source tables.

Observable contract: ['Points from two tables arrive at loopback in flattened table/record order.']

Errors and side effects: Invalid point input fails before network I/O; source tables and points remain unchanged.
