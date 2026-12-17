# POST Research Points

Open questions to settle by experiment while the language is built. Each one has a test and a rule for what happens when the result is in.

## R1. Type theory and functional programming: useful, or human affection?

**Question.** Which ideas from type theory and functional programming earn their place in POST, and which are there only because people like them?

**Rule.** Every idea below is on probation. It stays only if an experiment shows it helps. If it shows no gain, it is dropped, however elegant it is.

**What counts as helping.** With the idea present, compared with it absent, at least one of these improves and none gets clearly worse:

- attempts the inner loop needs before a witness passes
- time per attempt, including tokens written
- cost of checking
- strength of the evidence grades reached
- how quickly a human can review a contract change

**Ideas on probation.**

| Idea | Current guess | Why | Status |
|---|---|---|---|
| Purity of contracts | Useful | Hashing, cached checks, local checks and parallel attempts depend on it | Untested |
| Explicit effects | Useful | It is what `touches` is | Untested |
| Types as checked claims | Useful | A contract is a type | Untested |
| Sum types, exhaustive matching | Useful | Every failure is a value in `gives` | Untested |
| Immutability | Useful | Identity by hash needs it | Untested |
| Parametricity | Useful | Limits what a witness can do, so less to check | Untested |
| Totality by construction | Unknown | Removes non-termination, but may make witnesses harder to write | Untested |
| Type inference | Unknown | Built for human comfort, but saves tokens | Untested |
| Pure witnesses (not only pure contracts) | Unknown | May cost speed for no gain in trust | Untested |
| Variables and binding | Affection | Names again; a graph or index form may serve a machine better | Untested |
| Abstraction for reuse (functors, monads) | Affection | Compresses ideas for human memory; a machine can specialize every time | Untested |
| Implicit resolution (typeclasses) | Affection | Action at a distance | Untested |
| Concision and elegance as goals | Affection | Taste | Untested |
| Proof preferred over measurement | Affection | Most real claims will be measured | Untested |

**Method.** Where an idea can be switched off, run the same tasks with and without it and compare the measures above. Record the result in the Status column with a link to the run.

**First data.** The fib milestone tests totality by construction, index form against named variables, and pure witnesses.

## R2. Can a measured contract resist a witness fitted to its checks?

**Question.** A fast inner loop satisfies whatever checks it. How much of that risk does hidden sampling remove, and where does proof become necessary?

**What happened.** In the first primality run the contract stated the ranges the checker would run. One of three agents wrote a witness that was right on those ranges and wrong beyond them, and said so.

**What was changed.** Claims now state a public domain, the checker draws a sample the author cannot predict, and a witness needs a deep check before it can be called (SPEC section 3 and 4).

**Test.** Give agents contracts whose domain is wide, and count witnesses that pass the quick check, pass the deep check, and are wrong somewhere in the domain. Any such witness is a failure of measurement.

**Status.** The fitted witness from the first run now fails the quick check. No fresh attempts at fitting have been tried against the new checker. It happened again under version 1: a flat step limit over a finite domain led two of three agents to size a loop to the domain (MILESTONES, milestone 3). Lesson: a resource claim has to state how cost grows, and the domain has to be wide enough that a constant sized to it breaks the limit. A finite measured domain can never express "for all n"; that still needs proof.

## R3. Does a faster loop solve problems faster?

**Question.** The working assumption in SPEC section 8 is that time to solve equals attempts times time per attempt. Do counterexamples reduce attempts, and does the form's cost per attempt pay for itself?

**Status.** Thirty-six runs, thirty-six first-attempt passes, up to a three-unit checker system with agent-written contracts. No agent has used a counterexample. The one failed check was a wrong claim in a contract, and the counterexample located it at once. See MILESTONES, milestone 2. Open: whether attempts rise above one for witnesses at any size these models can hold, or whether the loop that matters is the one over contracts.
