import sys
sys.argv_saved=sys.argv; 
from importlib import util
spec=util.spec_from_file_location('g', __file__.replace('gen2.py','gen.py'))
src=open(__file__.replace('gen2.py','gen.py')).read().split("if sys.argv[1]=='contract'")[0]
exec(src)

# ----- encode a witness-form expression (no calls) as a term of the object language -----
def enc(textsrc):
    toks=textsrc.split(); pos=[0]
    def t():
        k=toks[pos[0]]; pos[0]+=1
        if k=='+': return P(L(2),P(t(),t()))
        if k=='=': return P(L(3),P(t(),t()))
        if k=='?': return P(L(4),P(t(),P(t(),t())))
        if k==',': return P(L(5),P(t(),t()))
        if k=='<': return P(L(6),t())
        if k=='>': return P(L(7),t())
        if k=='*': return P(L(8),P(t(),P(t(),t())))
        if k[0]=='$': return P(L(1),L(int(k[1:])))
        return P(L(0),L(int(k)))
    e=t(); assert pos[0]==len(toks); return e
def native(textsrc):
    # the same expression, to run directly; its $0 is the claim input named n
    toks=textsrc.split(); pos=[0]
    def t(env):
        k=toks[pos[0]]; pos[0]+=1
        if k in '+=,': return (k,t(env),t(env))
        if k=='?': return ('?',t(env),t(env),t(env))
        if k in '<>': return (k,t(env))
        if k=='*':
            c=t(env); i=t(env); nm='b%d'%len(env); return ('*',c,i,nm,t(env+[nm]))
        if k[0]=='$': return V(env[len(env)-1-int(k[1:])])
        return L(int(k))
    return t(['n'])

def contract():
    n=V('n'); a=V('a'); b=V('b'); one=['n']; two=['a','b']; C=[]
    def c1(mx,e): C.append('claim measured %d %s'%(mx,text(e,one)))
    def c2(mx,e): C.append('claim2 measured %d %s'%(mx,text(e,two)))
    lin=REP(n,L(64),'f',A(V('f'),L(64)))                       # 64n + 64
    quad=REP(n,L(64),'f',A(V('f'),REP(n,L(32),'g',A(V('g'),L(32)))))  # 32n^2 + 32n + 64
    c1(40, EQ(call(L(8), tlit(n), L(7)), P(n,L(1))))
    c1(40, EQ(call(L(8), enc('$0'), n), P(n,L(1))))
    c2(12, EQ(call(L(16), tbin(2,tlit(a),enc('$0')), b), P(A(a,b),L(3))))
    c2(12, EQ(call(L(16), tbin(3,tlit(a),enc('$0')), b), P(EQ(a,b),L(3))))
    c2(12, EQ(call(L(32), tun(6,tbin(5,tlit(a),enc('$0'))), b), P(a,L(4))))
    c2(12, EQ(call(L(32), tun(7,tbin(5,tlit(a),enc('$0'))), b), P(b,L(4))))
    c1(30, EQ(call(L(32), tif(enc('$0'), tlit(n), enc('< 3')), L(0)), P(n,L(3))))
    c1(30, EQ(call(L(32), tif(enc('$0'), enc('< 3'), tlit(n)), A(n,L(1))), P(n,L(3))))
    sq='* $0 0 + $0 $1'
    c1(30, EQ(call(lin, enc(sq), n), P(native(sq), A(L(3),REP(n,L(0),'k',A(V('k'),L(3)))))))
    fib='< * $0 , 0 1 , > $0 + < $0 > $0'
    c1(30, EQ(call(lin, enc(fib), n), P(native(fib), A(L(6),REP(n,L(0),'k',A(V('k'),L(8)))))))
    let='* 1 , $0 $0 + < $0 > $0'
    c1(30, EQ(call(L(64), enc(let), n), P(A(n,n),L(10))))
    half='< * $0 , 0 0 ? > $0 , < $0 1 , + < $0 1 0'
    c1(40, EQ(F(call(lin, enc(half), n)), native(half)))
    nest='* $0 0 * $1 $0 + $0 1'
    stepsq=A(L(3),REP(n,L(0),'k',A(V('k'),A(L(3),REP(n,L(0),'j',A(V('j'),L(3)))))))  # 3 + n(3n+3)
    c1(12, EQ(call(quad, enc(nest), n), P(native(nest), stepsq)))
    cube='* $0 0 * $1 $0 + $0 $2'
    c1(10, EQ(call(quad, enc(cube), n), P(native(cube), stepsq)))
    isq='< * $0 , 0 0 ? = > $0 + < $0 < $0 , < $0 + > $0 1 , + < $0 1 0'
    c1(40, EQ(F(call(lin, enc(isq), n)), native(isq)))
    multi='< * + $0 2 , 0 $0 , + < $0 1 > $0'
    c1(30, EQ(call(lin, enc(multi), n), P(native(multi), A(L(22),REP(n,L(0),'k',A(V('k'),L(7)))))))
    return 'takes pair\ngives pair\n'+'\n'.join(C)+'\ntouches nothing\n'

def witness():
    inp=V('inp'); s=V('s'); K=F(s)
    item=V('item'); rest=V('rest'); vs=V('vs'); cnt=V('cnt'); pay=V('pay'); kind=V('kind')
    def cons(h,t): return P(h,t)
    def ev(t,env): return P(L(0),P(t,env))
    def ap(op): return P(L(1),op)
    def st(k,v,c): return P(k,P(v,c))
    t=F(pay); env=S(pay); tag=F(t); arg=S(t); c1=A(cnt,L(1))
    lookup=F(REP(arg,env,'e',S(V('e'))))
    binary=st(cons(ev(F(arg),env), cons(ev(S(arg),env), cons(ap(tag),rest))), vs, c1)
    unary=st(cons(ev(arg,env), cons(ap(tag),rest)), vs, c1)
    isif=st(cons(ev(F(arg),env), cons(P(L(2),P(S(arg),env)), rest)), vs, c1)
    isrep=st(cons(ev(F(arg),env), cons(P(L(3),P(F(S(arg)),P(S(S(arg)),env))), rest)), vs, c1)
    eval_b=IFEQ(tag,L(0), st(rest,cons(arg,vs),c1),
           IFEQ(tag,L(1), st(rest,cons(lookup,vs),c1),
           IFEQ(tag,L(4), isif,
           IFEQ(tag,L(6), unary,
           IFEQ(tag,L(7), unary,
           IFEQ(tag,L(8), isrep, binary))))))
    top=F(vs); nxt=F(S(vs)); below=S(S(vs))
    apply_b=IFEQ(pay,L(6), st(rest,cons(F(top),S(vs)),cnt),
            IFEQ(pay,L(7), st(rest,cons(S(top),S(vs)),cnt),
            IFEQ(pay,L(2), st(rest,cons(A(nxt,top),below),cnt),
            IFEQ(pay,L(3), st(rest,cons(EQ(nxt,top),below),cnt),
                           st(rest,cons(P(nxt,top),below),cnt)))))
    branch_b=st(cons(ev(IF0(top,F(F(pay)),S(F(pay))), S(pay)), rest), S(vs), cnt)
    repa_b=st(cons(ev(F(pay),S(S(pay))), cons(P(L(4),P(P(L(0),top),S(pay))), rest)), S(vs), cnt)
    i=F(F(pay)); n=S(F(pay)); stp=F(S(pay)); renv=S(S(pay))
    loop_b=IFEQ(i,n, st(rest,vs,cnt),
           st(cons(ev(stp,cons(top,renv)), cons(P(L(4),P(P(A(i,L(1)),n),S(pay))), rest)), S(vs), cnt))
    body=LET('item',F(K), LET('rest',S(K), LET('vs',F(S(s)), LET('cnt',S(S(s)), LET('kind',F(item), LET('pay',S(item),
         IFEQ(kind,L(0),eval_b, IFEQ(kind,L(1),apply_b, IFEQ(kind,L(2),branch_b, IFEQ(kind,L(3),repa_b, loop_b))))))))))
    step=IFEQ(K,L(0), s, body)
    init=st(cons(ev(F(S(inp)), cons(S(S(inp)),L(0))), L(0)), L(0), L(0))
    return text(LET('fin', REP(F(inp), init, 's', step), P(F(F(S(V('fin')))), S(S(V('fin'))))), ['inp'])

if sys.argv[1]=='contract': print(contract(),end='')
else: print(witness())
