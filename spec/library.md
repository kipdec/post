# POST library

Units already admitted to the store. A witness may call any of them with `@hash`. Each takes a number and gives a number. The names are labels for people; a call uses the hash.

| Label | Gives, for input n | Checked for n up to | Most steps in that range | Contract hash |
|---|---|---|---|---|
| fib | The nth Fibonacci number | 2,000 | 15,990 | `6203f5a1efd53506f204b60bd8b30f5b817a7fb9638c57f08c0e8d2b64e13e56` |
| pred | n − 1, and 0 for input 0 | 2,000 | 14,006 | `cc3dc20d5c410fddf1c05e75412a052551412261bdb69deada9065f69b7ca030` |
| half | n divided by 2, rounded down | 2,000 | 16,006 | `5c5ac5f93d636b4b04d026c3c8c66b520450e23bb1dbfcf5b45070b3918c2d6f` |
| isqrt | The square root of n, rounded down | 4,000 | 63,879 | `22ea2aaa72fa9bb0f4350a17349ccb91f55567c9795c743ba2fe6792387ba0e1` |
| log2 | The base-2 logarithm of n, rounded down, and 0 for input 0 | 4,000 | 64,098 | `4f518a200d59e9a3fbd8705eaeab14cced7909eb911b2475fe680ee108cd71fc` |

Steps grow in proportion to n for all five, at about 7 to 16 steps per unit of n.
