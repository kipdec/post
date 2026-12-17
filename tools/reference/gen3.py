import sys, os
here=os.path.dirname(os.path.abspath(__file__)); ref=os.path.join(here,'..','ref')
exec(open(os.path.join(ref,'gen.py')).read().split("if sys.argv[1]=='contract'")[0])
g2=open(os.path.join(ref,'gen2.py')).read()
exec(g2[g2.index('# ----- encode a witness-form'):g2.index('def contract():')])
_enc0=enc
def enc(textsrc):
    # as before, plus `@. a` encoded as `, 9 a`
    toks=textsrc.split(); pos=[0]
    def t():
        k=toks[pos[0]]; pos[0]+=1
        if k=='@.': return P(L(9),t())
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
def CALL(h,a): return ('@'+h,a)
n=V('n'); a=V('a'); b=V('b'); one=['n']; two=['a','b']
def lines(head,C): return head+'\n'.join(C)+'\ntouches nothing\n'
def mk():
    C=[]
    def c1(mx,e): C.append('claim measured %d %s'%(mx,text(e,one)))
    def c2(mx,e): C.append('claim2 measured %d %s'%(mx,text(e,two)))
    return C,c1,c2
PRED='< * $0 , 0 0 , > $0 + > $0 1'
FIB='< * $0 , 0 1 , > $0 + < $0 > $0'

def interp_contract():
    C,c1,c2=mk()
    def run(fuel,term,x,wit): return ME(P(fuel,P(term,P(x,wit))))
    lin=REP(n,L(64),'f',A(V('f'),L(64)))
    c1(30, EQ(run(L(8),enc('$0'),n,L(0)), P(n,L(1))))
    c2(10, EQ(run(L(32),enc('< , + $0 1 5'),A(a,b),L(0)), P(A(A(a,b),L(1)),L(6))))
    c1(20, EQ(run(lin,enc(FIB),n,L(0)), P(native(FIB), A(L(6),REP(n,L(0),'k',A(V('k'),L(8)))))))
    c1(20, EQ(run(lin,enc('? $0 7 < 3'),L(0),L(0)), P(L(7),L(3))))
    c1(20, EQ(run(lin,enc('+ @. + $0 1 1'),n,enc(PRED)), P(A(n,L(1)), A(L(19),REP(n,L(0),'k',A(V('k'),L(7)))))))
    return lines('takes pair\ngives pair\n',C)
def interp_wit():
    inp=V('inp'); s=V('s'); K=F(s)
    item=V('item'); rest=V('rest'); vs=V('vs'); cnt=V('cnt'); pay=V('pay'); kind=V('kind')
    wit=S(S(S(inp)))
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
    iscall=st(cons(ev(arg,env), cons(P(L(5),L(0)), rest)), vs, c1)
    eval_b=IFEQ(tag,L(0), st(rest,cons(arg,vs),c1),
           IFEQ(tag,L(1), st(rest,cons(lookup,vs),c1),
           IFEQ(tag,L(4), isif,
           IFEQ(tag,L(6), unary,
           IFEQ(tag,L(7), unary,
           IFEQ(tag,L(8), isrep,
           IFEQ(tag,L(9), iscall, binary)))))))
    top=F(vs); nxt=F(S(vs)); below=S(S(vs))
    apply_b=IFEQ(pay,L(6), st(rest,cons(F(top),S(vs)),cnt),
            IFEQ(pay,L(7), st(rest,cons(S(top),S(vs)),cnt),
            IFEQ(pay,L(2), st(rest,cons(A(nxt,top),below),cnt),
            IFEQ(pay,L(3), st(rest,cons(EQ(nxt,top),below),cnt),
                           st(rest,cons(P(nxt,top),below),cnt)))))
    branch_b=st(cons(ev(IF0(top,F(F(pay)),S(F(pay))), S(pay)), rest), S(vs), cnt)
    repa_b=st(cons(ev(F(pay),S(S(pay))), cons(P(L(4),P(P(L(0),top),S(pay))), rest)), S(vs), cnt)
    i=F(F(pay)); nn=S(F(pay)); stp=F(S(pay)); renv=S(S(pay))
    loop_b=IFEQ(i,nn, st(rest,vs,cnt),
           st(cons(ev(stp,cons(top,renv)), cons(P(L(4),P(P(A(i,L(1)),nn),S(pay))), rest)), S(vs), cnt))
    call_b=st(cons(ev(wit,cons(top,L(0))), rest), S(vs), cnt)
    body=LET('item',F(K), LET('rest',S(K), LET('vs',F(S(s)), LET('cnt',S(S(s)), LET('kind',F(item), LET('pay',S(item),
         IFEQ(kind,L(0),eval_b, IFEQ(kind,L(1),apply_b, IFEQ(kind,L(2),branch_b, IFEQ(kind,L(3),repa_b, IFEQ(kind,L(4),loop_b, call_b)))))))))))
    step=IFEQ(K,L(0), s, body)
    init=st(cons(ev(F(S(inp)), cons(F(S(S(inp))),L(0))), L(0)), L(0), L(0))
    return text(LET('fin', REP(F(inp), init, 's', step), P(F(F(S(V('fin')))), S(S(V('fin'))))), ['inp'])

def leq_contract():
    C,c1,c2=mk()
    c2(14, EQ(ME(P(a,A(a,b))), L(1)))
    c2(14, EQ(ME(P(A(A(a,b),L(1)),a)), L(0)))
    return lines('takes pair\ngives nat\n',C)
def leq_wit():
    inp=V('inp'); s=V('s')
    return text(S(REP(A(S(inp),L(1)), P(L(0),L(0)), 's', P(A(F(s),L(1)), IFEQ(F(s),F(inp),L(1),S(s))))), ['inp'])

def judge_wit(HI):
    inp=V('inp'); s=V('st'); fuel=F(inp); claim=F(S(inp)); wit=F(S(S(inp))); mx=S(S(S(inp)))
    nn=F(s); res=S(s)
    def I(term,x): return CALL(HI, P(fuel,P(term,P(x,wit))))
    go=IFEQ(F(claim),L(3),
        LET('l',F(I(F(S(claim)),nn)), LET('r',F(I(S(S(claim)),nn)),
            IFEQ(V('l'),V('r'), P(A(nn,L(1)),L(0)), P(nn,P(L(2),P(nn,P(V('l'),V('r')))))))),
        LET('g',F(I(claim,nn)), IFEQ(V('g'),L(1), P(A(nn,L(1)),L(0)), P(nn,P(L(1),P(nn,V('g')))))))
    return text(S(REP(A(mx,L(1)), P(L(0),L(0)), 'st', IFEQ(res,L(0),go,s))), ['inp'])
def budget_wit(HI,HL):
    inp=V('inp'); s=V('st'); fuel=F(inp); wit=F(S(inp)); mx=F(S(S(inp))); ca=F(S(S(S(inp)))); cb=S(S(S(S(inp))))
    nn=F(s); res=S(s)
    go=LET('u',S(CALL(HI,P(fuel,P(wit,P(nn,wit))))), LET('lim',REP(nn,cb,'l',A(V('l'),ca)),
        IFEQ(CALL(HL,P(V('u'),V('lim'))),L(1), P(A(nn,L(1)),L(0)), P(nn,P(L(1),P(nn,P(V('u'),V('lim'))))))))
    return text(S(REP(A(mx,L(1)), P(L(0),L(0)), 'st', IFEQ(res,L(0),go,s))), ['inp'])

def accept_judge():
    C,c1,c2=mk()
    def J(fuel,claim,wit,mx): return ME(P(fuel,P(claim,P(wit,mx))))
    predc=enc('= @. + $0 1 $0')
    c1(10, EQ(J(L(512),predc,enc(PRED),n), L(0)))
    c1(10, EQ(J(L(512),predc,enc('$0'),n), P(L(2),P(L(0),P(L(1),L(0))))))
    idc=enc('= @. $0 $0')
    trap=tif(tbin(3,enc('$0'),tlit(n)), enc('$0'), tlit(L(77)))       # ? = $0 n $0 77
    c1(10, EQ(J(L(128),idc,trap,L(10)), P(L(2),P(n,P(L(77),n)))))
    trap2=tif(tbin(3,enc('$0'),tlit(A(n,L(11)))), enc('$0'), tlit(L(77)))
    c1(10, EQ(J(L(128),idc,trap2,L(10)), L(0)))
    bit=enc('? @. $0 1 = @. $0 1')
    c1(1,  EQ(J(L(128),bit,enc('$0'),n), L(0)))
    c1(6,  EQ(J(L(128),bit,enc('$0'),A(n,L(2))), P(L(1),P(L(2),L(0)))))
    c1(6,  EQ(J(L(128),bit,enc('+ $0 $0'),A(n,L(1))), P(L(1),P(L(1),L(0)))))
    fibc=enc('= @. + $0 2 + @. + $0 1 @. $0')
    c1(6,  EQ(J(L(1024),fibc,enc(FIB),n), L(0)))
    c1(6,  EQ(J(L(1024),fibc,enc(PRED),A(n,L(1))), P(L(2),P(L(0),P(L(1),L(0))))))
    return lines('takes pair\ngives any\n',C)
def accept_budget():
    C,c1,c2=mk()
    def B(fuel,wit,mx,ca,cb): return ME(P(fuel,P(wit,P(mx,P(ca,cb)))))
    c1(8, EQ(B(L(512),enc(FIB),L(8),L(8),A(n,L(6))), L(0)))
    c1(5, EQ(B(L(512),enc(FIB),L(8),L(8),n), P(L(1),P(L(0),P(L(6),n)))))
    # 7n + 6 + c against 8n + 6: first failure at n = c + 1
    c1(6, EQ(B(L(512),enc(FIB),L(8),L(7),A(n,L(6))),
             P(L(1),P(A(n,L(1)),P(A(L(14),REP(n,L(0),'k',A(V('k'),L(8)))), A(A(L(13),n),REP(n,L(0),'k',A(V('k'),L(7)))))))))
    c1(6, EQ(B(L(512),enc(PRED),A(n,L(2)),L(7),L(6)), L(0)))
    c1(6, EQ(B(L(512),enc(PRED),A(n,L(2)),L(7),L(5)), P(L(1),P(L(0),P(L(6),L(5))))))
    c1(8, EQ(B(L(64),enc('? $0 7 < 3'),L(0),L(0),A(n,L(3))), L(0)))
    return lines('takes pair\ngives any\n',C)

m=sys.argv[1]
out={'interp-contract':interp_contract,'interp-wit':interp_wit,'leq-contract':leq_contract,'leq-wit':leq_wit,
     'accept-judge':accept_judge,'accept-budget':accept_budget}
if m=='judge-wit': print(judge_wit(sys.argv[2]))
elif m=='budget-wit': print(budget_wit(sys.argv[2],sys.argv[3]))
else: print(out[m](), end='' if 'contract' in m or 'accept' in m else '\n')
