# POST library, version 1

Units admitted to the store. A witness may call any of them with `@hash`. The names are labels for people; a call uses the hash.

| Label | Gives, for input n | Domain | Cost limit in steps | Contract hash |
|---|---|---|---|---|
| fib | The nth Fibonacci number | 0 to 2,000 | 8n + 6 | `6203f5a1efd53506f204b60bd8b30f5b817a7fb9638c57f08c0e8d2b64e13e56` |
| isqrt | The square root of n, rounded down | 0 to 1,000,000,000,000 | 16 × (binary digits of n) + 60 | `0d51193c7ce37a8037731637db3b2677cd90a7caf539ce04d60c31142eafecfc` |
| prime | 1 if n is prime, else 0 | 0 to 1,000,000,000 | 20 × 2^(binary digits of n ÷ 2) + 200 | `3eccc4df17fb01ba222fa2de8944303eed8e151737165d17e75353034e9d1a75` |

Predecessor, halving and base-2 logarithm were units in version 0. In version 1 they are single operations (`- n 1`, `/ n 2`, `& n`), so they are no longer in the library.

To look for a unit that is not listed, write the contract for what you need and run `post find <contract-file>`. It prints the hash of every admitted witness that passes a quick check of your contract. `post adopt <contract-file> <witness-hash>` then admits that witness to your contract, and you can call it by your contract's hash without writing anything.
