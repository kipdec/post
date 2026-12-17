# POST

A programming language for code that no one reads.

Machines now write most code, and people approve diffs they don't really read. POST stops designing for a human reader. A person writes the **contract**: what a unit takes, what it gives, what it claims and what it may touch. A machine writes the **witness**, the implementation, in a dense form meant for machines. A checker decides whether the witness keeps the contract, and records the **evidence**. People review contracts and evidence, never witnesses.

The argument is in [MANIFESTO.md](MANIFESTO.md). The design is in [SPEC.md](SPEC.md).

> Status: an experiment. The tools are a Rust scaffold, the spec is at draft 0.4, and most of the effect model, the proof system and the intent layer are still unwritten.

## What it looks like

### A contract

This is the whole contract for Fibonacci, [`contracts/fib.contract`](contracts/fib.contract):

```
takes nat
gives nat
claim measured 0 = @. 0 0
claim measured 0 = @. 1 1
claim measured 400 = @. + $0 2 + @. + $0 1 @. $0
steps measured 2000 16 16
touches nothing
```

Claims are written in the same prefix form as witnesses. `@.` calls the witness being checked and `$0` is the input, so the claims read:

- f(0) = 0 and f(1) = 1.
- f(n + 2) = f(n + 1) + f(n), for every n from 0 to 400.
- At most 16·n + 16 steps, for every n from 0 to 2,000.
- It touches nothing.

Every claim carries a **grade**: *proved*, *enforced*, *measured* or *assumed*. A grade says what kind of reason there is to believe the claim, and grades never round up.

A contract's identity is the hash of its parts. Names aren't part of it: `fib` is only the file name.

### A witness

This is a witness that a model wrote for that contract, working only from the spec, [`witnesses/fib.wit`](witnesses/fib.wit):

```
< * $0 , 0 1 , > $0 + < $0 > $0
```

It's one expression in prefix order. Every operation takes a fixed number of arguments, so there are no brackets, no names and only one way to write anything. Read it as: start from the pair (0, 1), repeat n times (a, b) → (b, a + b), and give the first part of the result.

The form has no recursion and no loop without a count, so every witness finishes. That is a *proved* claim for every witness, for free. The full form is in [`spec/witness-v1.md`](spec/witness-v1.md).

### Checking

`post admit` runs the deep check, the one a witness must pass before any other unit can call it:

```
$ post admit contracts/fib.contract witnesses/fib.wit
pass
contract 6203f5a1efd53506f204b60bd8b30f5b817a7fb9638c57f08c0e8d2b64e13e56
witness 4694f442c61951f79932d7956c0b0d271b74c1c8503fb3222599b3bfe852dc30
depth deep
claim 0 measured domain 0..0 cases 1 all
claim 1 measured domain 0..0 cases 1 all
claim 2 measured domain 0..400 cases 401 all
steps 0 measured domain 0..2000 cases 1000 sampled most 15990
finishes proved by-construction
touches nothing proved by-construction
```

A failed check doesn't explain itself in prose. It gives the claim that failed and the input that broke it. Here a witness that doubles its input, `+ $0 $0`, is checked against the same contract:

```
$ post check contracts/fib.contract bad.wit
fail
claim 1
input 0
left 2
right 1
```

The checker picks which inputs to run, inside each claim's public domain, differently for every witness, so a witness can't be fitted to a known list of test cases.

## The viewer

People see a POST program as a graph of contracts, not as text. Each node shows the weakest grade among its claims, and you review by asking the graph questions: where is trust thin, what can reach the outside, what am I being asked to approve?

**Review graph.** This is a mock of a checkout flow, with every contract and number invented. One assumed claim deep in the graph weakens everything that relies on it, and the panel on the right says why. [`mock/review-graph.html`](mock/review-graph.html)

![The review graph: a checkout flow whose contracts are coloured by their weakest grade, with Place order selected](docs/img/review-graph.png)

**Store graph.** This is the real store, drawn from the store's own files by [`tools/graph.py`](tools/graph.py): eight contracts and seventeen witnesses that passed the deep check. [`mock/store-graph.html`](mock/store-graph.html)

![The store graph: the eight contracts in the store, with prime selected and its claims listed](docs/img/store-graph.png)

## What the experiments have shown so far

The details are in [MILESTONES.md](MILESTONES.md).

- **Models can write the form from the spec alone.** In 36 runs, from `pred` up to a self-interpreter of about 600 tokens, every witness passed on its first attempt.
- **POST can interpret itself.** [`witnesses/interp.wit`](witnesses/interp.wit) is an interpreter for the witness form, written in the witness form.
- **The hard part is the contract.** The only wrong programs so far came from contracts that didn't say what was wanted. One witness was correct only up to the largest number any claim reached. The fix was always a better contract, never a better witness.
- **A weaker model shows its weakness in stages.** As tasks grow, its witnesses first get costlier, then its contracts get weaker, then it stops starting at all.

## Repository layout

| Path | What's in it |
|---|---|
| `MANIFESTO.md` | Why |
| `SPEC.md` | The language: contracts, claims, grades, the review graph, the two loops |
| `MILESTONES.md` | What has been built and what each run showed |
| `RESEARCH.md` | Open questions, each with a test |
| `spec/` | The witness form and the library, exactly as models are given them |
| `contracts/` | Contracts, plus task briefs in words |
| `witnesses/` | Admitted witnesses |
| `attempts/` | Every model run, kept as written |
| `tools/` | The `post` command (Rust), the graph renderer and the audit script |
| `mock/` | The viewer pages |

## Building

```
cd tools && cargo build --release
tools/target/release/post admit contracts/fib.contract witnesses/fib.wit
```

The store is a folder named by `POST_STORE`, `./store` by default. It is created on first use and isn't tracked.

`post` has six commands: `check` (quick), `admit` (deep), `run`, `hash`, `find` (search the store by contract) and `adopt`.

## License

MIT. See [LICENSE](LICENSE).
