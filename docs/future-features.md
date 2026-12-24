# Design proposals only

None of these contracts, tables or features exist yet. Keep current requests valid and version any incompatible response changes.

## Kerf

Add optional `kerf` defaulting to zero to the optimization request. Define a crosscut as consuming one kerf when it leaves a remainder, with no final pass for an exact fit. Thus two 49-unit pieces from 100 with kerf 2 consume one pass. A single 99-unit piece leaves too little for a full pass under this conservative rule. Confirm shop practices around edge trimming and partial blade overhang before adoption.

First implement a pure fit function, then record per-stock pass counts and exact decimal kerf in a versioned layout. Report useful length, blade loss and remaining offcut separately. Useful utilization excludes kerf. Verify conservation, zero-kerf parity, equality boundaries, single pieces and different cut orders.

## Multiple stock lengths

Introduce `POST /api/v2/optimize` with `stocks: [{length, quantity, cost}]` and explicit objective. Save stock options and per-piece choices with each layout. Start with deterministic candidate selection when opening new stock, breaking ties by cost, waste and stable ID. Scanning k options per opening adds O(nk) work to FFD. Global cost minimization is combinatorial. Compare small examples against exhaustive solutions. Test exhausted quantities, duplicate options, ties and impossible requests with explicit unfilled demand.

## Inventory

Establish ownership first. Model lots, measured offcuts and an append-only movement ledger. Preview plans without writes, then `POST /api/plans/{id}/consume` with an idempotency key and expected lot versions. Lock lots in stable order, recheck availability, deduct and register reusable remnants in one transaction. Return 409 on stale plans. Test simultaneous consumption, retries, rollback and minimum offcut sizes.

## Projects

Introduce user ownership and authorization before saving named projects. Add projects and immutable run snapshots containing input, units, algorithm version, results and creation time. Keep anonymous historical summaries separate. Implement `POST /api/projects` with a name, `GET /api/projects/{id}`, version-checked PATCH and archive, then nested runs. Test ownership boundaries, rename conflicts, archive behavior and reproducible retrieval.

## Assisted input

Add an opt-in `POST /api/input/preview` accepting text and returning a candidate request, units and clarification questions. For “15 pieces of 24 inches and 8 of 36 from 120-inch stock” extract stock 120 and pairs (24,15), (36,8). Require consistent units, use a constrained schema and pass the candidate through the shared validator. Ask for confirmation before optimization. The deterministic engine alone computes results. Store no prompts by default. Test ambiguous quantities, mixed units, malicious instructions, excessive values and provider failures with fixtures.
