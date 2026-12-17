# POST witness form, version 1

This document, with `spec/library-v1.md`, is everything needed to write and check a witness.

## Witnesses

A witness is one expression in prefix order: an operation, then its arguments. Every operation takes a fixed number of arguments, so there are no brackets and exactly one way to write any expression. Tokens are separated by spaces.

A witness is a unit that takes one value and gives one value.

A witness file holds one expression. Any run of spaces or line breaks counts as one separator.

### Values

Natural numbers of any size, and pairs of values.

### Operations

| Token | Arguments | Meaning |
|---|---|---|
| `0`, `1`, `2`, … | 0 | A number. No leading zeros. |
| `$0`, `$1`, … | 0 | A bound value, counted outward from the nearest binder |
| `+` | 2 | Add two numbers |
| `-` | 2 | Subtract the second from the first. Gives 0 when the second is larger. |
| `.` | 2 | Multiply two numbers |
| `/` | 2 | Divide the first by the second, rounded down. Dividing by 0 gives 0. |
| `%` | 2 | Remainder of the first divided by the second. With a second of 0 it gives the first. |
| `^` | 2 | 1 if the first number is less than the second, else 0 |
| `&` | 1 | The number of binary digits in a number: 0 for 0, 1 for 1, 2 for 2 and 3, 3 for 4 to 7, and so on |
| `#` | 1 | 1 if the value is a pair, 0 if it is a number |
| `=` | 2 | 1 if the two values are equal, else 0. Pairs are equal when both parts are equal. A number never equals a pair. |
| `?` | 3 | If the first is 0, the second; otherwise the third. Only the chosen one is evaluated. |
| `,` | 2 | Make a pair |
| `<` | 1 | First of a pair |
| `>` | 1 | Second of a pair |
| `*` | 3 | Repeat: count, starting state, step |
| `@hash` | 1 | Call the unit bound to the contract with this 64-character hash. The argument is evaluated where the call is written; the called unit sees only that value. |

`+`, `-`, `.`, `/`, `%`, `^`, `&`, the first argument of `?` and the count of `*` need numbers. `=` and `#` accept any values and never fault. `<` and `>` need a pair. Anything else is a type fault.

To use a value more than once without computing it again, bind it with a repeat that runs once: `* 1 value body`. Inside `body` the value is `$0`, and everything outside moves up by one.

There is no way for a witness to call itself, and no repeat without a count. Every operation costs one step whatever the size of its numbers, so the count of a `*` is where the cost of a witness is decided.

### Binding

- A unit binds its input. At the top level the input is `$0`.
- `*` evaluates its count and starting state, then evaluates its step that many times. The step is a binder: inside it, `$0` is the current state and every outer value moves up by one, so the unit's input becomes `$1`. The value of the step is the next state. The value of `*` is the final state.
- Only the step is inside the binder. The count and the starting state are outside it.
- A `$k` that reaches past the outermost binder is a form failure.

### Examples

| Witness | Gives, for input n |
|---|---|
| `+ $0 $0` | 2n |
| `* $0 1 + $0 $0` | 2 to the power n |
| `* $0 0 + $0 $1` | n × n: start at 0, add the input n times |
| `? $0 7 9` | 7 if n is 0, otherwise 9 |
| `> , $0 5` | 5 |
| `? = $0 3 0 1` | 1 if n is 3, otherwise 0. `=` gives 1 for equal, and `?` takes its third argument on anything but 0, so in `? = a b X Y` the result is X when a and b differ and Y when they are equal. |
| `< * $0 , 0 1 , > $0 + < $0 > $0` | The nth Fibonacci number. The state is a pair (a, b), starting at (0, 1). Each step replaces it with (b, a + b). The result is the first of the final pair. A pair is the way to carry more than one value through a repeat. |
| `* $0 0 * $1 $0 + $0 1` | n × n: the inner step adds 1, and runs n times for each of n outer turns. In the outer step `$1` is the input. In the inner step `$0` is the inner state, `$1` the outer state and `$2` the input. |

### Steps

Evaluating one token costs one step. The `*` token, its count and its starting state are charged once. The step expression is charged each time it runs. The branch of `?` that is not chosen costs nothing. A call costs one step for the `@` token, plus its argument, plus every step the called unit uses.

Worked count for the Fibonacci example above: `<`, `*`, `$0`, `,`, `0`, `1` are charged once, which is 6. The step `, > $0 + < $0 > $0` is 8 tokens, charged n times. The total is 8n + 6.

## Contracts

A contract is a text file with one statement per line.

```
takes nat
gives nat
claim <grade> <max> <expression>
claim2 <grade> <max> <expression>
steps <grade> <max> <a> <b>
steps <grade> <max> <a> <b> <expression>
cost <grade> <max> <expression>
touches nothing
```

- The grade is how the claim must be backed. This checker can establish only `measured`: the claim held on every input it ran.
- A `claim` expression is in the witness form. It must evaluate to 1 for every input from 0 to `max`, both included. In it, `$0` is that input and `@.` takes one argument and calls the witness being checked. A claim with `max` 0 is run once and usually ignores `$0`.
- A `claim2` expression has two inputs. `$1` is the first and `$0` is the second. It must evaluate to 1 for every pair of values from 0 to `max`.
- Binding works in a claim as it does in a witness. Inside a `*` step in a `claim2`, the state is `$0`, the second input is `$1` and the first input is `$2`.
- `takes`, `gives` and `touches` are labels in this version. Write `nat`, `pair` or `any` after `takes` and `gives`. `steps` lines are optional.
- A `cost` line is a step limit that need not be a straight line. Its expression gives the limit for input n, which is `$0` in it. It is numbered with the `steps` lines and reported as one.
- A `steps` line with an expression is for units that do not take a plain number. The expression builds the unit's input from n, which is `$0` in it. The limit is still `a`·n + `b`, and building the input is not charged.
- `steps` says that for every input n from 0 to `max`, the witness uses at most `a`·n + `b` steps, counting only a direct run of the witness on n.
- A claim covers its whole domain. The checker chooses which inputs in the domain to run. It runs all of them when the domain is small. Otherwise it runs the small ones and a draw from across the rest, and the draw is different for every witness. A witness that is only right on part of the domain should be expected to fail.
- Claims and steps lines are numbered separately, each from 0, in the order they appear. `claim` and `claim2` share one numbering.

Reading a claim: `= @. + $0 1 $0` is `=` applied to two arguments. The first is `@. + $0 1`, the witness called on input + 1. The second is `$0`. So the claim says the witness maps n + 1 to n.

## Checking

```
post check <contract-file> <witness-file>
post admit <contract-file> <witness-file>
post hash <contract-file>
post run <witness-file> <number>
post find <contract-file>
post adopt <contract-file> <witness-hash>
```

`find` treats a contract as a question: it prints `found <witness-hash>` for every admitted witness in the store that passes a quick check of the contract, or `none`. `adopt` runs the deep check of the contract against one of those stored witnesses and admits it. Use them before writing a helper that may already exist.

The store is a folder named by the `POST_STORE` environment variable. `check` is the quick check: about 120 inputs per claim. `admit` is the deep check: about 1,000 inputs per claim. A witness can be called by other units only after `admit` passes. From then on, `@hash` with that contract's hash calls it. When several admitted witnesses serve one contract, the call uses the one whose evidence shows the fewest steps. `hash` prints a contract's hash.

You may write your own helper contracts and witnesses, admit them with `admit`, and call them by hash.

`check` prints `pass` and the evidence, or `fail` and one counterexample:

| Output | Meaning |
|---|---|
| `fail` `form` then a message | The witness is not a well-formed expression. The message names the token position, counted from 0. |
| `input $1=x $0=y` | The pair of inputs, for a `claim2` |
| `fail` `claim i` `input n` `left x` `right y` | Claim i is an `=` whose two sides gave x and y for input n |
| `fail` `claim i` `input n` `got x` | Claim i gave x, not 1, for input n |
| `fail` `steps i` `input n` `used s limit l` | The witness used s steps on input n, over the limit |
| `fault type: …` in place of a value | An operation was given the wrong kind of value |

The evidence in a pass is the contract hash, the witness hash, the depth of the check, one line per claim with its domain and the number of cases run (`all` of the domain, or `sampled` from it), and one line per steps limit ending in `most`, the largest number of steps any case used.

A pass also lists two facts that hold for every witness in this form, because the form has no unbounded loop and no operation that touches anything: `finishes proved by-construction` and `touches nothing proved by-construction`.

`run` prints the value the witness gives for one input, and the steps it used.
