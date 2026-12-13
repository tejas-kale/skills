# Error analysis

Steps 2 to 4 of the skill in detail, plus the aggregate analysis that finds failures one-at-a-time reading misses.

## Collect traces

**How many.** Start near 100. The real stop is saturation: if the last 20 of 60 traces all fell into known failure modes, you are close; if new kinds keep appearing, keep going. Simple applications saturate early; agents with many tools and multi-step flows need more.

**From production** (preferred when it exists):
- Small logs: sample at random. Large logs: cluster the queries (embeddings or keywords) and sample from every cluster, so each feature and kind of input appears.
- Add traces where the user had a bad time: thumbs-down, the same request rephrased, a session that ended with the user switching channel.
- Ask the domain expert which queries are hardest; they usually know before the data does.

**Synthetic**, when there is no traffic. Asking an LLM for "50 queries for this app" returns near-duplicates of one easy case. Add a layer of indirection instead:

1. **Dimensions.** Pick three axes along which requests vary and the application is likely to fail. A common trio: *feature* (which task), *persona* (who it is for), *scenario* (clearly specified, ambiguous, out of scope). Find more by using the product, reading user feedback, or asking the product owner. Add dimensions later as understanding grows.
2. **Tuples.** Write about 20 combinations (one value per dimension) by hand, with the user or expert; then have an LLM generate more, asked to vary values and avoid duplicates.
3. **Queries.** In a separate prompt, turn each tuple into one realistic natural-language query, with one example query in the prompt.
4. **Filter.** Discard awkward or unrealistic queries and regenerate. Be strict: everything downstream inherits their realism. Target about 100 that survive.

A smaller set of 10 to 20 carefully crafted queries, enriched over time, also works if it keeps growing.

**Run and export.** Run every query end to end and export the full trace: every LLM step, tool call, input and output, with the prompt and model versions. One row or JSON object per trace; the format matters less than completeness.

## Open coding

The reader (the user or the expert) goes trace by trace and writes:

- **The open code**: a short, lowercase, unpolished note on the first failure, specific enough that a teammate understands it without rereading the trace. Good: "sql dropped the pet-friendly filter the user asked for; listings and email both miss it". Weak: "bad results".
- **Pass/Fail** for the whole trace. Picking a side on a borderline trace sharpens what counts as failure.

Record the first failure only: it is usually the root, and downstream errors are its symptoms. Codes are observations, not categories; leave grouping for axial coding.

When the reader cannot say what feels wrong, offer **lenses**: look for one known failure type at a time (invented facts, policy contradictions, malformed SQL, wrong recipient) and check each trace for it. A lens helps notice; the code still describes what this trace did.

Stop when at least 20 failing traces are coded and new kinds of failure have stopped appearing.

## Axial coding

Group the open codes into a small set of distinct, recurring failure modes:

- Merge codes that describe the same failure (ignored budget, ignored bedroom count → *missing user constraint*).
- Split codes that look alike but have different causes or fixes (invented listing features vs invented user requests: one is the model embellishing data, the other misreading intent).

You may propose the grouping. Give the LLM doing it the raw codes and the traces, and the instruction: group these notes into a few failure categories, each with a short title and a one-line definition, using only failures present in the notes. Then the user reviews it: renaming, merging, splitting. An LLM asked for failure modes from scratch returns generic categories and misses the application-specific ones, which are usually the expensive ones (a showing proposed in a blocked calendar slot does more harm than verbosity).

## Label and count

Add one column per failure mode to `codes.csv`; mark each trace 1 (present) or 0. Prevalence is the count over the number of traces; slice it by every query dimension with a pivot table or pandas. Expect traces that fit no mode and modes that need splitting: revise the definitions as you go.

First-failure labelling undercounts modes that tend to appear late in a trace (tone problems after an earlier constraint miss). Before fixing a mode, go back and label every instance of that one mode, so the fix can be measured.

## Iterate

Two or three rounds of collect, code and re-label usually reach saturation; a second round often surfaces a mode the first missed (a place name resolved to the wrong state without a clarifying question). After that, more reading of the same traces returns little. Come back with fresh traces after every real fix, launch or shift in usage: the value is in what the system does now.

## Aggregate analysis

Exploratory analysis generates hypotheses; reading traces confirms them. Treat every chart, cluster and correlation as a pointer to traces to read, and expect to drop most first hypotheses.

- **Per-trace metrics**: turns, latency, tool calls, input and output tokens, cost, sentiment, user segment, agent version, time of day.
- **Distributions.** A bimodal histogram usually means two populations or two failure modes mixed: split and read each. Long tails hold the loops and runaways.
- **Cross-tabulate** metadata against outcomes (thumbs-down rate by session length, segment, version, tool-call count).
- **Correlate** metrics (tool calls against latency or thumbs-down), then stratify by likely confounders (query complexity, segment) before believing it: complex queries need more tool calls and fail more for both reasons.
- **Outliers**: flag traces beyond 1.5 × IQR from the quartiles (robust to skew), or the top and bottom 1%.
- **Filter and binge**: pick a slice (thumbs-down, more than five turns, one tool) and read 20 of it back to back.
- **Clustering**: cluster outputs as well as inputs. Query clusters often reproduce known features; output clusters surface patterns such as every email opening with a long apology.
- **Semantic search** to grow one bad example into its population: nearest neighbours of a seed trace, or the embedding of a description ("email that apologises before listing any homes"). Embedding similarity follows topic words, not your failure, so check its precision and recall on a few labelled traces; embedding LLM-extracted, application-specific features (did it book a tour? mention a conflicting time?) or a short summary gets closer than raw text.

**Confirm a pattern** before it enters the taxonomy: read 20 traces from the cluster, write a testable criterion, and check it holds for 70 to 80% of them. If it does not, the cluster is mixed: split it. When an LLM extracts the features you cluster on, check it on a small hand-labelled set first; below 90% accuracy, fall back to rules or hand labels for the features that matter.

**Your role as a coding assistant** here: find, filter, summarise, search and plot. Produce many breakdowns at once and let the user read the one that looks off. When the traces fit in context (a few thousand short ones), search them directly; beyond that, build an embedding index. When asked why traces fail, give the answer as a hypothesis with the test that would confirm it: one controlled change, measured on a fixed set before and after.

Every analysis session includes a random sample; slices, outliers and search results alone paint the system worse and stranger than it is.

## Pitfalls

- Unrepresentative queries: no serious failures appear, or the wrong ones do.
- Generic or vendor metrics in place of open coding: they measure what sounds useful, not what fails here.
- 1 to 5 scores without a detailed rubric: noisy and irreproducible. Binary per failure mode reproduces.
- Freezing the taxonomy early: evaluation infrastructure then encodes an incomplete picture. Definitions evolve with the data.
- Leaving the domain expert out, or outsourcing labels to people without context: labels go shallow or wrong. If the tools put the expert off, simplify the tools.
