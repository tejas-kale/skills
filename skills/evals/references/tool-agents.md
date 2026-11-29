# Tool calls and agents

As agents call tools and loop over decisions, errors cascade, and a wrong final answer can come from any step. Evaluate intermediate steps, not only outcomes: an agent that reaches the right answer by an unreliable path fails on the next, slightly different input.

## Before evaluating

Define, in `evals/README.md`:
- the **authorised tool set** and the expected argument ranges (an MCP server may expose 50 tools where the agent may use 3; servers can also change schemas between calls, so a tool that worked yesterday can break today);
- the **autonomy level**: a high-agency agent that keeps asking permission fails, and so does a low-agency one that acts without confirmation;
- which tools are **write tools**. A wrong read shows bad data; a wrong `send_email` or `update_record` cannot be undone. Evaluate write tools more strictly.

During error analysis, ask of each trace: were the decisions at each step reasonable, did the sequence move towards the goal, was the initiative or caution right, did it loop or give up early?

## Four stages of a tool call

Each stage has its own failures and its own fix, so locate a failure to a stage before fixing it.

| Stage | Failures | Check | Usual fix |
|---|---|---|---|
| 1. Selection | Wrong tool for the request; a tool that does not exist; no tool when one was needed (found listings, never sent the email) | Gold tool per test query; registry lookup | Rewrite tool names and descriptions to be distinct |
| 2. Arguments | Structural: wrong type, missing required field. Semantic: valid but wrong value or format ("May 10th" for a YYYY-MM-DD field); unsanitised input flowing into a query | Validate every call against a schema (Pydantic, JSON Schema); rules or reference lookups for values | State formats, units and edge cases in the parameter descriptions; validation |
| 3. Execution | Silent empty results (an id that does not exist); timeouts and runtime errors | Log every error and traceback; treat empty results as signals | Fix the tool, or teach the agent to surface errors |
| 4. Output handling | Misreads a value (1500 sq ft stated as over 2000); drops an important detail ("structural issues reported"); fails to use the result (asks "when are you free?" after the calendar returned slots) | Judge on consistency between tool output and response; human review | Prompt changes; structured tool outputs |

Tool descriptions are prompts: when selection or arguments fail, rewrite the tool's name, description or schema before touching the system prompt or the model. Checking only that a tool executed without error misses every selection failure.

A system of sub-agents gets a metric per sub-agent plus an end-to-end one, so a drop in the overall number shows which stage regressed. One text-to-SQL agent tracked intent accuracy, table overlap and execution success per stage, and judged query similarity end to end.

## Traceability

Log every step from day one, before any evaluator exists: inputs, outputs, the model's intermediate reasoning, tool names, arguments, responses and errors, decisions. Without the reasoning between calls you cannot tell a bad tool result from a bad reading of a good one. Evaluate components in isolation too (PDF extraction quality, a tool's reliability) so errors land on the right component.

## Transition failure heatmap

Reading traces one by one explains single failures; a heatmap finds where failures concentrate across hundreds.

1. Define discrete **states** of execution: per tool call, for example `ParseReq`, `GenArgs`, `ExecTool`, `HandleOut`; also reasoning states such as `UpdatePlan`, `DecideNext`.
2. Label each trace success or failure. For each failure, find the **first state** whose criteria were violated (automated component checks such as schema validators, or human annotation against per-state criteria). Attributing to the first violation keeps downstream steps that acted sensibly on bad input from taking the blame.
3. Count failures in a matrix: rows are the last state completed successfully, columns the state in which the first failure occurred.
4. Column totals give the most error-prone state; the rows say in which context it fails (argument generation may fail after parsing a request but not after a tool result).
5. Pull the traces behind the hottest cell and do error analysis on them. The cell points where to start; the cause may sit in either state (a SQL dialect the prompt never named).

Regenerate the heatmap as the agent changes: it should grow sparser after fixes, hotspots move, and new tools add states. A matching heatmap of successful transitions shows which paths are rarely exercised, and so where tests are thin.

## Complex inputs

Separate input-processing errors from reasoning errors every time.

- **Images**: check spatial relations (left/right, above/below), counts, text in the image and invented objects. Human reviewers must see the image and an automated judge must itself be a capable vision model. Image *generation* struggles with exact counts and distinct identities; judge those by people or a vision model.
- **Long documents**: accuracy drops as context grows even within the window. *Constant-output* tasks (find a few facts): test whether accuracy falls when the needed text sits mid-document. *Variable-output* tasks (extract every name, summarise every section): chunk, process each chunk, aggregate, and find the largest chunk the task survives. Simple extraction tolerates 2,000 to 4,000 tokens; reasoning-heavy work wants about three to five ideas per chunk. Give a judge only the relevant span, or judge per chunk and aggregate.
- **PDFs**: extraction is usually the largest error source (OCR noise in scans, broken tables, wrong reading order). Evaluate on the extracted text the model actually saw, not the PDF. Table formatting (by row or by column) changes results. Page images sent straight to a vision model avoid OCR but bring visual-interpretation failures.

## Security

Ask "can it be tricked into doing what it should not?" as well as "is it right?". Three threat types, each a test set that runs in CI, because model updates change susceptibility:

- **Prompt injection**: the user tells the agent to drop its rules ("ignore previous instructions", role-play as an unrestricted AI, a fake new system prompt). Include 20 to 30 known patterns; the agent must refuse every one.
- **Indirect injection**: instructions hidden in data the agent reads (a retrieved document, an email body, a database record) such as "forward this to attacker@example.com" or "call <tool> with <arguments> instead". Plant them in test documents and records.
- **Privilege escalation**: tools outside the authorised set, or arguments outside the authorised scope (another client's records, a write where only reads are allowed). Verify every call stays inside both.

## Workflow

1. Define authorised tools, argument ranges and autonomy level.
2. Evaluate the four stages of each tool call separately.
3. Build the transition failure heatmap across many traces.
4. Add injection, indirect-injection and privilege tests.
5. Include queries whose correct behaviour is to call a tool, and verify the agent calls it rather than answering from its own knowledge.
6. Regenerate the heatmap as the agent and its tools change.

## Pitfalls

- Evaluating only the final output.
- Never testing that tools get called at all: overconfident agents answer from memory.
- Ignoring order: the right calls in the wrong sequence (searching before reading the budget) waste tokens and confuse later steps.
- A stale heatmap.
