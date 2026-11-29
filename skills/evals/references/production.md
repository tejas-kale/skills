# CI, monitoring and guardrails

Two roles, both needed. **CI** guards the known: it reruns failure modes already found, on every change, before deployment. **Monitoring** hunts the unknown: it scores live traffic to surface failures nobody anticipated. New failures found in production feed the golden set, so each cycle tightens the next. Providers change models behind unchanged names (one documented case: a task's accuracy fell from 84% to 51% between two months on the same endpoint), which only a standing regression run catches before users do.

## Golden set

A hand-curated set of inputs with reference outputs, run through the agent and the automated evaluators on every proposed change (prompt edit, model swap, new tool). Any failing check fails the build.

Contents:
- the core features;
- one or more examples of every critical failure seen before, as regression tests;
- edge cases from error analysis;
- inputs that exercise each component and path (each tool, the RAG branch, each prompt branch).

Size: start with 20 to 50; mature sets reach 100 to 200. It is purpose-built, not a random sample. Add an example when a new failure mode is confirmed (by error analysis or monitoring), not because more data exists: every example should guard a behaviour you want kept. Audit periodically and retire examples that no longer exercise live code paths.

Checks are reference-based where possible. Examples: a judge confirms tone matches the persona's human-verified reference; a schema validator confirms tool arguments; a lookup confirms the email recipient exists in the client database. Mark LLM-dependent tests as flaky and allow a few reruns, or run each several times.

**Leakage** is the most common way CI silently stops meaning anything: a golden example copied into the agent's few-shot examples or a judge's prompt passes because the model has seen it. Keep the golden set in files apart from all prompt content, and add a check on every commit that diffs golden inputs against prompt files.

A passing CI run is a smoke test: nothing known broke. It says nothing about quality on the traffic CI does not cover.

## Model versions

- Pin exact model versions in the agent and in every judge, in CI and in production. An unversioned alias can move both at once, which makes regressions undiagnosable. (One provider's alias swap made function calls come back as plain text; pinned teams were untouched.)
- Treat an upgrade as a code change through CI. Keep a version-age policy, for example upgrade within six months of a newer version.
- If CI metrics move with no change on your side, suspect provider-side drift and rerun the golden set on the pinned version to confirm.

Upgrade procedure:
1. Run the current prompts through CI on the new model.
2. For prompts that pass, remove the most prescriptive instructions (workarounds for old model limits) and rerun; keep the simpler prompt if quality holds. It is cheaper and sometimes better.
3. For prompts that fail, tell a real regression from a format change the evaluators are oversensitive to.
4. Rerun error analysis on a sample of new-model outputs: new models fix old failures and bring new ones. (A drop-in model update once cost a classifier 10 points on the same prompt; recovering them took rewording and one worked example.)

## Observability

Log for each request, or a representative sample: input and metadata (user, session, flags); every LLM call with prompt, response and reasoning; every tool call with name, arguments, response and error; retrieved documents; the final output; user feedback (ratings, edits, follow-ups); evaluator verdicts. Organise as traces (one request), spans (one step) and sessions (related traces). Have someone read a sample every day; intuition for quality comes from volume of real data.

## Production evaluators

Run five to seven evaluators, code and judges mixed, one per tracked failure mode, on sampled traffic asynchronously after each request: judges are slow and costly, so 1 to 5% of traffic. For each mode compute the corrected success rate and 95% interval (`judges.md`; `scripts/evalstats.py rate`), put them on a dashboard, and alert when an interval crosses its threshold. Batch APIs halve the cost of this offline scoring where offered.

## Guardrails

Guardrails run inside the request, before output reaches the user, so they must be fast and have very low false-positive rates. That rules out judges for most of them (seconds of latency per output). Use deterministic checks that run in milliseconds: regex, JSON Schema validation, allow- and blocklists, length and format checks, parsers (`sqlparse`, `ast.parse`).

- **Categories** most systems need: PII in generated text; output schema (generated SQL parses before it reaches the database); toxicity or safety on the final response; prompt-injection detection on inputs.
- **Layers**: inter-step checks on tool arguments and intermediate context; output checks on the final response.
- **Non-negotiable first**: set fixed thresholds for safety and correctness (block PII in outgoing email, never relaxed) before tunable quality preferences (verbosity).
- **On trigger**, a predefined response: reject with a safe fallback message; retry the call (nondeterminism often yields a clean output); fall back to a simpler model or logic path. Log every trip. Example: invalid SQL → retry once → if still invalid, ask the user to rephrase.
- **Test false positives** on a sample of passing production traces before deploying; keep them below 1%. A guardrail that fires on valid outputs looks to users like a broken product.

## Judge drift

A judge's TPR and TNR decay when the provider updates its model or when the team's idea of correct moves (criteria drift). Pin the judge's model; every few weeks, label a sample of recent production traces and recompute TPR and TNR; if either falls below its bar, update the prompt or examples and revalidate before redeploying; after any change of the judge's model, rerun the full validation.

## The flywheel

Deploy with monitoring → spot a change (dashboard, product metrics) → pull the flagged traces and do error analysis → name the new failure mode → add 5 to 10 examples to the golden set and build an evaluator for it → fix → pass CI → redeploy → watch the rate fall. Example: a new neighbourhood feature confused "West Berkeley" with a non-existent "Berkeley West"; the team added golden examples and a code check against known neighbourhood names, put the valid names in the system prompt, and the rate dropped.

Even an informal weekly loop compounds: read some traces, update the golden set, fix the worst prompt.

## Pitfalls

- A frozen golden set while traffic evolves.
- Conflicting metrics (conciseness against factual accuracy): rank the metrics, safety first, and decide how to trade them before the conflict arrives.
- AI metrics disconnected from product metrics: a fall in task completion may be quality or UX; investigate both, and give a quality cause its own failure mode and evaluator.
- Watching only automated monitors: judges miss subtle failures. Read random traces, not only flagged ones. Engagement dropping while evaluator metrics stay flat means an undetected failure.
