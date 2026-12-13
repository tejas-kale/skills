---
name: sql-and-analysis-verify
description: Verify SQL queries, metrics, and backtest results through ordered checks before reporting numbers. Use before signing off on AI-written SQL, analytical findings, beta reads, or backtest outputs.
---

# SQL and analysis verification

Replace line-by-line code reading with fast, ordered checks that catch silent errors (bad filters, wrong grain, join fan-out, fragile thresholds). Run this pass before reporting any analytical number or backtest result.

Stop using this skill once every check below has passed on live query output and any newly discovered gotchas are recorded in the repo's context file.

## 1. Run the ordered SQL checks

Require executed query output on live data. A query that compiles, dry-runs, or returns plausible-looking numbers is unverified until every check below runs in order:

1. **Reconcile one total:** compute the headline total independently from the raw base table without the filters or joins under test, and compare it against your query's total. Account for every gap.
2. **Check every filter literal:** run `SELECT DISTINCT` (or `GROUP BY` with counts) on every string, enum, or status column used in a `WHERE`, `HAVING`, or `CASE` clause. Confirm exact spelling, casing, and nulls against the observed values.
3. **Print the row-count funnel:** count rows after each CTE, filter, and join in sequence. Flag any unexpected drop to zero or row multiplication (join fan-out).
4. **Check grain, metric, and window:** verify uniqueness on the expected primary key at the output grain, confirm numerator and denominator match the brief or metric contract, and check boundary dates (inclusive vs exclusive, timezone, incomplete latest period).

Report the check results as a compact pass/fail table with the observed counts alongside the headline numbers.

**Done when:** all four checks have been executed on live data, every discrepancy is explained or fixed, and the pass/fail table is ready.

## 2. Run sensitivity checks (high-stakes analyses and backtests)

For launches, beta reads, or backtests, perturb the key assumptions and re-run the headline metric:
- shift date windows (for example, drop the first or last day, or exclude an incomplete period);
- nudge score thresholds, cut-offs, or top-K bounds;
- check whether excluding the top 1% of entities or outliers flips the conclusion.

If small variations flip the direction or magnitude of the decision, flag the result as fragile or **inconclusive** rather than reporting a point estimate alone.

**Done when:** at least two relevant perturbations have been run and their effect on the conclusion is reported.

## 3. Trigger a fresh-eyes review (high-stakes outputs)

For high-stakes backtests, launch calls, or numbers shared externally, run an independent verification pass in a **fresh session or subagent** with no prior chat history. Pass only:
- `brief.md` (or the original question and metric contract);
- the final SQL or analysis code and reported numbers;
- access to the underlying tables.

Ask the fresh reviewer to challenge assumptions and independently reproduce the headline numbers from the base tables. Resolve every disagreement before sign-off.

**Done when:** the independent reviewer has reproduced the headline numbers and all flagged assumptions are resolved.

## 4. Fix it where it lives

Whenever a check or user correction uncovers a schema gotcha, deprecated table, non-obvious status literal, or metric rule, update the project's `AGENTS.md` or domain metric contract in the same task so the mistake does not recur.

**Done when:** every newly discovered rule or gotcha from this run is written to the project's context file (or none were found).
