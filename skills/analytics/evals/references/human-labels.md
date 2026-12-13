# Human labels and review

Who labels, how to get several people to label consistently, and the tooling and sampling that keep human review cheap enough to happen every week.

## One expert or several

A single **benevolent dictator**, one domain expert whose judgement is final, is the fastest route and enough when: the team trusts that person, the criteria sit inside their expertise, and the labelling volume fits one person. Examples: a psychologist for a mental-health assistant, a support director for a support bot, the founder in a small startup. Reviewing traces with them draws out preferences they could not state upfront, and makes them a champion of the product.

Avoid the convenient proxy (the developer, their manager) unless their judgement truly reflects users; a solo developer is the expert by default and should check assumptions against real user feedback.

Use several annotators when the domain exceeds one person, the criteria are contested among stakeholders, or the process must be shown to be rigorous. Even then, a common path is: refine the rubric collaboratively on 20 to 50 traces until agreement is high, then have one person label the 100 to 200 traces the judge splits need.

## Collaborative rubric workflow

Label several criteria in one pass through a trace, but measure agreement and hold alignment sessions per criterion: annotators often agree on factual errors and disagree on tone, and one pooled score hides which rubric is broken.

1. **Team**: two or more annotators with domain or stakeholder perspective (engineering, product, legal, support), with roles and scope stated.
2. **Draft rubrics**, one per criterion: a working definition and a few Pass and Fail examples, usually formalised from the taxonomy.
3. **Shared set**: 20 to 50 traces everyone labels, deliberately including borderline cases; that is where rubrics break.
4. **Label independently**, with no discussion. Talking first correlates the labels and hides the ambiguity you are trying to find.
5. **Measure agreement** per criterion (below).
6. **Alignment session** per low-agreement criterion (below).
7. **Revise** the rubric.
8. **Repeat** on new traces until each criterion that matters reaches κ ≥ 0.6.
9. **Finalise**: document the rubric and produce consensus gold labels. They prove humans can apply the rubric and are the ground truth for judges.

Done when a new annotator can apply the rubric from the document alone, and the gold set and the log of edge-case decisions are saved.

## Measuring agreement

Percent agreement flatters skewed data: if 90% of traces pass, two careless annotators agree 82% of the time by chance (0.9² + 0.1²), and skew grows as the system improves. Use **Cohen's κ** = (Pₒ − Pₑ) / (1 − Pₑ), where Pₑ is the agreement expected from each annotator's own label frequencies. Example: 85% raw agreement with Pass rates of 85% and 80% gives Pₑ = 0.71 and κ ≈ 0.48. Compute it with `scripts/evalstats.py kappa`.

| κ | Reading |
|---|---|
| < 0 | worse than chance: likely opposite readings of the rubric |
| 0.00–0.20 | slight |
| 0.21–0.40 | fair |
| 0.41–0.60 | moderate |
| 0.61–0.80 | substantial |
| 0.81–1.00 | almost perfect |

Bars by use: about 0.5 is workable while iterating on the taxonomy; 0.6 or more before labels validate a judge; 0.7 or more for training data or regulatory reporting. On subjective criteria 0.4 is already progress. Human agreement is roughly a ceiling on judge accuracy: a judge cannot be shown to beat noisy labels.

Other setups: **Fleiss's κ** for three or more raters on the same items; **weighted κ** (quadratic weights) for ordinal scales; **Krippendorff's α** for missing labels, any number of raters and any scale (α ≥ 0.8 reliable, 0.67 to 0.8 tentative; stricter than κ). Prefer binary labels so plain Cohen's κ applies.

When κ is well below 0.6, stop labelling and read the disagreements: more labels under a broken rubric are more noise. Criteria that are inherently fuzzy (tone, persona fit) often need splitting: "client persona match" at κ 0.3 became "includes information relevant to the client's goals" (agreed) and "avoids framing aimed at a different audience" (where the disagreement lived).

## Alignment sessions

**Prepare**: share κ per criterion and say which criterion the session covers; list each disputed trace with every annotator's label and note; appoint a neutral moderator who did not label.

**Run**, per disagreement, timeboxed to about five minutes (unresolved ones are flagged and parked):
1. Each annotator explains their reading, uninterrupted.
2. Find the word, phrase or gap in the rubric that allowed both readings.
3. Agree the rubric change that would have made everyone label it the same. The goal is future consistency, not relitigating past labels.

**Rubric fixes**, in rough order of use:
- Clarify vague or overloaded wording, making boundaries explicit.
- Add the disputed case as a Pass or Fail example.
- Add a decision rule for the tricky situation ("family-oriented language to an investor passes only when tied to rental demand or value").
- Split a criterion that bundles two concepts.
- For genuinely borderline cases, document the ambiguity and set a tiebreaker rule.

Majority voting settles a label but teaches the rubric nothing; use it only to finalise labels once the rubric is stable. Write down every rubric change with its reason. When discussion cannot settle a case, escalate to the project lead or senior expert for a binding, documented ruling; persistent disagreement signals a poorly defined criterion or genuinely different values, both worth surfacing.

Keep the gold set and the documentation after judges exist: they validate future judges, become fine-tuning data, answer audits and explain why the rubric reads as it does.

## Drift and collusion

- **Criteria drift**: standards move as annotators see more data, through new business context or fatigue. Re-label an anchor set of 10 to 15 early traces periodically to see the drift, then recalibrate. Drift is normal; not knowing about it is the problem.
- **Synthetic-annotator collusion**: two annotators using the same LLM to speed up grading agree because they share its biases. High κ then measures the LLM's consistency with itself.

## Review interface

Spreadsheets break on traces: tool calls become JSON blobs, emails overflow cells, and judging one trace needs three acts of mental reconstruction. A tailored view can turn five minutes per trace into 30 seconds, and makes people want to read more. Options: an observability platform's annotation view (Langfuse, Braintrust, Arize Phoenix, LangSmith, W&B Weave), a small Streamlit or Gradio app, or a single generated HTML page. If a platform is already in use, use it for a week and list every friction point (missing filter, unreadable blob, slow page); build those first.

Layout: the query at the top; each tool call in a collapsible panel with arguments and results formatted; the output rendered as what it is (an email looks like an email); context (persona, retrieved documents) in a sidebar; less important sections collapsed. For agents, also show tool-call count and order, retrieval count and which results were used, tokens, cost and latency per step: a correct answer at ten times the expected cost is a failure the text hides.

Controls, highest leverage first:
1. **Keyboard shortcuts** for Next, Previous, Pass, Fail, Defer and the common failure tags. Even the minimal set roughly doubles throughput; add them before anything else.
2. **Failure-mode checkboxes** from the taxonomy, shown once the reviewer marks Fail; a free-text note box for open codes; a required note on Fail.
3. A prominent **Defer** for uncertain traces, so guesses stay out of the gold set.
4. **Revisable labels** and new tags added mid-session: reviewers refine "correct" as they go, and labels from the first 20 traces may not match the last 20.
5. Visual emphasis on what errors hide in (prices, places, dates in an email).
6. Progress counts per dimension, metadata on screen (segment, agent version, evaluator verdicts), filters on the product's own dimensions (channel, persona).
7. Span-level annotation, quick-pick comment templates, cluster views with bulk tagging (used carefully), keyword, metadata and semantic search.
8. Actions that close the loop: add to golden set, file a bug with the trace prefilled.

## Choosing traces to review

Nobody reviews everything. Blend three samples:

- **Failure-driven**: traces a signal flagged (thumbs-down, guardrail trip, evaluator Fail). Fast to learn from; high precision, low recall: it only finds what signals already catch.
- **Uncertainty**: traces where evaluators disagree, a judge flips across repeated runs at temperature above 0, or a trace passes some criteria and fails others. Borderline cases teach the rubric most. The evaluator pool must be uncorrelated to be useful: include at least one rule-based evaluator beside the judges.
- **Random**: the only unbiased view of overall quality, and the only way to find what every evaluator passes. Never skip it.

Start near 50% failure-driven, 30% uncertainty, 20% random. With failures under about 5%, shift towards random and uncertainty (failure-driven runs dry); above about 20%, shift towards failure-driven.

## Making review a habit

Schedule a daily or weekly job that picks a batch with the sampling above and notifies reviewers when it is ready; route safety violations, broken tool calls and major regressions to on-call reviewers immediately. Feed the labels back: failed traces into the golden set, and human verdicts against judge verdicts into judge revalidation. A dashboard of the most common failure tags and of where reviewers and judges disagree tells the team what to fix next. If nobody uses the interface, friction is still too high.
