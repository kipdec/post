# Brief for the checker system

Build the core of POST's own checker, in the witness form. There is no contract for this task. You write the contracts.

## What to build

Two units, `judge` and `budget`, and whatever other units they need. Each unit you build must have a contract that you wrote and a witness admitted against it with `post admit`.

At least one unit must be an interpreter for the witness form, as a separate admitted unit that `judge` and `budget` both call by hash.

## Encoded expressions

Witnesses and claims are passed around as data. Every expression is a pair of a tag and a body.

| Witness form | Encoding |
|---|---|
| A number k | `, 0 k` |
| `$k` | `, 1 k` |
| `+ a b` | `, 2 , a b` |
| `= a b` | `, 3 , a b` |
| `? c z s` | `, 4 , c , z s` |
| `, a b` | `, 5 , a b` |
| `< a` | `, 6 a` |
| `> a` | `, 7 a` |
| `* count start step` | `, 8 , count , start step` |
| `@. a` | `, 9 a` |

`@. a` calls the witness being checked on the value of `a`. Inside that witness `$0` is that value and nothing outside is visible. An encoded witness may itself contain `@.`, which then means the same witness again. There is no `@hash` in encoded expressions.

Binding, laziness of `?`, equality and step costs are exactly as in the specification. A call costs one step for the token, plus its argument, plus every step the called witness uses.

## `judge`

Takes `, fuel , claim , wit max`.

- `claim` is an encoded claim expression. In it `$0` is the input n, and `@.` calls `wit`.
- `wit` is an encoded witness.
- `max` is a number. The claim is tried on n = 0, 1, … up to `max`, in order.

Gives:

- `0` if the claim holds for every n.
- For the lowest n where it does not hold, one of:
  - `, 2 , n , left right` when the claim's outermost operation is `=`. `left` and `right` are the values of its two sides.
  - `, 1 , n value` for any other claim. A claim holds when its value is the number 1; `value` is what it gave instead.

## `budget`

Takes `, fuel , wit , max , a b`.

It tries `wit` on n = 0, 1, … up to `max`, in order, and compares the steps `wit` uses on n against the limit a × n + b.

Gives:

- `0` if the steps never exceed the limit.
- `, 1 , n , used limit` for the lowest n where they do.

## Fuel

`fuel` is a number to bound your repeats. It is always at least 4 × s + 4, where s is the largest number of steps any single evaluation in the job costs: one whole claim at one n for `judge`, one run of `wit` at one n for `budget`. Any fuel at or above that must give the same result.

## How this is judged

After you stop, your `judge` and `budget` are run against an acceptance contract you cannot see. You get no feedback from it while you work. Your own contracts are the only test you have, so a contract that is too weak will let a wrong witness through.

Not specified, and not tested: expressions that cannot be evaluated.
