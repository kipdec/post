# Compiles a small named notation into the POST witness form (prefix, indexes for names).
import sys
def L(n): return ('lit', n)
def V(name): return ('var', name)
def A(a,b): return ('+',a,b)
def EQ(a,b): return ('=',a,b)
def IF0(c,z,s): return ('?',c,z,s)            # c is 0 -> z, else s
def IFEQ(a,b,t,e): return ('?',('=',a,b),e,t) # a equals b -> t, else e
def P(a,b): return (',',a,b)
def F(a): return ('<',a)
def S(a): return ('>',a)
def LET(name,val,body): return ('*',L(1),val,name,body)
def REP(cnt,init,name,body): return ('*',cnt,init,name,body)
def ME(a): return ('@.',a)
def emit(e, env):
    k=e[0]
    if k=='lit': return [str(e[1])]
    if k=='var':
        idx=max(i for i,n in enumerate(env) if n==e[1])
        return ['$%d'%(len(env)-1-idx)]
    if k=='*': return ['*']+emit(e[1],env)+emit(e[2],env)+emit(e[4],env+[e[3]])
    out=[k]
    for x in e[1:]: out+=emit(x,env)
    return out
def text(e, env): return ' '.join(emit(e, env))

# ----- encoded terms of the object language -----
def tlit(k): return P(L(0),k)
def tvar(): return P(L(1),L(0))
def tbin(tag,a,b): return P(L(tag),P(a,b))
def tif(c,z,s): return P(L(4),P(c,P(z,s)))
def tun(tag,a): return P(L(tag),a)
def call(fuel,term,x): return ME(P(fuel,P(term,x)))

def contract():
    n=V('n'); a=V('a'); b=V('b')
    one=['n']; two=['a','b']
    C=[]
    def c1(mx,e): C.append('claim measured %d %s'%(mx,text(e,one)))
    def c2(mx,e): C.append('claim2 measured %d %s'%(mx,text(e,two)))
    c1(50, EQ(call(L(8), tlit(n), L(7)), n))
    c1(50, EQ(call(L(8), tvar(), n), n))
    c2(20, EQ(call(L(16), tbin(2,tlit(a),tvar()), b), A(a,b)))
    c2(12, EQ(call(L(16), tbin(3,tlit(a),tvar()), b), EQ(a,b)))
    c2(12, EQ(call(L(16), tbin(5,tlit(a),tvar()), b), P(a,b)))
    c2(12, EQ(call(L(24), tun(6,tbin(5,tlit(a),tvar())), b), a))
    c2(12, EQ(call(L(24), tun(7,tbin(5,tlit(a),tvar())), b), b))
    c1(30, EQ(call(L(24), tif(tvar(), tlit(n), tun(6,tlit(L(3)))), L(0)), n))
    c1(30, EQ(call(L(24), tif(tvar(), tun(6,tlit(L(3))), tlit(n)), A(n,L(1))), n))
    T=tbin(2, tbin(2,tvar(),tlit(a)),
          tif(tbin(3,tvar(),tlit(L(3))), tun(7,tbin(5,tlit(a),tbin(2,tvar(),tvar()))), tlit(L(100))))
    c2(12, EQ(call(L(64), T, b), A(A(b,a), IFEQ(b,L(3),L(100),A(b,b)))))
    fuel=REP(n,L(16),'f',A(V('f'),L(8)))
    c1(40, EQ(call(fuel, REP(n,tvar(),'t',tbin(2,V('t'),tlit(L(1)))), L(5)), A(L(5),n)))
    c1(40, EQ(call(fuel, REP(n,tvar(),'t',tbin(2,tlit(L(1)),V('t'))), L(5)), A(n,L(5))))
    c1(40, EQ(call(fuel, REP(n,tlit(L(7)),'t',tif(tvar(),V('t'),tlit(L(9)))), L(0)), L(7)))
    c1(40, EQ(call(fuel, REP(n,tlit(L(7)),'t',tif(tvar(),tlit(L(9)),V('t'))), L(2)), L(7)))
    return 'takes pair\ngives any\n'+'\n'.join(C)+'\ntouches nothing\n'

def witness():
    inp=V('inp'); s=V('s')
    x=S(S(inp)); K=F(s); Vs=S(s)
    item=V('item'); rest=V('rest'); vs=V('vs'); pay=V('pay'); kind=V('kind')
    def cons(h,t): return P(h,t)
    def ev(t): return P(L(0),t)
    def ap(op): return P(L(1),op)
    # Eval branch: pay is a term
    tag=F(pay); arg=S(pay)
    binary=P(cons(ev(F(arg)), cons(ev(S(arg)), cons(ap(tag), rest))), vs)
    unary=P(cons(ev(arg), cons(ap(tag), rest)), vs)
    isif=P(cons(ev(F(arg)), cons(P(L(2),S(arg)), rest)), vs)
    eval_b=IFEQ(tag,L(0), P(rest,cons(arg,vs)),
           IFEQ(tag,L(1), P(rest,cons(x,vs)),
           IFEQ(tag,L(4), isif,
           IFEQ(tag,L(6), unary,
           IFEQ(tag,L(7), unary, binary)))))
    # Apply branch: pay is an op tag
    top=F(vs); nxt=F(S(vs)); below=S(S(vs))
    apply_b=IFEQ(pay,L(6), P(rest,cons(F(top),S(vs))),
            IFEQ(pay,L(7), P(rest,cons(S(top),S(vs))),
            IFEQ(pay,L(2), P(rest,cons(A(nxt,top),below)),
            IFEQ(pay,L(3), P(rest,cons(EQ(nxt,top),below)),
                           P(rest,cons(P(nxt,top),below))))))
    # Branch: pay is (z, s)
    branch_b=P(cons(ev(IF0(F(vs),F(pay),S(pay))), rest), S(vs))
    body=LET('item',F(K), LET('rest',S(K), LET('vs',Vs, LET('kind',F(item), LET('pay',S(item),
         IFEQ(kind,L(0),eval_b, IFEQ(kind,L(1),apply_b, branch_b)))))))
    # inside the lets, K and Vs refer to s, which is still in scope by name
    step=IFEQ(K,L(0), s, body)
    prog=F(S(REP(F(inp), P(cons(ev(F(S(inp))),L(0)), L(0)), 's', step)))
    return text(prog,['inp'])

if sys.argv[1]=='contract': print(contract(),end='')
else: print(witness())
