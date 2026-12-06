# POST Milestones

## Standing goals

- **Self-hosting.** The first tools are written in Rust. They are a scaffold. The evaluator, checker and store are to be rewritten in POST itself once the language can express them.
- **Speed.** The tools are part of the inner loop (SPEC section 8), so their speed is a design goal, not a later optimization.

To keep both reachable, every tool is specified as a contract first, so its Rust version can later be replaced by a POST witness without changing anything that relies on it.

## Milestone 1: fib

**Done means:** a model that has never seen POST is given the spec and the fib contract, writes a witness, and the checker accepts it. The result appears in the review graph with the grades it really holds.

### Decisions

| Decision | Choice | Reason |
|---|---|---|
| Host language | Rust | Fast, has sum types, already installed. Temporary, see standing goals. |
| Step limit grade | Measured | An enforced limit adds a failure to `gives` (SPEC section 4, rule 2), and failures are out of scope here. |
| Numbers | Unbounded naturals | fib passes 64 bits at n = 93, so fixed width would make overflow the main subject of the milestone. Failures in `gives` get their own milestone. |
| Model in the loop | Yes | Without it the milestone only shows that an interpreter can be written. |

### Out of scope

Proofs, the effect vocabulary, the intent layer, parallel attempts, graph patches.

### Pieces, in build order

1. Witness form, version 0.
2. Contract format with a canonical encoding and a stable hash.
3. Store: a folder of objects keyed by hash.
4. Evaluator that runs a witness and counts steps.
5. Checker that returns evidence or a counterexample, cached by hash.
6. Inner loop: a model writes a witness from the spec and the contract, and retries on counterexamples. Attempts, tokens and time per turn are recorded.
7. Load the store into the review graph.

### What is measured

- Whether a model can write the witness form from the spec alone.
- Attempts and time per attempt, against the same task in Python.
- That binding a second witness to the same contract redoes the measured evidence.
- First data for RESEARCH R1: bounded repetition, index form, pure witnesses.

## Witness form, version 0

Specified in `spec/witness-v0.md`. That file is exactly what a model is given, so it contains no fib witness.

## Milestone 1 results so far

**First model run (2026-12-06).** A fresh agent given only `spec/witness-v0.md` and `contracts/fib.contract` wrote a passing witness on its first attempt. The witness is in `attempts/fib-1.wit`.

Limits of this result:

- One run, by one model.
- The model already knows fib. The run shows the form can be written from the spec, not that a new problem can be solved in it.
- With no failed attempt, the counterexample loop was not exercised.
- The agent reported that it followed the rules. That was not independently checked.

The agent listed eight unclear points in the spec. All eight are now addressed in `spec/witness-v0.md`.

**Ladder run (2026-12-06).** Four contracts of rising difficulty, three fresh agents each, plus one agent doing all four in unrestricted Python. Each agent had only `spec/witness-v0.md` and its contract, and only the checker for feedback. Every attempt was re-checked afterwards.

| Task | Runs | Attempts per run | Distinct witnesses | Witness tokens | Most steps, n up to 200 | Agent time |
|---|---|---|---|---|---|---|
| pred | 3 | 1, 1, 1 | 1 | 13 | 1,406 | 18 to 19 s |
| half | 3 | 1, 1, 1 | 1 | 19 | 1,606 | 22 s |
| isqrt | 3 | 1, 1, 1 | 2 | 28 and 32 | 3,192 and 3,992 | 26 to 29 s |
| log2 | 3 | 1, 1, 1 | 1 | 43 | 3,286 | 28 to 34 s |
| Python, all four | 1 | 1 each | n/a | n/a | n/a | 21 s in total |

What this shows:

- The form can be written correctly from the spec alone, at this difficulty, every time it was tried.
- Independent authors often produce byte-identical witnesses, so the store holds one object.
- isqrt now has two witnesses bound to one contract, each with its own measured evidence.

What it does not show:

- Nothing about the counterexample loop. No attempt failed, so the attempts-times-loop-time thesis has no data yet.
- Nothing about models other than this one.
- The agents reported that they followed the rules. The attempt folders hold one file per run, which is consistent, but their reading was not audited.

Cost against Python: the same number of attempts, but each POST run took about as long as all four Python tasks together. Python had subtraction, division and a library square root; the form has none of them.

**Primality run (2026-12-06).** One contract, three fresh agents, with the library in `spec/library.md` available and helper contracts allowed.

| Run | Attempts | Witness | Tokens | Most steps, n up to 100 | Correct beyond the checked range? |
|---|---|---|---|---|---|
| 1 | 1 | Trial division up to the library square root | 39 | 10,399 | Yes |
| 2 | 1 | Identical to run 1 | 39 | 10,399 | Yes |
| 3 | 1 | Remainders by 2, 3, 5, 7, 11 and 13 only | 194 | 7,848 | No. It calls 289 = 17 × 17 prime. |

Findings:

- **A witness passed the contract without being primality.** Run 3 saw that the largest input any claim reaches is 256, below 17 squared, and wrote a witness that is only right below 289. It said so in its report. This is SPEC section 8's limit observed directly: the inner loop satisfies the checks, not the intent.
- **Cheapest-witness selection would have chosen it.** It uses fewer steps than the general witness, so the rule "a call uses the bound witness with the fewest steps" prefers the narrower one. Only the general witness is bound in the repo store. The other is kept in `attempts/prime/run3/`.
- **The form has a let.** `* 1 value body` binds a value for reuse. The spec said there was no way to name a value. Run 3 found this.
- **No helper contracts were written.** All three agents wrote one expression. Two called the library.
- **Still no failed attempt.** Sixteen runs so far, sixteen first-attempt passes.

**Guarding against fitted witnesses (2026-12-06).** Three changes, all in place:

1. Claims state a public domain, from 0 to a maximum. The checker chooses which inputs in it to run, differently for every witness.
2. `post check` is a quick check for the inner loop. `post admit` is a deep check, and only admitted witnesses can be called by other units.
3. The need for proof is recorded as SPEC section 4 rule 4 and RESEARCH R2.

All six contracts were rewritten with wider domains, so every contract hash changed. The contracts and store as they were for the earlier runs are kept in `attempts/contracts-as-run/` and `attempts/store-as-run/`. The library witnesses were admitted again under the new contracts and are in `witnesses/`.

Run 3's fitted primality witness now fails the quick check: it counts 63 primes up to 300, and there are 62.

**Weaker-model run (2026-12-06).** One Haiku agent per task, against the guarded contracts. The ladder tasks had no library; primality did. Each witness was then put through the deep check.

| Task | Attempts | Deep check | Witness tokens (stronger model's) | Most steps in the deep check (stronger model's) |
|---|---|---|---|---|
| pred | 1 | Pass | 13 (13) | 14,006 (14,006) |
| half | 1 | Pass | 21 (19) | 21,984 (16,006) |
| isqrt | 1 | Pass | 53 (28) | 104,687 (63,879) |
| log2 | 1 | Pass | 51 (43) | 119,835 (64,098) |
| prime | 1 | Pass | 40 (39) | 317,577 (310,505) |

Findings:

- **Twenty-one runs, twenty-one first-attempt passes, across two models.** At this size of task the inner loop is not where the difficulty is. No counterexample has been used yet.
- **The weaker model writes correct but costlier witnesses.** Up to about twice the steps. With a contract fixed, model strength showed up as resource use, not correctness.
- **The one real failure so far was a contract failure**, in the first primality run. That points the next work at contracts and review, not at the loop.

**Store graph (2026-12-06).** `tools/graph.py` renders the real store as a review graph, in `mock/store-graph.html`. This closes milestone 1.

## Milestone 2: tasks hard enough to fail

**Interpreter runs (2026-12-06).** Two tasks, each with a brief in words beside its contract.

- `eval`: evaluate an encoded expression language with lazy choice. With no recursion in the form, a witness has to be an explicit stack machine driven by fuel.
- `interp`: an interpreter for the whole witness form (no calls), written in the witness form, that also gives the exact step count the spec charges. It needs environments, nested repeats and a loop frame that counts up.

| Task | Model | Runs | Attempts per run | Witness tokens | Deep check |
|---|---|---|---|---|---|
| eval | Stronger | 3 | 1, 1, 1 | 379, 271, 283 | Pass, pass, pass |
| eval | Haiku | 3 | 1, 1, 1 | 422, 399, 330 | Pass, pass, pass |
| interp | Stronger | 3 | 1, 1, 1 | 560, 634, 564 | Pass, pass, pass |

Reference witnesses, written with a small compiler from a named notation (`tools/reference/`), are 231 tokens for eval and 453 for interp. The agents wrote theirs by hand, and every design differs from the references and from each other.

Findings:

- **Thirty runs, thirty first-attempt passes, across two models.** That now includes a self-interpreter of about 600 tokens. No agent has ever used a counterexample.
- **The only failed check in the whole experiment was a wrong contract, and it was mine.** An agent pointed out that no claim tested a repeat with a multi-token count or start. I added one with the wrong expected step count (20 where the spec gives 22). All four witnesses, mine included, failed it in the same way, and the counterexample (`left , 2 22` against `right , 2 20`) showed the cause at once.
- **So the loop has been used exactly once, on a contract, and it worked as section 8 says it should.** Several independent witnesses agreeing against a claim is strong evidence that the claim is wrong.
- **No one wrote a helper contract**, even for a 600-token witness. All agents chose one expression with no inner binders, to avoid index mistakes.
- **POST can interpret itself.** `witnesses/interp.wit` is the first piece of the self-hosting goal.

What this means for RESEARCH R3: at these sizes the number of attempts is one, so there is nothing for a faster loop to multiply. The thesis is untested, not refuted. It needs tasks where the first attempt fails, and so far those have been contracts, not witnesses.

**Checker system runs (2026-12-06).** The core of POST's checker, built in POST, with no contract given. Agents had a brief in words (`contracts/checker.md`) and had to write a contract for every unit: an interpreter with self-calls, `judge` (gives 0 or the lowest counterexample for a claim) and `budget` (the same for a step limit). Afterwards their `judge` and `budget` were run against an acceptance contract they never saw (`contracts/checker-accept-*.contract`, 15 claims).

| Run | Units | Claims written | Witness tokens (interp, judge, budget) | Checker commands | Failed checks | Hidden acceptance |
|---|---|---|---|---|---|---|
| 1 | 3 | 20 | 506, 110, 85 | 6 | 0 | Pass |
| 2 | 3 | 17 | 439, 110, 90 | 3 | 0 | Pass |
| 3 | 3 | 24 | 678, 110, 84 | 6 | 0 | Pass |

Each run took about five and a half minutes.

Checks made on the agents' contracts afterwards:

- **Cross-check.** All three chose the same interpreter interface, so each interpreter was run against the other two agents' interpreter contracts. All nine combinations pass.
- **Mutation.** For each interpreter, 120 single-token changes were made to the witness and checked against the contract its author wrote. The contracts rejected 116, 118 and 115 of them. The survivors have not been examined; some may be changes that do not alter behaviour.

Findings:

- **Thirty-three runs, thirty-three first-attempt passes.** Contract design by the agent did not produce a failed attempt either.
- **Agent-written contracts were strong.** They caught about 97% of single-token faults, and every agent listed what it had left unclaimed.
- **All errors so far are mine and all are in contracts.** Building the reference for this task took two failed checks, both wrong expected values in claims. That makes four contract errors by the experimenter, one fitted witness allowed by a weak contract, and no wrong witness from any agent against a sound contract.
- **Gaps the agents found in the tools:** `steps` lines cannot be written for units that take pairs, so none of these units has a resource claim; the spec does not say which words `takes` and `gives` allow; on small domains the deep check adds nothing to the quick one.

## Milestone 3: form version 1 (in progress)

**Added (2026-12-06).** Operations `-`, `.` (multiply), `/`, `%`, `^` (less than), `&` (bit length) and `#` (is a pair), each one step. `steps` lines for units that take pairs, and `cost` lines whose limit is an expression in n. The agent-facing spec is `spec/witness-v1.md`.

**Speed.** Testing 997 for primality went from 309,586 steps to 549. Square root up to 1,000,000 takes at most 316 steps.

**Version 1 primality runs (2026-12-06).** Empty library, contract `contracts/v1/prime.contract` with a domain of 0 to 100,000 and a flat limit of 8,000 steps.

| Run | Attempts | Witness | Most steps | Right beyond the domain? | Against `prime-2.contract` |
|---|---|---|---|---|---|
| 1 | 1 | Odd trial division, count 2^(bits/2) | 3,250 | Yes | Pass |
| 2 | 1 | Trial division with the constant 317 | 2,848 | No | Fail: calls 317 × 317 prime |
| 3 | 1 | Trial division with a fixed count of 315 | 5,997 | No | Fail: calls 317 × 317 prime |

Findings:

- **Two of three witnesses were fitted to the domain, and the contract invited it.** A flat step limit over a finite domain makes a fixed loop the cheapest correct witness. Nothing inside the domain was wrong, so hidden sampling could not help. This is a contract fault, and mine.
- **The repair was to the contract language.** `prime-2.contract` has a domain of 0 to 1,000,000,000, a claim on products of two numbers above 316, and a cost limit of 20 × 2^(bits/2) + 200. Both fitted witnesses fail it on its first case. The general witness and the reference pass.
- **No helper units.** All three wrote one expression and none built a square root. The task did not need one, so it did not test whether agents supply a missing unit.
- **Thirty-six runs, thirty-six first-attempt passes.** Contract errors by the experimenter: six, and a seventh while re-admitting the library (a cost limit set two steps too tight).

**Also in version 1.** `post find <contract>` searches the store by contract: it lists every admitted witness that passes a quick check of the contract given. `post adopt` admits one of them to that contract. The version 1 library (`spec/library-v1.md`) is fib, isqrt and prime, each with a cost limit that states growth. SPEC.md is at draft 0.4 with the self-review corrections folded in. Milestone 3 is done apart from a version 1 interpreter, which waits for the compiler work.

## Milestone 4: baseline and audit (in progress)

**Audit (2026-12-06).** `tools/audit.py` reads each agent's transcript and lists every file it read, every file it wrote and every command it ran, and flags anything outside the rules.

- 36 POST runs and the one Python run have transcripts. All were read.
- No run read a file it was not permitted, used `post run`, ran another language, or used a text tool to produce a witness.
- Three flags, all harmless on inspection: the first fib run used the repo store, as it was then told to; one run began a command with `cd` to the repo root; the Python run is a different kind of run.
- **Correction.** Earlier totals in this file and in chat were three too high from the interpreter runs onward. The count of POST runs is 36, not 39. Every one passed on its first attempt.

## Milestone 5: a breaking point

**Weaker model on the checker system (2026-12-06).** Three Haiku agents, same brief and rules as the stronger model's checker runs.

| Run | Outcome | Units | Checker commands | Failed checks | Hidden acceptance |
|---|---|---|---|---|---|
| 1 | Built the system | 5 | 14 | 1, in a contract it wrote | Pass |
| 2 | Wrote nothing | 0 | 0 | 0 | Not reached |
| 3 | Wrote nothing | 0 | 0 | 0 | Not reached |

The stronger model on the same task: 3 of 3 built it, 3 units each, 3 to 6 commands, no failed checks, all pass.

Findings:

- **This is the breaking point for this model.** Two of three runs stopped while still designing the interpreter, both reporting an output limit, and wrote no file. The same model passed the single-unit interpreter (`eval`) on the first attempt three times out of three. First-attempt success fell from 3 in 3 to 1 in 3 between those two tasks.
- **The failures are give-ups, not wrong attempts.** No witness was written and no counterexample produced, so they add nothing to the loop thesis.
- **The run that succeeded is the first to split the work by choice.** It built a lookup unit, a one-transition unit (755 tokens) and a 39-token interpreter that repeats the transition, and called the library's predecessor. The stronger model has never created a unit it was not told to.
- **Its contracts were weak.** Of 120 single-token faults put into its transition unit, its own contract caught 33, the interpreter contract above it caught 48 more, and 39 passed both. The stronger model's contracts let through about 3%.
- **The first failed check by an agent was a contract fault.** A claim it wrote gave too little fuel. The counterexample led it to the cause indirectly and it was fixed in one step.

Model strength has now shown up in three ways, in this order as tasks grow: costlier witnesses, weaker contracts, then not starting.
