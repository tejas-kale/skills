# Multi-turn conversations

A **turn** is one user message and the agent's reply; a **session** is the whole conversation. Multi-turn is where strong models fall apart: in one large study, spreading the same information over several messages cut accuracy by about 39%, mostly because models guess early, commit and never revise. When a conversation goes wrong, suspect early commitment before a weaker model.

## Three levels, drilled in order

1. **Session**: did the whole conversation achieve the user's goal? One binary label per session. Start here; it answers the question that matters with the least effort.
2. **Turn**: only for sessions that failed. Walk the turns with single-turn questions (relevant? correct? right tone?) to find the turn where it went off track.
3. **Coherence and memory**: properties that exist only across turns.

Write session success down concretely, per application, and validate it like any rubric (`human-labels.md`). Examples: "issue resolved and no new contact within 48 hours"; "generated code passes all tests on the first attempt"; "the session produced at least two specific, actionable feedback points". If the team cannot agree whether a session passed, the definition needs detail.

## Coherence failures and their causes

Symptoms: a constraint stated early is ignored later; answers contradict earlier ones; the agent loses track of which steps are done. Diagnose the cause, since each takes a different fix:

| Cause | What happened | Fix |
|---|---|---|
| Anchoring | Committed to an early answer and ignored new information (the most common) | Prompting: "before answering, reread every constraint the user has stated" |
| Context truncation | Earlier turns fell out of the window or were trimmed | Architecture: summarise earlier turns, or add memory |
| Instruction drift | System prompt followed early, less so as the conversation grew | Repeat the key instructions periodically in the conversation |

**Cross-session memory** (stored summaries or key-value facts injected at session start) gets four checks: *storage* (a stated fact is saved), *retrieval* (the facts relevant to this session are loaded, the irrelevant ones are not), *update* (a contradiction replaces the old fact), *staleness* (outdated facts expire or are reconfirmed). Test each with three sessions: set a fact, change it, check behaviour.

## Collecting conversations

- A lightweight chat interface and a few teammates each running 10 to 15 tasks with different intents and personas yields 100 or more varied sessions quickly.
- **User simulators**: a second LLM plays a user with a persona and goal and emits a stop token when satisfied. Vary persona (budget, knowledge, personality), goal (lookup, multi-step, complaint, ambiguous) and style (terse, verbose, confrontational, changes their mind). Simulated users are more cooperative, consistent and goal-directed than real ones and miss long meandering failures; use them for coverage and validate against real sessions.
- **Stratify by length** (for example 2 to 4, 5 to 9, 10 or more turns) and report success per bucket. A sharp drop at one length points at truncation or drift.

## Isolate before building anything multi-turn

Rewrite the failing turn as a single prompt carrying all the relevant context ("what is the return window for product X1000?"). If it still fails, it is a single-turn problem (retrieval, grounding) in disguise: debug it with the single-turn methods. If it only fails in conversation (the sci-fi preference forgotten three turns later), truncate the session just before the failing turn, resample the reply many times, and measure how often the constraint survives. A dataset of such prefixes, from real sessions or generated, tests short-term memory at scale.

## Perturbation testing

Take sessions that pass and change one realistic thing:
- the user changes goal midway ("actually, my partner hates sci-fi");
- a clear message becomes vague: does the agent ask, or guess wrong?
- the user contradicts the agent ("no, that's wrong"): does it correct course or double down?

It manufactures failures from known-good sessions without waiting for production. Track a **brittleness score** across releases: the median number of perturbations it takes to make a passing session fail.

## Automated evaluators

Build a session-level judge first: the full conversation in, Pass/Fail on the user's goal out. Add turn-level evaluators only for specific, well-defined modes, such as a check that no reply contradicts an earlier one, a judge on whether each tool call was justified by the preceding user message, or extracting the user's stated constraints and verifying the final recommendation respects them.

## Pitfalls

- Testing only short conversations; many systems degrade after the third turn.
- Scoring every turn: expensive and noisy. Failing sessions first, then a handful of them turn by turn.
- Building multi-turn machinery for single-turn failures.
