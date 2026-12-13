# Metrics and judges

Steps 6 and 7 of the skill in detail: turning a failure mode into a metric, building and validating an LLM judge, and turning an imperfect judge's verdicts into a success rate you can defend.

## From failure mode to metric

Only generalization failures get evaluators (skill step 5): an evaluator on an underspecified task measures how well the model reads minds.

For each mode, try to design both kinds of metric:

- **Reference-based**: compare the output to a curated correct output for the same input. Strongest when there is one right answer (an extracted field, the WHERE clauses a query must contain) and the backbone of CI.
- **Reference-free**: check properties the output must have, with no gold answer. Runs on unlabelled production traffic, so it powers monitoring.

Reference data grows more valuable as agents take on long, multi-step work, where judges struggle and a labelled outcome is more reliable; curate it as the product matures.

Add **executability** checks where outputs are executable: run generated SQL against a test database, call or simulate the tool, compile the code. They test whether the output works, not whether it looks right.

| Failure mode | Reference-based | Reference-free |
|---|---|---|
| Missing query constraint | Compare the SQL's parse tree to a gold query's WHERE clauses | Parse the SQL; check a filter exists for every constraint in the request |
| Invented tool | Match the tool-call sequence to a reference trace | Every called tool name exists in the registry |
| Incomplete message | Judge: does it contain every required field from the context? | Regex for each mandatory field |
| Wrong tone for persona | Judge's tone label against human-labelled references | Judge: Pass/Fail tone for this persona |
| Ambiguous place resolved wrongly | Resolved location id against the gold region | Geocode the place; check it lies in the user's region |

## Code or judge

**Code** when the definition is objective: parsing (JSON, SQL), regex for required or forbidden content, counting, schema validation, execution without errors, logical checks (asked for pet-friendly, so the output must mention pets). Fast, cheap, deterministic, interpretable.

**Judge** when the definition needs interpretation: tone, faithfulness, helpfulness, justification. One judge per failure mode, on a different LLM call from the application, giving a binary verdict. Known biases: **position** (favouring the first or second of two responses), **verbosity** (favouring longer answers) and **self-enhancement** (favouring outputs of its own model). Pairwise setups need order swapping; every judge needs validation against gold labels.

## The judge prompt

Four parts, each tailored to one failure mode:

1. **Task and single criterion**: not "is this email good?" but "is the tone appropriate for this client persona?"
2. **Pass and Fail definitions**, taken from the taxonomy and rubric. Pass means the failure is absent.
3. **Few-shot examples**: clear Passes and clear Fails from the training split, later borderline ones that dev errors show are needed. Performance often plateaus after one to eight examples; more can hurt.
4. **Structured output**: JSON with `reasoning` (one or two sentences) first and `answer` (`"Pass"` or `"Fail"`) second.

Skeleton:

```
You are evaluating outputs of <application> for one criterion: <criterion>.

Pass: <definition: the failure is absent>
Fail: <definition: the failure is present>
<decision rules from the rubric, if any>
<context the judge needs, e.g. persona definitions, the retrieved documents>

Return JSON: {"reasoning": "<1-2 sentences>", "answer": "Pass" | "Fail"}

Example 1
<input and output>
{"reasoning": "...", "answer": "Fail"}

Example 2
<input and output>
{"reasoning": "...", "answer": "Pass"}

Now evaluate:
<input and output>
```

If a graded scale is unavoidable, give an example for every point on it.

## Gold labels and splits

The judge is a classifier trained by prompt edits, so it overfits like one. Split the gold-labelled traces into three disjoint sets:

| Split | Share | Use |
|---|---|---|
| Train | 10–20% | The only pool few-shot examples come from |
| Dev | 40–45% | Scored after every prompt edit; never shown to the judge |
| Test | 40–45% | Scored once, after the prompt is frozen; never looked at during development |

Dev and test each need 30 to 50 Passes and 30 to 50 Fails, whatever the real prevalence; the imbalance is deliberate and the correction below handles it. That usually means 100 to 200 gold-labelled traces, ideally from one expert (see `human-labels.md`). Record each trace's split in `evals/labels/`.

## Align on dev

1. Write a baseline prompt with the four parts and a few training examples.
2. Run it on every dev trace.
3. Compute TPR (judge Pass among human Pass) and TNR (judge Fail among human Fail): `scripts/evalstats.py judge`. These two, not precision and recall, map onto the two ways a pass-rate estimate goes wrong: missing real passes and passing real fails.
4. Read every false Pass and false Fail for ambiguous wording and missing edge cases.
5. Edit: sharpen the definitions, swap in more telling examples, and add traces for any dev failure pattern the training split lacks (to train, for the next round).
6. Repeat until TPR and TNR are stable and good enough, typically above 90% each; lean towards TNR where a missed failure costs more than a false alarm.

Iterate by hand before reaching for an optimiser such as DSPy: it builds intuition, and sometimes shows a gold label was wrong. When alignment stalls: use a more capable model, split the criterion into smaller judges, or add more varied, trustworthy training examples.

Check the judge's own noise: run it three to five times on the same traces at temperature above 0. Reasoning may vary; a flipping verdict marks a criterion that needs more definition or examples.

## Measure on test, then correct

Freeze the prompt and pinned model, run on the test split once, and record TPR and TNR. Then estimate the true pass rate of the system on new, unlabelled traces:

1. Run the judge on m new traces; k pass. Raw rate p = k / m.
2. Correct for judge error (Rogan–Gladen): θ = (p + TNR − 1) / (TPR + TNR − 1), clipped to [0, 1].
3. If TPR + TNR − 1 is below about 0.05 the judge is near chance and the correction is meaningless: improve the judge.
4. Bootstrap a 95% interval: resample the test pairs (and the new batch), recompute TPR, TNR and θ each time, take the 2.5th and 97.5th percentiles.

`scripts/evalstats.py rate --test <test.csv> --human <col> --judge <col> --batch <batch.csv> --pred <col> --threshold <bar>` does all four. The open-source `judgy` package (numpy only) implements the same estimator.

What moves the result:
- The correction removes the bias; judge errors mostly widen the interval.
- Low TNR (judge passes real failures) inflates the raw rate; low TPR deflates it.
- Raising TPR narrows the interval most: with TNR = 1 the estimate is p / TPR, so a small TPR amplifies every wobble.
- Both below about 0.7: the interval is too wide to conclude anything.

## Ship decision

Compare the interval, not the point, to the user's threshold. θ = 0.87 with [0.81, 0.93] against a bar of 0.85: if 81% would harm users, collect more test labels or improve the judge until the interval tightens; if the feature is low-stakes, the user may ship and monitor. [0.85, 0.89] clears the bar even in the worst case.

## Several outputs per input

When the system returns candidates (completions, documents, suggestions):
- **Pass@k** (Success@k): share of inputs where at least one of the top k is correct.
- **Precision@k**: share of the top k that are correct. **Recall@k**: share of all correct items found in the top k.
- **Semantic closeness**: cosine similarity of output embeddings to a reference.
- **Diversity**: average pairwise cosine similarity over a chosen set of pairs (lower is more diverse). Choose the pairs to match the concern: today's suggestion against the past week's, not all pairs.

## Pitfalls

- No examples in the judge prompt: no grounding for the decision boundary.
- Several criteria in one judge verdict: ambiguous and undiagnosable. Split them.
- Skipping alignment because the judge "just works": true only for generic criteria such as sentiment polarity. Product-specific criteria have to be taught.
- Leakage: a trace used as a few-shot example also scored in dev or test. Reporting dev accuracy as the judge's accuracy is the same mistake.
- Labels from people, or LLMs, without context on the application.
- Never revisiting: production drifts, models update, criteria evolve. Relabel a few fresh traces regularly (weekly while things move), recompute TPR and TNR, check the interval stays tight, and add new failure examples to all three splits.
