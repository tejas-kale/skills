---
name: evals
description: Evals for an LLM application or agent, built from its traces. Use when doing error analysis on LLM outputs, writing or validating an LLM judge, building a golden set or CI for prompts, evaluating RAG, multi-turn chat or tool-calling agents, monitoring an LLM feature in production, deciding whether an LLM change is good enough to ship, or improving an LLM pipeline's accuracy or cost.
---

# Evals

An **eval** says how often an LLM application fails in one named way, and how sure you can be of that number. The method is one loop, **Analyze → Measure → Improve**, run on **traces** of the real system: read traces until its failures stop surprising you, measure only the failures a clearer prompt cannot fix, fix the cheapest thing first, and keep the measurements running so fixes stay fixed.

Distilled from *Evals for AI Engineers* (Shankar and Husain, O'Reilly, 2026). This folder holds `references/` (one file per branch, named in the steps) and `scripts/evalstats.py` (annotator agreement, judge accuracy, corrected success rates with confidence intervals, cascade thresholds; Python 3 standard library only, `--help` on each subcommand).

## Vocabulary

- **Trace**: the complete, ordered record of one request: the query, every LLM message, every tool call with its arguments and result, retrieved documents, the final output, and the prompt and model versions behind them. Judge whole traces: a step can look fine and still cause the failure.
- **Failure mode**: one named, recurring way the system fails, with a one-line Pass/Fail definition and example traces. The set of them is the **taxonomy**, the most important artefact: every evaluator measures one failure mode from it.
- **The three gulfs** decide what a failure needs:
  - *Comprehension*: nobody has looked at enough real inputs and outputs. Read more traces before changing anything.
  - *Specification*: the prompt, a tool description or the tool set never said or allowed what was wanted. Say it. No evaluator.
  - *Generalization*: the instruction is clear and the model still fails on some inputs. Measure the rate, then intervene. Evaluators exist for these.
- **Pass/Fail**: every label and every verdict is binary, one failure mode at a time.
- **First failure**: the most upstream step in a failing trace that went wrong. Later errors are usually its consequences.
- **Saturation**: the point where reading more traces stops producing new kinds of failure. Saturation, not a count, ends reading.
- **Gold labels**: Pass/Fail labels from the domain expert; the ground truth judges are measured against.
- **Judge**: an LLM prompted for a Pass/Fail verdict on one failure mode. Its accuracy is **TPR** (share of real Passes it calls Pass) and **TNR** (share of real Fails it calls Fail), measured once on a held-out test split.
- **Golden set**: a hand-curated set of inputs with reference outputs, run in CI on every change.

## Who decides what

The user, or the domain expert they name, owns taste: what counts as a failure, the open codes, the gold labels, the taxonomy and the ship threshold. You own the legwork: exporting and rendering traces, generating synthetic queries, counting, clustering, writing evaluators, running the statistics, and proposing. Mark every proposal as a proposal until the user accepts it. Generic LLM failure categories ("hallucination", "verbosity", "instruction following") are lenses for reading; the taxonomy comes from the traces that were read.

## Where to start

| Situation | Start at |
|---|---|
| A new LLM feature with no evals | 1 |
| Traces exist, nobody knows how it fails | 2 |
| A taxonomy exists, numbers are needed | 6 |
| A judge exists that nobody has validated | 6, with `references/judges.md` |
| A change to ship (prompt, model, retrieval, tool) | 7 |
| An eval suite exists; CI, monitoring or guardrails are needed | 9 |

From step 1 on, also read the file for the architecture: `references/rag.md` (retrieval), `references/conversations.md` (multi-turn chat and memory), `references/tool-agents.md` (tool calls, agent loops, images, PDFs, long documents, security).

## 1. Frame the system

Write `evals/README.md` with five answers:

1. What the application does, and for whom.
2. Its **autonomy level**: when the agent must ask and when it may act, and which tools change the outside world (send, write, book, pay). Asking too often and acting unasked are both failures, so the level must be decided before anything is labelled.
3. The domain expert whose judgement is ground truth. One trusted person is enough unless the criteria are contested; then see `references/human-labels.md`.
4. The stakes: whether users can catch errors themselves, and what an error costs. Higher stakes buy more rigour at every later step.
5. Logging: whether a complete trace, with prompt and model versions, can be exported for any request. If not, fixing the logging is the first task.

Done when the file answers all five and the user has confirmed the autonomy level and the expert.

## 2. Collect traces

Follow "Collect traces" in `references/error-analysis.md`: about 100 traces covering every feature and kind of input, sampled from production when it exists, otherwise from synthetic queries built through dimensions and tuples and run end to end. Before running synthetic queries, have the user write down what they expect each one to do; the misses expose assumptions. Run a query several times when its failure looks intermittent.

Done when `evals/traces/` holds complete traces with ids, covering every feature and every dimension value, about 100 of them or all that exist.

## 3. Read and open-code

Render the traces so that one reads in under a minute (`references/human-labels.md`, "Review interface"). For each trace the reader records an **open code**, a short free-form note on the first failure with enough context for a teammate, and a Pass/Fail for the whole trace. Read as the user of the application: notice what went wrong; diagnosis and fixes come later.

Your part: render the traces, record the notes verbatim, and pre-flag what code can establish (tool errors, schema violations, empty tool results, step counts, cost) as facts beside the trace, separate from the codes.

Done when at least 20 failing traces are coded and the last 20 traces read added no new kind of failure. While new kinds keep appearing, go back to step 2 for more traces.

## 4. Build the taxonomy

Follow "Axial coding" and "Label and count" in `references/error-analysis.md`: cluster the open codes into failure modes, split any mode whose instances have different causes or fixes, then label every coded trace 0/1 for each mode and count prevalence, sliced by the query dimensions. You may propose the clusters, built only from the user's notes; the user renames, merges and splits them.

Done when `evals/taxonomy.md` gives each mode a name, a one-line Pass/Fail definition and at least two example trace ids, every coded trace has a 0/1 per mode, and the prevalence table exists. Expect two or three rounds of steps 2 to 4.

## 5. Triage by gulf, and fix specification failures now

For each failure mode, check the prompt, the tool descriptions and the tool set: did they actually say or allow what was wanted? A missing tool counts (the user wants to reschedule; only a booking tool exists). In early systems about half the failures are specification failures that a one-line edit removes. Fix those now (`references/improving.md`, "Low effort") and rerun the traces that showed them. What persists after a clear instruction is a generalization failure.

Done when every mode carries the tag `spec` or `gen` with a one-line reason, every `spec` fix has been rerun on its traces, and any `spec` mode that survived its fix has been re-tagged `gen`.

## 6. Build one evaluator per generalization failure

Prefer code wherever the definition is objective: parsing, regex, counting, schema validation, lookups against reference data, executing generated SQL or code against a test environment. Use a judge where the definition needs judgement (tone, faithfulness, completeness, whether a tool call was justified), built with `references/judges.md`: gold labels, a train/dev/test split, prompt iteration on dev, one measurement on test.

Done when each `gen` mode has an evaluator with a recorded check against the gold labels: code evaluators agree with them, each disagreement explained; judges have test-split TPR and TNR stored in `evals/judges/<mode>/` beside the frozen prompt and the pinned model id.

## 7. Measure and decide

Run the evaluators on a fresh, representative sample, never the traces used to build them. For each judge-scored mode, correct the raw pass rate for the judge's errors and bootstrap a 95% interval with `scripts/evalstats.py rate` (method in `references/judges.md`). Get the threshold from the user before they see the numbers, and decide on the lower bound of the interval: a point estimate above the bar with a lower bound below it means more labelled data, a better judge, or a ship-and-monitor call the user makes knowingly. To compare two variants, run both on the same inputs: a pairwise judge (shown both outputs, in both orders) is a cheap way to make early choices; a production change with real user impact deserves an A/B test.

Done when `evals/results/<YYYY-MM-DD>.md` lists, per mode, n, raw rate, corrected rate, interval, threshold and verdict, and the user has made the call.

## 8. Improve, one change at a time

Climb the ladder in `references/improving.md` from the cheapest rung. Each change alters one variable and reruns the same evaluators on the same inputs before and after. It counts when the target mode moves by more than the interval width and no other mode gets worse. A causal story, yours or another agent's, stays a hypothesis until such a change confirms it. Every fix shifts the failure distribution, so after a real change, read fresh traces (step 3).

Done when the target mode meets its threshold on a fresh sample, or the current rung is exhausted and you have named the next rung, with its cost, to the user.

## 9. Keep it running

Follow `references/production.md`: golden set in CI, pinned model versions, sampled production traffic scored with corrected rates, guardrails on the critical path, judge revalidation, and a standing review of a few traces each week.

Done when every failure mode the user wants kept fixed has golden examples running in CI and a production monitor, or a stated reason for neither.

## Rules for every step

- One failure mode per label, per judge and per metric. A combined "is it good?" score cannot say what to fix.
- Binary labels. A 1 to 5 scale is for filtering synthetic data by realism, never for measuring the system.
- Few-shot examples come only from the training split. Golden and test traces stay out of every prompt, the agent's and the judge's.
- Pin exact model versions for the agent and for every judge, and record the prompt version in every trace.
- Every review batch includes random traces that passed every check: evaluators have blind spots, and only reading what they passed finds them.
- Clusters, correlations and explanations an LLM writes are hypotheses. Read at least 20 traces behind one before it becomes a failure mode.
- Cohen's kappa compares two human annotators. A judge against gold labels gets TPR and TNR.
- Report every rate with its n and interval; the interval's width decides whether the number can be acted on.

## Artefacts

Keep the work in `evals/` at the repo root, or where the repo already keeps such work, and say the path. Git is the user's: write files and leave committing to them.

```
evals/
  README.md            the frame (step 1)
  traces/              exported traces, one file each or one JSONL
  codes.csv            trace_id, open code, pass/fail, one 0/1 column per failure mode
  taxonomy.md          per mode: name, definition, gulf tag, example ids, prevalence
  rubrics/<mode>.md    definition, decision rules, Pass/Fail examples, dated change log
  labels/              gold labels with each trace's split (train, dev, test)
  judges/<mode>/       prompt, pinned model id, dev and test TPR/TNR history
  golden/              the CI set, in files apart from every prompt
  results/<date>.md    measurement runs
```
