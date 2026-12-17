# Brief for `eval.contract`

Write an evaluator for a small expression language. The contract's claims are the test of it. This brief says in words what they mean.

## Input and output

The unit takes a pair `, fuel , term x`:

- `term` is an encoded expression, as described below.
- `x` is the value of the expression's one variable.
- `fuel` is a number. It is always at least 4 × (the number of nodes in `term`) + 4. Use it to bound your repeats, since the form has no unbounded loop. Any fuel at or above that amount must give the same result.

The unit gives the value of `term`. That may be a number or a pair.

## Encoded expressions

Every expression is a pair of a tag and a body.

| Expression | Encoding | Value |
|---|---|---|
| A number k | `, 0 k` | k |
| The variable | `, 1 0` | x |
| Add a and b | `, 2 , a b` | The sum of the values of a and b |
| Equal a and b | `, 3 , a b` | 1 if the values of a and b are equal, else 0 |
| Choose on c | `, 4 , c , z s` | If the value of c is 0, the value of z. Otherwise the value of s. |
| Pair a and b | `, 5 , a b` | The pair of the values of a and b |
| First of a | `, 6 a` | The first part of the value of a |
| Second of a | `, 7 a` | The second part of the value of a |

Here a, b, c, z and s are themselves encoded expressions, nested to any depth.

## Choose must not evaluate the branch it does not take

In `, 4 , c , z s`, only one of z and s is evaluated. The other may be an expression that could not be evaluated at all, such as the first part of a number. The claims test this.

## What is not specified

What the unit gives for an expression that cannot be evaluated, such as adding a pair. No claim tests it.
