"""riscv_programs.py: small RISC-V (RV32E subset + MUL) assembler, the test programs, and an instruction-level reference emulator (shares no code with the gates)."""
import re
R3={'add':(0,0),'sub':(0,32),'sll':(1,0),'slt':(2,0),'sltu':(3,0),'xor':(4,0),'srl':(5,0),'sra':(5,32),'or':(6,0),'and':(7,0),'mul':(0,1)}
I3={'addi':0,'slti':2,'sltiu':3,'xori':4,'ori':6,'andi':7}; B3={'beq':0,'bne':1,'blt':4,'bge':5,'bltu':6,'bgeu':7}
def asm(t):
    L={}; P=[]
    for l in t.split('\n'):
        l=l.split('#')[0].strip()
        while ':' in l: a,l=l.split(':',1); L[a.strip()]=len(P)*4; l=l.strip()
        if not l: continue
        o,*a=re.split(r'[\s,()]+',l.rstrip(')'))
        if o=='li':
            v=int(a[1],0)&0xffffffff; s=v-(1<<32) if v>>31 else v
            if -2048<=s<2048: P.append(['addi',a[0],'x0',str(s)])
            else:
                lo=((v&0xfff)^0x800)-0x800; P.append(['lui',a[0],str(((v-lo)>>12)&0xfffff)])
                if lo: P.append(['addi',a[0],a[0],str(lo)])
        elif o=='mv': P.append(['addi',a[0],a[1],'0'])
        elif o=='j': P.append(['jal','x0',a[0]])
        elif o in('beqz','bnez'): P.append([o[:3],a[0],'x0',a[1]])
        elif o=='halt': P.append(['jal','x0','.'])
        else: P.append([o]+a)
    x=lambda r:int(r[1:]); W=[]
    for i,(o,*a) in enumerate(P):
        T=lambda s:(i*4 if s=='.' else L[s])-i*4
        if o in R3: f,h=R3[o]; w=h<<25|x(a[2])<<20|x(a[1])<<15|f<<12|x(a[0])<<7|0x33
        elif o in I3: w=(int(a[2],0)&0xfff)<<20|x(a[1])<<15|I3[o]<<12|x(a[0])<<7|0x13
        elif o in('slli','srli','srai'): w=(32<<25 if o=='srai' else 0)|int(a[2])<<20|x(a[1])<<15|(1 if o=='slli' else 5)<<12|x(a[0])<<7|0x13
        elif o=='lui': w=int(a[1],0)<<12|x(a[0])<<7|0x37
        elif o=='auipc': w=int(a[1],0)<<12|x(a[0])<<7|0x17
        elif o=='lw': w=(int(a[1],0)&0xfff)<<20|x(a[2])<<15|2<<12|x(a[0])<<7|3
        elif o=='sw': v=int(a[1],0)&0xfff; w=(v>>5)<<25|x(a[0])<<20|x(a[2])<<15|2<<12|(v&31)<<7|0x23
        elif o in B3: v=T(a[2]); w=(v>>12&1)<<31|(v>>5&63)<<25|x(a[1])<<20|x(a[0])<<15|B3[o]<<12|(v>>1&15)<<8|(v>>11&1)<<7|0x63
        elif o=='jal': v=T(a[1]); w=(v>>20&1)<<31|(v>>1&1023)<<21|(v>>11&1)<<20|(v>>12&255)<<12|x(a[0])<<7|0x6f
        elif o=='jalr': w=(int(a[2],0)&0xfff)<<20|x(a[1])<<15|x(a[0])<<7|0x67
        else: raise SystemExit('asm '+o)
        W.append(w&0xffffffff)
    assert len(W)<=64,len(W); return W
PROG={
'gcdfib':"""li x1,1071
li x2,462
g: beq x1,x2,d
blt x1,x2,s
sub x1,x1,x2
j g
s: sub x2,x2,x1
j g
d: sw x1,0(x0)
li x3,0
li x4,1
li x5,24
f: add x6,x3,x4
mv x3,x4
mv x4,x6
addi x5,x5,-1
bnez x5,f
sw x3,4(x0)
halt""",
'sort':"""li x1,0
li x2,0x1d2c3b4a
li x3,10
i: slli x4,x2,13
xor x2,x2,x4
srli x4,x2,17
xor x2,x2,x4
slli x4,x2,5
xor x2,x2,x4
slli x5,x1,2
sw x2,0(x5)
addi x1,x1,1
bne x1,x3,i
addi x3,x3,-1
o: li x1,0
li x9,0
n: slli x5,x1,2
lw x6,0(x5)
lw x7,4(x5)
bge x7,x6,k
sw x7,0(x5)
sw x6,4(x5)
li x9,1
k: addi x1,x1,1
blt x1,x3,n
bnez x9,o
halt""",
'matmul':"""li x1,0
li x2,32
li x3,0x12345
i: mul x4,x1,x3
xori x4,x4,0x55
sw x4,0(x1)
addi x1,x1,4
bne x1,x2,i
li x15,64
w: mul x4,x1,x3
sw x4,0(x1)
addi x1,x1,4
bne x1,x15,w
li x5,0
r: li x6,0
c: li x7,0
li x8,0
slli x9,x5,2
slli x10,x6,2
addi x10,x10,32
k: lw x11,0(x9)
lw x12,0(x10)
mul x13,x11,x12
add x8,x8,x13
addi x9,x9,4
addi x10,x10,8
addi x7,x7,1
slti x14,x7,2
bnez x14,k
add x14,x5,x6
slli x14,x14,2
sw x8,64(x14)
addi x6,x6,1
slti x14,x6,2
bnez x14,c
addi x5,x5,2
slti x14,x5,8
bnez x14,r
halt""",
'crc32':"""li x1,-1
li x2,0xedb88320
li x3,0
li x4,6
li x10,0x41c64e6d
li x11,12345
b: mul x11,x11,x10
addi x11,x11,1057
srli x5,x11,24
xor x1,x1,x5
li x6,8
l: andi x7,x1,1
srli x1,x1,1
sub x7,x0,x7
and x7,x7,x2
xor x1,x1,x7
addi x6,x6,-1
bnez x6,l
addi x3,x3,1
bne x3,x4,b
xori x1,x1,-1
sw x1,0(x0)
halt""",
'sieve':"""li x1,2
li x2,50
o: slli x3,x1,2
lw x4,0(x3)
bnez x4,n
mv x5,x1
m: add x5,x5,x1
bge x5,x2,c
slli x6,x5,2
li x7,1
sw x7,0(x6)
j m
c: addi x8,x8,1
n: addi x1,x1,1
blt x1,x2,o
sw x8,204(x0)
halt""",
'uart':"""jal x1,m
m: li x2,0x4b4f2049
li x9,2
li x10,0x0a21
p: li x3,4
q: andi x4,x2,255
beqz x4,z
w: lw x5,0x104(x0)
bnez x5,w
sw x4,0x100(x0)
srli x2,x2,8
addi x3,x3,-1
bnez x3,q
z: mv x2,x10
addi x9,x9,-1
bnez x9,p
v: lw x5,0x104(x0)
bnez x5,v
auipc x6,0
jalr x7,x1,0x54
halt
halt
halt"""}
NAMES=list(PROG); ROM=[asm(PROG[k]) for k in NAMES]
def iss(k):
    M=0xffffffff; S=lambda v:v-(1<<32) if v>>31 else v; x=[0]*16; ram=[0]*64; pc=0; out=[]; n=0; rom=ROM[k]
    while True:
        w=rom[pc//4]; op=w&127; rd=w>>7&15; f=w>>12&7; a=x[w>>15&15]; b=x[w>>20&15]; im=S(w)>>20; nx=pc+4; r=None; n+=1
        if w==0x6f: return x,ram,bytes(out).decode(),n
        if op in(0x33,0x13):
            q=b if op==0x33 else im&M; h=w>>25 if op==0x33 or f==5 else 0
            r=a*q if op==0x33 and h==1 else [a-q if h==32 else a+q,a<<(q&31),int(S(a)<S(q)),int(a<q),a^q,(S(a)>>(q&31)) if h==32 else a>>(q&31),a|q,a&q][f]
        elif op==0x37: r=w&0xfffff000
        elif op==0x17: r=pc+(w&0xfffff000)
        elif op==0x6f: r=nx; nx=pc+(S((w>>31)*0xfff00000|w&0xff000|(w>>20&1)<<11|(w>>21&1023)<<1))
        elif op==0x67: r=nx; nx=a+im&M&~1
        elif op==0x63:
            if [a==b,a!=b,0,0,S(a)<S(b),S(a)>=S(b),a<b,a>=b][f]: nx=pc+S((w>>31)*0xfffff000|(w>>7&1)<<11|(w>>25&63)<<5|(w>>8&15)<<1)
        elif op==3: ad=a+im&M; r=0 if ad&256 else ram[ad>>2&63]
        elif op==0x23:
            ad=a+(S(w)>>25<<5|(w>>7&31))&M
            if ad&256: out.append(b&255)
            else: ram[ad>>2&63]=b
        if r is not None and rd: x[rd]=r&M
        pc=nx&255; assert n<20000
if __name__=='__main__':
    for i,k in enumerate(NAMES): x,ram,o,n=iss(i); print(k,len(ROM[i]),'words',n,'instructions; ram',[hex(v) for v in ram[:20]],repr(o))
