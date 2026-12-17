# POST Language Spec

Draft 0.4. Covers the claim and evidence model, the review graph and the two loops. The effect model, the witness IR and the intent layer are stubs.

## 0. The design rule

Keep only what exists because programs have to be trusted. Drop everything that exists only because programmers are human.

Every feature in this spec has to pass that test.

## 1. The three objects

A POST program is made of three kinds of object. None of them is a text file.

| Object | What it is | Who looks at it |
|---|---|---|
| **Contract** | What a unit takes, gives, claims and touches | Humans and machines |
| **Witness** | An implementation that satisfies a contract | Machines only |
| **Evidence** | The record of why a claim is believed | Machines check it; humans see its grade |

A **binding** ties one witness and its evidence to one contract. A contract can have many bindings. Callers never refer to a witness. They refer to a contract.

## 2. Contracts

A contract has four parts:

- **takes**: the type of its input.
- **gives**: the type of its output, including every way it can fail.
- **claims**: a set of statements about its behavior. Each claim states the minimum evidence grade it demands (section 4).
- **touches**: the complete set of effects it may have (section 6).

### Identity

A contract's identity is the hash of those four parts. The witness and the evidence are not part of the identity.

This means:

- Swapping a witness does not change what callers link against.
- Changing any claim, or the grade a claim demands, makes a different contract.
- Names are not part of identity. A name is a label a human view may attach to a hash.
- Names do survive in one place: the vocabulary of claims. A reviewer has to be able to read what a claim says, so the predicates claims are built from need meanings people share. POST removes names from code. It does not remove them from the statement of what is wanted.

### Refinement

Contract A **refines** contract B when A can be used anywhere B is expected:

- A takes at least everything B takes.
- A gives no more than B gives, including failures.
- A's claims imply B's claims, at the same grade or stronger.
- A touches no more than B touches.

Any binding for A is also a binding for B.

## 3. Claims

A claim is a statement that can be true or false of a witness. There are four kinds.

| Kind | About | Example |
|---|---|---|
| **Functional** | The relation between input and output | the output is the input, reordered and ascending |
| **Effect** | What the unit may touch | reads one file, writes nothing |
| **Resource** | What the unit consumes | time, memory, energy, money |
| **Statistical** | Behavior over a distribution of inputs | correct on at least 99.9% of inputs drawn from D |

A statistical claim must name its distribution. A resource claim must name its environment. A claim that leaves either out is not well formed.

A resource claim states how cost grows with the input, not one ceiling for the whole domain. A flat ceiling over a finite domain makes a witness sized to that domain the cheapest correct one, and it will be wrong just outside. That happened in the version 1 primality run (see MILESTONES).

### Domain and sample

A measured claim has two ranges, and they are kept apart.

- **The domain** is what the claim covers: every input the claim says it holds for. It is public and part of the contract's identity. A reviewer sees it.
- **The sample** is what the checker ran. The checker chooses it inside the domain, and the choice depends on the witness, so no author can know it before the witness exists. Evidence records how many cases ran and whether that was all of the domain. It does not list them.

A contract never states which inputs will be run. If it did, a witness could be written to be right on those inputs and nowhere else. That happened in the first primality run (see MILESTONES).

A witness that is right on the whole domain satisfies the claim, whatever it does outside. So the domain has to be as wide as the intent. A domain narrower than the intent is a wrong contract, and only review catches it.

## 4. Evidence grades

Every claim in a binding carries a grade. The grade says what kind of reason there is to believe the claim.

| Grade | Meaning | Backed by | Invalidated by |
|---|---|---|---|
| **proved** | True for all inputs | A proof the kernel checks | Nothing, short of a kernel bug |
| **enforced** | Violations cannot go unnoticed | A runtime guard | Nothing, but see below |
| **measured** | True on every observed run | A record: how many runs, which inputs, which environment | A new witness, a new environment, a new input distribution |
| **assumed** | Believed without evidence | Nothing | Not applicable |

Rules:

1. **Grades never round up.** A claim shown as proved has a checked proof. There is no way to mark a claim proved by assertion.
   A grade is about the claim as written. A proved claim in a contract that does not say what was wanted is still the wrong program. No grade vouches for the contract.
2. **Enforcement changes the contract.** A guard turns a violation into a failure. That failure must appear in `gives`. A unit that enforces `energy ≤ 3 mJ` is a unit that can fail with "budget exceeded".
3. **Measured evidence belongs to one witness in one environment.** Swap the witness or the hardware and the evidence is void until it is measured again. Proved evidence belongs to the witness only.
4. **A measured claim is not a proved one, however large the sample.** Hidden sampling makes fitting a witness to the checks unlikely. It does not make it impossible. Only a proof covers every input in the domain, which is why the proof system cannot stay deferred for long.
5. **Assumed is legal and always visible.** Most software today is assumed throughout. POST does not forbid that. It forbids hiding it.

Expect most claims in a real program to sit below proved. In the store so far, the only proved claims are the two the witness form gives by construction. The review graph is built for that case, not for a world where everything is proved.

The grades are not a single ladder. Proved is the strongest. Enforced and measured are different in kind: one limits the damage, the other reports history.

### Quick and deep

There are two depths of measurement.

- **Quick** runs a small sample. It is for the inner loop.
- **Deep** runs a large one. A witness must pass a deep check before any other unit can call it. This is admission to the library.

When several admitted witnesses serve one contract, a call uses the cheapest. That rule is only safe because admission is deep, and it is still only as safe as measurement is.

## 5. Composition

Claims depend on other claims. The dependency is recorded per claim, not per contract.

Example: a unit that sorts and then deduplicates. Its claim "output is ascending" depends on the sort's claim "output is ascending". It does not depend on the sort's energy claim.

- **Effective grade.** A claim's effective grade is the weakest grade among itself and every claim it depends on, transitively.
- **Assumption closure.** Every claim can list the complete set of assumed claims beneath it. This is what a human is actually being asked to trust.
- **The graph is drawn per contract, the data is per claim.** A human view collapses a contract's claims into one node showing the weakest effective grade. The per-claim dependencies stay underneath and are what a query follows. A node colour is a summary and can hide a strong claim beside a weak one.
- **Effects add up.** A unit touches everything its dependencies touch, unless a dependency's effect is handled inside the unit.

## 6. Effects (stub)

- `touches` is a closed set. Anything not listed cannot happen.
- There are no ambient effects: no global state, no implicit clock, no implicit randomness, no implicit allocation failure.
- Every failure mode is a value in `gives`.

To be specified: the vocabulary of effects, and how handlers remove them.

## 7. The review graph

The human-facing form of a POST program is a graph, not a text.

- **Nodes** are contracts.
- **Edges** mean "relies on".
- Each node shows its **effective grade** and its **effects**.

A human reviews by asking questions of the graph:

| Question | View |
|---|---|
| Where is trust thin? | Color nodes by weakest effective grade |
| What am I assuming? | List the assumption closure of any node |
| What can reach the network, the disk, the user's money? | Highlight every path to a given effect |
| What changed? | Diff two versions of the graph |

### What a review is

A review is a diff of contracts, never of witnesses.

- A new witness for an unchanged contract, with evidence at the demanded grades, needs no review of its content. It is still an event the graph shows, because measured evidence is only as good as the contract's domain, and a new witness is a new chance to be right on the domain and wrong beyond it.
- A helper contract the inner loop creates beneath an unchanged contract needs no approval, provided the unit above still meets its claims at the grades demanded and gains no effect or assumption. It appears in the graph.
- A changed claim, a lowered grade, a new effect or a new assumption is the whole of what a human is asked to approve.

### Text renderings

Any contract can be rendered as text for one-off inspection. The rendering is a view. It is never the source.

```
contract #7f3a…
  takes    List<Int>
  gives    List<Int>
  claims   permutation(in, out)      proved
           ascending(out)            proved
           time ≤ c·n·log n          measured   10⁶ runs, arm64
  touches  nothing
```

## 8. The two loops

Programming is a cybernetic process: act, sense the result, compare it against the goal, correct. Cybernetics is the study of systems that steer themselves this way, by feedback. The design, code, validate cycle every programmer runs is one such loop.

POST treats that loop as the thing being designed. The working assumption:

> time to solve a problem = number of attempts × time per attempt

The language should reduce both.

### Inner and outer

There are two loops, and the contract is the boundary between them.

| Loop | Who runs it | One turn | Speed |
|---|---|---|---|
| **Inner** | Machine | Write a witness, check it against the contract, retry | Milliseconds to seconds |
| **Outer** | Human | Review a contract change, approve it or redirect | Minutes to days |

- The inner loop never leaves the contract. It may try any witness, and nothing it does needs a human.
- The outer loop is entered only when a contract changes (section 7).
- The outer loop is far slower. The largest gain comes from entering it less often and passing through it faster. The review graph exists for that.

### Requirements on the inner loop

1. **Failures are counterexamples.** A failed check names the claim that failed and gives the input that broke it. There are no prose error messages. This cuts the number of attempts, because each failed turn says what to fix.
2. **Checks are local.** Checking a unit needs the unit and the contracts it relies on, and nothing else.
3. **Checks are never repeated.** A check result is stored against the hashes it covered. An unchanged hash is never checked twice.
4. **Witnesses are dense.** For a machine author, writing is the slow, serial step. The witness form has no redundancy that a checker could supply instead.
5. **Edits are patches.** A change replaces nodes in the graph. It does not regenerate a whole unit.
6. **Attempts run in parallel.** Witnesses are disposable and checked independently, so many attempts can run at once and the first to pass is kept.
7. **Grades are a speed dial.** A witness can be iterated at measured, which is fast, and hardened to proved once its shape settles. The binding always shows the grade actually held (section 4, rule 1).
8. **The store is searched by contract.** To find an existing unit, a machine writes the contract for what it needs and asks which admitted witnesses satisfy it. A contract is the query, and names play no part.

### The limit

A fast loop satisfies whatever checks it. If the contract does not say what was wanted, the inner loop will reach the wrong thing quickly. The quality of the contract is the ceiling on the whole system, and it is set in the outer loop.

## 9. Not yet specified

- The counterexample format the inner loop returns.

- The claim language: what predicates exist and how new ones are defined.
- The logic behind "proved", and the kernel that checks it.
- The effect vocabulary.
- The witness IR beyond version 1 (`spec/witness-v1.md`). A model can write versions 0 and 1 from the spec alone; see MILESTONES.
- The intent layer: how a human states what they want before any contract exists.
