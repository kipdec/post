import sys, subprocess, os, random
P, store, contract, wit, n = sys.argv[1:6]
toks = open(wit).read().split(); random.seed(1)
idx = [i for i,t in enumerate(toks) if t in '<>' or t.isdigit() or (t[0]=='$')]
random.shuffle(idx); idx = idx[:int(n)]
caught = 0; missed = []
for i in idx:
    m = toks[:]; t = toks[i]
    m[i] = '>' if t=='<' else '<' if t=='>' else str(int(t)+1) if t.isdigit() else '$'+str(int(t[1:])+1)
    open('/tmp/_m.wit' if False else os.path.join(os.path.dirname(store),'_m.wit'),'w').write(' '.join(m))
    try:
        out = subprocess.run([P,'check',contract,os.path.join(os.path.dirname(store),'_m.wit')],env={'POST_STORE':store},capture_output=True,text=True,timeout=60).stdout
    except subprocess.TimeoutExpired: out='fail timeout'
    if out.startswith('pass'): missed.append((i,t))
    else: caught += 1
print(f'{caught}/{len(idx)} mutants caught; survived at {missed}')
