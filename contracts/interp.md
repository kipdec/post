# Brief for `interp.contract`

Write an interpreter for the POST witness form, in the witness form. It evaluates an encoded expression and reports how many steps the evaluation costs. The contract's claims are the test of it. This brief says in words what they mean.

## Input and output

The unit takes a pair `, fuel , term x`:

- `term` is an encoded witness-form expression, as described below. It contains no calls.
- `x` is the input of the encoded unit: what `$0` means at its top level.
- `fuel` is a number. It is always at least 4 × (the number of steps the evaluation costs) + 4. Use it to bound your repeats. Any fuel at or above that amount must give the same result.

The unit gives a pair `, value steps`:

- `value` is what the encoded expression evaluates to. It may be a number or a pair.
- `steps` is exactly the number of steps the specification charges for that evaluation (see "Steps" in the specification): one per token evaluated, a repeat's step expression charged each time it runs, and nothing for the branch of `?` that is not chosen.

## Encoded expressions

Every expression is a pair of a tag and a body.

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

Here a, b, c, z, s, count, start and step are themselves encoded expressions, nested to any depth.

## What must match the specification

- **Binding.** `$k` counts outward from the nearest binder, exactly as in the specification. Inside a repeat's step, `$0` is the current state and every outer value moves up by one. Repeats nest.
- **`?` is lazy.** Only the chosen branch is evaluated or charged. The other may be an expression that could not be evaluated at all.
- **`=`** compares whole values, and a number never equals a pair.

## What is not specified

What the unit gives for an expression that cannot be evaluated, such as adding a pair, or a `$k` that reaches past the outermost binder. No claim tests it.
