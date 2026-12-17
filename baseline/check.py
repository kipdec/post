"""Python baseline checker: the same claims as contracts/*.contract, with no step limit.

usage: python3 check.py <task> <file.py>     (the file defines f(n))
"""
import sys, runpy

def sq(n): return n * n

CLAIMS = {
    "pred": [
        (range(0, 1), lambda f, n: (f(0), 0)),
        (range(0, 101), lambda f, n: (f(n + 1), n)),
    ],
    "half": [
        (range(0, 61), lambda f, n: (f(n + n), n)),
        (range(0, 61), lambda f, n: (f(n + n + 1), n)),
    ],
    "isqrt": [
        (range(0, 41), lambda f, n: (f(sq(n)), n)),
        (range(0, 41), lambda f, n: (f(sq(n) + n + n), n)),
        (range(0, 301), lambda f, n: (f(n + 1) in (f(n), f(n) + 1), True)),
    ],
    "log2": [
        (range(0, 1), lambda f, n: (f(0), 0)),
        (range(0, 12), lambda f, n: (f(2 ** n), n)),
        (range(0, 12), lambda f, n: (f(2 ** (n + 1) - 1), n)),
        (range(0, 301), lambda f, n: (f(n + 1) in (f(n), f(n) + 1), True)),
    ],
}

def main():
    task, path = sys.argv[1], sys.argv[2]
    try:
        f = runpy.run_path(path)["f"]
    except Exception as e:
        print(f"fail\nform\n{type(e).__name__}: {e}"); sys.exit(1)
    for i, (inputs, claim) in enumerate(CLAIMS[task]):
        for n in inputs:
            try:
                left, right = claim(f, n)
            except Exception as e:
                print(f"fail\nclaim {i}\ninput {n}\ngot fault {type(e).__name__}: {e}"); sys.exit(1)
            if left != right:
                print(f"fail\nclaim {i}\ninput {n}\nleft {left}\nright {right}"); sys.exit(1)
    print("pass")

main()
