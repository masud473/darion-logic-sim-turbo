"""riscv_soc.py <single|multi|pipe> <en|cg> <output folder>: writes a gate-level RISC-V system as <name>.v and <name>.json.
Used by tests/riscv_test.py, which generates the netlists when they are missing, so none are kept in git.
Gate-level flops only (DFFSRX1), 2-input gates. CPU (RV32E subset + MUL), program ROM (one 64-word bank per program, chosen by sel),
64-word RAM, 32-bit timer, UART transmitter. en = registers hold through a mux in front of D, cg = latch-based clock gating per word."""
import sys,os,io,contextlib
W=os.path.dirname(os.path.abspath(__file__)); R=os.path.dirname(os.path.dirname(W)); sys.path[:0]=[os.environ.get('REACTOR_DIR') or R+'/reactor',W]; sys.path.append(R)
import riscv_programs as rv
core,style,OUT=sys.argv[1:4]; name=f'{core}_{style}'; B=[]; wires=[]; H={}; P=['clk','rst_n']; Q=[]; cnt=dict(ff=0,lat=0)
def new(): x=f'n{len(wires)}'; wires.append(x); return x
def raw(op,*a,o=None): o=o or new(); B.append(f'{op} g{len(B)} ({o}, {", ".join(a)});'); return o
def g(op,a,b=None):                                              # constant folding + sharing of equal gates
    if op=='not':
        if a in '01': return '10'[int(a)]
        k=(op,a)
    else:
        if a>b: a,b=b,a
        if a in('0','1'):
            c=a=='1'
            if op=='and': return b if c else '0'
            if op=='or': return '1' if c else b
            return INV(b) if c else b
        if a==b: return '0' if op=='xor' else a
        k=(op,a,b)
    if k not in H: H[k]=raw(op,*k[1:])
    return H[k]
INV=lambda a:g('not',a); AND=lambda a,b:g('and',a,b); OR=lambda a,b:g('or',a,b); XOR=lambda a,b:g('xor',a,b)
def tree(f,x):
    x=list(x)
    while len(x)>1: x=[f(x[i],x[i+1]) if i+1<len(x) else x[i] for i in range(0,len(x),2)]
    return x[0]
ALL=lambda *x:tree(AND,x); ANY=lambda *x:tree(OR,x)
def m1(s,a,b): return a if a==b else OR(AND(s,b),AND(INV(s),a))            # s ? b : a
def mux(s,a,b): return [m1(s,x,y) for x,y in zip(a,b)]
def sel(*p): return [ANY(*[AND(s,v[i]) for s,v in p]) for i in range(len(p[0][1]))]       # one-hot
def const(v,n=32): return [str(v>>i&1) for i in range(n)]
def add(a,b,c='0'):
    o=[]
    for x,y in zip(a,b): t=XOR(x,y); o.append(XOR(t,c)); c=OR(AND(x,y),AND(t,c))
    return o,c
def eqc(a,v): return ALL(*[x if v>>i&1 else INV(x) for i,x in enumerate(a)])
def dec(a): return [eqc(a,v) for v in range(1<<len(a))]
def pick(a,words):                                               # binary mux tree
    for s in a: words=[mux(s,words[i],words[i+1]) for i in range(0,len(words),2)]
    return words[0]
def ff(d,q,ck='clk',init=0): cnt['ff']+=1; B.append(f"DFFSRX1 ff{cnt['ff']} (.CK({ck}), .D({D1(d)}), .RN({QUOTE(init,1)}), .SN({QUOTE(init,0)}), .Q({q}), .QN());")
D1=lambda d:f"1'b{d}" if d in('0','1') else d
QUOTE=lambda init,rn:"rst_n" if bool(init)!=bool(rn) else "1'b1"
class Reg:
    def __init__(s,n,init=0): s.q=[new() for _ in range(n)]; s.init=init
    def load(s,d,en='1'):
        ck='clk'
        if en!='1':
            if style=='cg':
                cnt['lat']+=1; nc=INV('clk'); q,qn=new(),new(); a=raw('nand',en,nc); b=raw('nand',INV(en),nc); raw('nand',a,qn,o=q); raw('nand',b,q,o=qn); ck=raw('and',q,'clk')
            else: d=mux(en,s.q,d)
        for i,(x,q) in enumerate(zip(d,s.q)): ff(x,q,ck,s.init>>i&1)
def out(nm,bits):
    for i,b in enumerate(bits): o=f'{nm}_{i}'; Q.append(o); raw('buf',D1(b),o=o)
# ---------------- shared parts
SEL=[f'sel{i}' for i in range(3)]; P+=SEL
def rom(pc):
    a=pc[2:8]+SEL; w=sum(([*(r+[0x6f]*(64-len(r)))] for r in rv.ROM),[])+[0x6f]*128; return pick(a,[const(v) for v in w])
def decode(w):
    op=w[2:7]; f=w[12:15]; o=lambda v:eqc(op,v); c={}; R_,I_,LUI,AUI,JAL,JALR,BR,LD,ST=[o(v) for v in(0b01100,0b00100,0b01101,0b00101,0b11011,0b11001,0b11000,0,0b01000)]
    s=w[31]; immI=w[20:32]+[s]*20; immS=w[7:12]+w[25:32]+[s]*20; immB=['0']+w[8:12]+w[25:31]+[w[7]]+[s]*20; immU=['0']*12+w[12:32]; immJ=['0']+w[21:31]+[w[20]]+w[12:20]+[s]*12
    c['imm']=sel((ANY(I_,LD,JALR),immI),(ST,immS),(BR,immB),(OR(LUI,AUI),immU),(JAL,immJ)); c.update(f=f,R=R_,alu=OR(R_,I_),lui=LUI,aui=AUI,jal=JAL,jalr=JALR,br=BR,ld=LD,st=ST,mul=AND(R_,w[25]),alt=AND(w[30],OR(R_,eqc(f,5))))
    c['wr']=AND(ANY(R_,I_,LUI,AUI,JAL,JALR,LD),ANY(*w[7:11])); c['rd']=w[7:11]; c['rs1']=w[15:19]; c['rs2']=w[20:24]; c['halt']=ALL(JAL,*[INV(x) for x in w[7:32]]); return c
def multiply(a,b):                                               # 32 x 32 -> low 32, array of adder rows
    acc=[AND(x,b[0]) for x in a]
    for r in range(1,32): s,_=add(acc[r:],[AND(a[i],b[r]) for i in range(32-r)]); acc=acc[:r]+s
    return acc
def execute(c,a,b,pc):
    f=c['f']; F=dec(f); y=mux(OR(c['R'],c['br']),c['imm'],b); sub=OR(c['br'],AND(c['alu'],ANY(AND(F[0],AND(c['R'],c['alt'])),F[2],F[3])))
    s,cy=add(a,[XOR(v,sub) for v in y],sub); ltu=INV(cy); lt=m1(XOR(a[31],y[31]),ltu,a[31]); eq=INV(ANY(*[XOR(p,q) for p,q in zip(a,b)]))
    left=F[1]; fill=AND(c['alt'],a[31]); v=mux(left,a,a[::-1])
    for i in range(5): k=1<<i; v=mux(y[i],v,v[k:]+[fill if i<9 else '0']*k)
    # a left shift never fills with the sign: alt is only set for srai/sra
    sh=mux(left,v,v[::-1]); z=['0']*31; r=sel((F[0],s),(OR(F[1],F[5]),sh),(F[2],[lt]+z),(F[3],[ltu]+z),(F[4],[XOR(p,q) for p,q in zip(a,y)]),(F[6],[OR(p,q) for p,q in zip(a,y)]),(F[7],[AND(p,q) for p,q in zip(a,y)]))
    pc32=pc+['0']*24; link,_=add(pc32,const(4)); tgt,_=add(mux(c['jalr'],pc32,a),c['imm']); nm=AND(c['alu'],INV(c['mul'])); up=OR(c['lui'],c['aui'])
    r=sel((nm,r),(c['mul'],multiply(a,b)),(OR(c['jal'],c['jalr']),link),(c['lui'],c['imm']),(c['aui'],tgt),(OR(c['ld'],c['st']),s))
    t=XOR(f[0],m1(f[2],eq,m1(f[1],lt,ltu))); return r,OR(ANY(c['jal'],c['jalr']),AND(c['br'],t)),(['0']+tgt[1:8])
regs=[None]+[Reg(32) for _ in range(15)]
def read(a): return pick(a,[const(0)]+[r.q for r in regs[1:]])
def write(a,d,en):
    D=dec(a)
    for i in range(1,16): regs[i].load(d,AND(D[i],en))
ram=[Reg(32) for _ in range(64)]; timer=Reg(32); sh=Reg(10,1023); left=Reg(4); div=Reg(1); tx=sh.q[0]
def memory(ad,d,ld,st):
    io=ad[8]; D=dec(ad[2:8]); we=AND(st,INV(io))
    for i,r in enumerate(ram): r.load(d,AND(D[i],we))
    timer.load(add(timer.q,const(1))[0]); busy=ANY(*left.q); go=ALL(st,io,INV(busy)); tick=AND(busy,div.q[0])
    div.load([AND(busy,INV(div.q[0]))]); sh.load(mux(go,sh.q[1:]+['1'],['0']+d[:8]+['1']),OR(go,tick)); left.load(mux(go,add(left.q,const(15,4))[0],const(10,4)),OR(go,tick))
    return mux(io,pick(ad[2:8],[r.q for r in ram]),mux(ad[3],[busy]+['0']*31,timer.q))
pc=Reg(8); inc=lambda p:add(p,const(4,8))[0]; done=Reg(1)
if core=='single':
    w=rom(pc.q); c=decode(w); a,b=read(c['rs1']),read(c['rs2']); r,take,t=execute(c,a,b,pc.q); m=memory(r,b,c['ld'],c['st']); write(c['rd'],mux(c['ld'],r,m),c['wr']); pc.load(mux(take,inc(pc.q),t)); done.load([OR(done.q[0],c['halt'])])
elif core=='multi':                                              # fetch, read, execute, memory, write back: one-hot ring
    S=[Reg(1,int(i==0)) for i in range(5)]; s=[x.q[0] for x in S]; [S[i].load([s[i-1]]) for i in range(5)]
    ir,A_,B_,R_,T_,M_=Reg(32,0x13),Reg(32),Reg(32),Reg(32),Reg(9),Reg(32); ir.load(rom(pc.q),s[0]); c=decode(ir.q); A_.load(read(c['rs1']),s[1]); B_.load(read(c['rs2']),s[1])
    r,take,t=execute(c,A_.q,B_.q,pc.q); R_.load(r,s[2]); T_.load(t+[take],s[2]); M_.load(memory(R_.q,B_.q,c['ld'],AND(c['st'],s[3])),AND(s[3],c['ld'])); write(c['rd'],mux(c['ld'],R_.q,M_.q),AND(c['wr'],s[4]))
    pc.load(mux(T_.q[8],inc(pc.q),T_.q[:8]),s[4]); done.load([OR(done.q[0],AND(c['halt'],s[4]))])
else:                                                            # IF ID EX MEM WB, forwarding, load-use stall, branches resolved in EX
    KEYS=['R','alu','lui','aui','jal','jalr','br','ld','st','mul','alt','wr','halt']
    fir,fpc,fv=Reg(32,0x13),Reg(8),Reg(1); xc=Reg(len(KEYS)); xf,xrd,xs1,xs2,xpc=Reg(3),Reg(4),Reg(4),Reg(4),Reg(8); xa,xb,xi=Reg(32),Reg(32),Reg(32)
    mr,mb,mrd,mc=Reg(32),Reg(32),Reg(4),Reg(4); wd,wrd,wc=Reg(32),Reg(4),Reg(2); X=dict(zip(KEYS,xc.q)); X.update(f=xf.q,imm=xi.q); ld,st,mw,mh=mc.q; ww=wc.q[0]
    same=lambda p,q:INV(ANY(*[XOR(i,j) for i,j in zip(p,q)]))
    fwd=lambda rs,v:mux(AND(mw,same(rs,mrd.q)),mux(AND(ww,same(rs,wrd.q)),v,wd.q),mr.q)
    ea,eb=fwd(xs1.q,xa.q),fwd(xs2.q,xb.q); r,take,t=execute(X,ea,eb,xpc.q); m=memory(mr.q,mb.q,ld,st)
    d=decode(fir.q); byp=lambda rs:mux(AND(ww,same(rs,wrd.q)),read(rs),wd.q)
    stall=ALL(X['ld'],X['wr'],fv.q[0],OR(same(xrd.q,d['rs1']),same(xrd.q,d['rs2']))); hold=AND(stall,INV(take)); go=INV(hold); live=ALL(fv.q[0],INV(take),INV(stall))
    pc.load(mux(take,inc(pc.q),t),go); fir.load(rom(pc.q),go); fpc.load(pc.q,go); fv.load([INV(take)],go)
    xc.load([AND(d[k],live) for k in KEYS]); xf.load(d['f']); xrd.load(d['rd']); xs1.load(d['rs1']); xs2.load(d['rs2']); xpc.load(fpc.q); xa.load(byp(d['rs1'])); xb.load(byp(d['rs2'])); xi.load(d['imm'])
    mr.load(r); mb.load(eb); mrd.load(xrd.q); mc.load([X['ld'],X['st'],X['wr'],X['halt']]); wd.load(mux(ld,mr.q,m)); wrd.load(mrd.q); wc.load([mw,mh]); write(wrd.q,wd.q,ww); done.load([OR(done.q[0],wc.q[1])])
out('pc',pc.q); out('done',done.q); out('tx',[tx]); [out(f'x{i}',regs[i].q) for i in range(1,16)]; [out(f'm{i}',ram[i].q) for i in range(64)]; out('timer',timer.q)
p=f'{OUT}/{name}'; open(p+'.v','w').write('\n'.join([f'module {name} ({", ".join(P+Q)});']+[f'input {x};' for x in P]+[f'output {x};' for x in Q]+[f'wire {x};' for x in wires]+B+['endmodule'])+'\n')
import Const as K
from Circuit import Circuit
import benchmark_iwls as BI
if os.path.exists(p+'.json'): os.remove(p+'.json')
with contextlib.redirect_stdout(io.StringIO()): q=BI.IWLSVerilogRunner(p+'.v',Circuit,K,use_optimize=False,sim_mode='compile'); q.circuit.writetojson(p+'.json')
print(name,'V =',len(q.circuit.gate_verse),'|',len(B)-cnt['ff'],'logic gates',cnt['ff'],'flops',cnt['lat'],'clock-gate latches')
