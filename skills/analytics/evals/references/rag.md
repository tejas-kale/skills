# Retrieval-augmented generation

Every stage (query construction, retrieval, reranking, generation) can fail on its own, and each depends on the one before: a generator given the wrong documents cannot answer correctly. So evaluate retrieval alone first, then generation given its context, and attribute every failure to one of them.

Because the reader is an LLM that takes many passages at once, the first stage optimises **recall** (the right chunk is somewhere in the candidates); a reranker then optimises **ranking** (it is near the top). Agentic RAG, where the model writes and rewrites its own queries, adds the questions in `tool-agents.md` (did it retrieve at the right moment, with a good query?).

## Retrieval dataset

Pairs of query and gold chunk(s), the units the retriever indexes.

- **Hand-curated**: realistic questions mapped to the exact chunks holding the answer. Best quality, slowest.
- **Synthetic**: for each chunk, have an LLM extract one specific, self-contained fact and write a question that fact alone answers. The (question, fact, chunk) triple has a gold target by construction.
- **Harder synthetic**: pick a target chunk A; find chunks B, C similar to it (by embedding or keywords) that do not contain the answer; ask for a question only A answers but that reuses B's and C's terminology. It tests whether the retriever can tell near-misses apart.
- **Filter** synthetic questions: rate a sample by hand for realism and relevance, then use those ratings as few-shot examples for an LLM that scores the rest; keep the realistic ones. A 1 to 5 scale is fine here because it filters data rather than measuring the system.

Synthetic questions mirror their chunk's wording, so keyword retrieval finds them too easily, and they skew to single-fact extraction. If Recall@k looks great but users still get bad answers, add 20 to 30 real queries from logs before concluding anything.

## Retrieval metrics

| Metric | Measures | Use when |
|---|---|---|
| Hit rate@k | Share of queries with at least one relevant chunk in the top k | The practical first metric: one chunk often suffices |
| Recall@k | Share of all relevant chunks found in the top k | First-stage retrieval; multi-hop questions |
| Precision@k | Share of the top k that are relevant | Context budget and noise matter |
| MRR@k | Mean of 1 / rank of the first relevant chunk | One key fact per query |
| NDCG@k | Graded relevance, discounted by log₂(rank + 1), over the ideal ordering | Reranking; chunks differ in usefulness |

Defaults: Recall@k for the first stage, NDCG@k for the reranker. Choose k by question type: factoid questions need 1 or 2, synthesis questions 5 to 10. Binarise graded relevance with a threshold for the binary metrics. Read NDCG beside recall: perfectly ordered marginal documents can outscore a highly relevant one ranked lower.

Position matters even after retrieval: models attend to the start and end of their context best, and accuracy can drop by more than 30 points when the answer sits in the middle of 20 documents. So ranking the right chunk first is worth measuring even when several chunks are passed.

## Chunking is a variable

Too small and an idea is split across chunks; too large and noise dilutes it and wastes context. Grid-search chunk size and overlap: re-index the corpus for each combination and measure Recall@k and NDCG@k on the same queries. Overlap usually helps; very large chunks often do worse than medium ones. Also compare structural chunking (split at headings and paragraphs) and contextual augmentation (prepend the document title and section headings to each chunk before embedding). Retrieval metrics can move a lot from chunking alone, with the same retriever.

## Generation given context

- **Faithfulness**: is every claim in the answer supported by the retrieved context? Failures are *hallucination* (not in the documents), *omission* (relevant content ignored) and *misinterpretation* (distorted). Use a judge that receives the context and the answer and checks each claim.
- **Relevance**: does the answer address what was asked? An answer can be faithful and miss the point (asked for HOA fees, got taxes). A code check for the queried entity sometimes suffices; open questions need a judge.

**Context swapping** (a debugging test, not a metric): replace the retrieved documents with unrelated ones and rerun. An unchanged answer means the model answers from its own knowledge, which turns into hallucination wherever it does not know. The fix is usually in the prompt: "answer only from the provided documents; if they do not contain the answer, say so".

## Attribute every failure

Cross retrieval correctness with answer correctness. Right documents and a wrong answer: generation is the bottleneck. Wrong documents: retrieval is, even when the answer happened to be right by luck. That split decides where improvement effort goes.

## Workflow

1. Build queries with gold chunks.
2. Measure hit rate or Recall@k for coverage, MRR or NDCG@k for ranking.
3. Evaluate faithfulness and relevance separately.
4. Attribute failures to retrieval or generation.
5. Tune chunking and measure its effect.

## Pitfalls

- Only an end-to-end score: it cannot say which stage to fix.
- Overfitting to synthetic queries, whose gold chunk may not even be unique or best.
- The wrong metric: MRR for multi-chunk synthesis, recall alone for a single-fact assistant.
- Judging generation on fluency or overlap with a reference, without checking it against the retrieved evidence.
