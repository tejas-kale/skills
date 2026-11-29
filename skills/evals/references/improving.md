# Improving accuracy and cost

Climb from the cheapest rung and verify every change with the evaluators: one variable changed, the same inputs before and after, the target mode better by more than the interval width, no other mode worse. A fix that helps one mode can hurt another.

## Choosing a rung

| Strategy | Effort | Data needed | Best for |
|---|---|---|---|
| Prompt refinement | Low | A few failing examples | Specification failures, format issues, missing constraints |
| Architecture: decomposition, retrieval, tools | Medium | An understanding of the failure pattern | Multi-step reasoning errors, missing information, complex workflows |
| Automated prompt optimisation (DSPy, TextGrad, OPRO) | Medium | 50+ labelled examples and an evaluation function | Steady gains once manual iteration plateaus |
| Parameter-efficient fine-tuning (LoRA, QLoRA) | High | 50 to 200+ labelled examples | Narrow tasks where prompting cannot fix a generalization failure |
| Full or preference fine-tuning (DPO, KTO) | High | 500+ labelled examples or preference pairs | Style, tone or format across many tasks |
| Distillation and cascades | High | Large labelled set and an oracle model | Cutting cost at high volume on a well-understood task |

Exhaust each rung before the next: the heavier ones are harder to debug and maintain.

## Low effort: the prompt

- **Specification first.** Before writing any evaluator, skim the ten worst traces and ask whether the prompt actually said what was wanted. "Find homes near downtown" returning condos is fixed by defining "homes"; no evaluator needed.
- **Few-shot examples**: two or three input/output pairs aimed at observed failures, distinct from every CI and test case. With a large library of good examples, retrieve the ones most similar to each query (by embedding) instead of a fixed set.
- **Role**: a persona ("you are a careful tax adviser") steers tone and reasoning on open-ended tasks.
- **Reasoning**: ask non-reasoning models to reason step by step on multi-step tasks; for reasoning models, raise the thinking budget instead, since explicit step-by-step instructions can interfere.

## Medium effort: how the agent works

- **Decompose** one large call into focused steps (extract constraints → query → filter or summarise → write the answer), each evaluable on its own, so a failure lands on one step.
- **Tune retrieval**, which often drives quality more than generation: rewrite the query, change chunking, tune k, add a reranker (`rag.md`).
- **Restructure context**: one support bot hallucinated policies because every raw delivery event was dumped into the prompt; summarising the relevant history into a clean structure cut hallucination by about 90% in simulated conversations, and the gain held in production. No model change.
- **Fix tool descriptions** when calls fail: `date: string` becomes `date: string in YYYY-MM-DD format (e.g. "2025-03-10")`.
- **Self-consistency**: sample several answers at temperature above 0 and take the majority. Costs several calls; keep it for high-stakes decisions.
- **Verifier**: a second call checks the first output ("does this email match the listing data and the persona?"). Costs latency; keep it for important outputs.
- **Guardrails** before output reaches the user (`production.md`).

## High effort: the model

- **Fine-tuning** when hundreds of good labelled examples exist and prompting has failed. LoRA trains small adapter matrices (one GPU, hours); QLoRA quantises the base model to 4 bits so even 70B models fit one large GPU. Often 50 to 200 examples suffice for a narrow task.
- **Preference tuning**: DPO on preferred/rejected pairs, KTO on single outputs marked good or bad. For style and quality problems (correct but verbose), not correctness.
- **Economics**: a fine-tuned model must be served (own GPUs via vLLM or TGI, or a hosted provider). The saving from a smaller model has to exceed training, serving and maintenance.
- **Human review** feeding labels back into training data, for high-stakes or hard-to-detect failures.
- **Prompt optimisation frameworks** search prompt variants against the evaluation metric; they need a trustworthy metric and enough labels to measure improvement.

## Cost, once accuracy meets the bar

Find the biggest cost drivers, change one, and confirm quality holds on the evaluators.

- **Right-size models per step**: small models for classification, field extraction, intent routing; large ones only where reasoning or stakes demand it.
- **Cut tokens**: concise instructions; fewer retrieved documents; summarise a long document once with a cheap model before several downstream calls; ask for concise output, in a compact format such as YAML when structure is known.
- **Cache-friendly prompts**: provider prefix caches (up to a 90% discount on cached input, much lower latency) only hit when the prompt prefix is byte-identical. Put static instructions first and variable data last; keep formatting stable; even whitespace or a username before the instructions breaks the cache.
- **Batch** work that is not time-sensitive (offline evaluator runs, backlogs, CI scoring); batch APIs can halve the price.
- **Distillation**: a large teacher labels unlabelled inputs; a small student is fine-tuned on them. The student never beats the teacher, copies its mistakes and is worse calibrated on rare inputs: compare its error profile with the teacher's before switching. Needs serving infrastructure, so it suits high volume.
- **Routing**: a classifier sends each query up front to a cheap or an expensive model. No latency penalty, but a misrouted query gets no second chance.
- **Cascades**: every query goes to a cheap proxy; low-confidence answers escalate to the expensive oracle (below). Router for the obvious cases plus cascade for the ambiguous middle is a common combination.

## Model cascades

Terms: the **oracle** is the best current system (not necessarily perfect); the **proxy** is the cheap model. Set a **target agreement rate** r with the oracle (say 95%). The proxy must return a verdict plus a confidence score.

Confidence:
- **Classification** (one-token answers such as true/false): request log probabilities, exponentiate the valid answers' logprobs, normalise them to sum to 1, and take the larger as confidence.
- **Open-ended answers**: ask for structured output with the answer and a 0 to 10 confidence. Treat it with suspicion: verbalised confidence is weak for open-ended text, and instruction-tuned models are less calibrated than base models. Agreement between proxy and oracle answers then needs a trusted judge or human labels.

Offline calibration:
1. Run proxy and oracle on N held-out examples; record the proxy's answer and confidence and the oracle's answer.
2. Mark each example: does the proxy match the oracle?
3. Sort by proxy confidence, highest first, and walk down, tracking the cumulative match rate.
4. The threshold t is the confidence at the last point where the cumulative rate is still at least r.

`scripts/evalstats.py cascade` does this and reports the share of traffic the proxy would handle. If no threshold reaches r (confidence does not separate right from wrong), everything routes to the oracle: no saving, nothing broken. At runtime: confidence ≥ t returns the proxy's answer; otherwise call the oracle. Escalated queries are slower, which pays off when the proxy handles most traffic (70 to 80%). With more than two models, chain them, each with its own calibrated threshold. A *task cascade* varies the task too: the cheap stage answers a simplified question, and only what it cannot handle goes to the full prompt on the expensive model.
