---
name: analytical-framing
description: Frame an analytical brief before writing SQL, notebooks, or backtest code. Use before starting a data analysis, beta review, metric investigation, or backtest, or when tables and assumptions are not yet locked down.
---

# Analytical framing

Agree on a one-page **brief** (`brief.md`) before writing analysis or backtest code. Stop using this skill once the user approves the brief; hand off to implementation, and run `sql-and-analysis-verify` before reporting numbers.

Skip this skill for a single-table lookup where the table, grain, and filter values are already specified.

## 1. Inspect the tables first

Read the schemas, sample rows, and any local context files (`AGENTS.md`, metric definitions, vetted queries) for the candidate tables before proposing an approach. Check table grain (what one row represents), date coverage, null rates on key columns, and distinct values on status or category columns you expect to filter on.

Return a concise list of:
- candidate tables and their observed grain and date range;
- ambiguous column meanings or conflicting definitions;
- unresolved questions that change the numbers.

Wait for the user to answer the open questions before drafting the brief.

**Done when:** every candidate table's grain and date range has been inspected directly, and all blocking ambiguities have been put to the user.

## 2. Draft the brief

Write a one-page `brief.md` (in the working directory or the repo's notes folder) covering:

- **Question and decision:** the exact question and the decision it informs. Explicitly allow an **inconclusive** outcome when signal or sample size is insufficient (for example, a short beta window).
- **Population and exclusions:** target entity, eligibility rules, time window, and canonical exclusions (such as internal or test accounts).
- **Metric contract:** numerator, denominator, grain, and canonical join keys.
- **Required evidence:** the concrete outputs needed to settle the decision, and what would falsify the expected conclusion.

**Done when:** `brief.md` fits on one page and states the decision, inconclusive criterion, population, metric contract, and required evidence without placeholders.

## 3. Lock the backtest loop (backtests and models only)

For a backtest, ranking change, or threshold sweep, add a **Locked setup** section to `brief.md` before iterating:

- **Target definition:** exact outcome label and observation window.
- **Temporal split:** train, validation, and holdout date boundaries, with eligible features restricted to information available at prediction time (no future leakage).
- **Evaluation metric:** one primary metric and any guardrail metrics, fixed before tuning.
- **Iteration budget:** what may vary (such as scoring weights or thresholds) and the format of the experiment log to return.

Keep target, split, and metric fixed while iterating; changing any of them requires revising `brief.md` first.

**Done when:** target, temporal split, eligible features, evaluation metric, and iteration budget are locked in `brief.md`.

## 4. Gate and re-scope

Present `brief.md` to the user and wait for explicit approval before writing analysis code.

If exploration later shows the data cannot answer the framed question (missing history, broken join key, insufficient signal), stop and propose a revised `brief.md` rather than substituting an easier question silently.

**Done when:** the user has approved `brief.md` (or a revised brief), and implementation is ready to begin.
