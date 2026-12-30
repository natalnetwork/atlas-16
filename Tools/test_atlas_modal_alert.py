"""Independent alert lifecycle and ATX3 frame oracle against native Hack code."""
import argparse
import json
import random
from pathlib import Path
from atlas_atx3_banked import ROOT, first_pass, second_pass
from atlas_app import Frame, Label, Button, GUI
from hack_ref import Hack
from test_atx3_gui_render import pack
from test_atx3_gui_font import run

SOURCE=ROOT/'Software/os/atlas_modal_alert_candidate.asm'
BASE=512
CAP=364
SENTINEL=0xdead
OK_ACTION=28673
CANCEL_ACTION=28674

def request(op, style=0, token=0, value=0, lines=(), count=None, lengths=None):
    n=len(lines) if count is None else count
    lens=([len(s) for s in lines]+[0]*4)[:4] if lengths is None else lengths
    slots=[]
    for i in range(4):
        seq=list(map(ord,lines[i])) if i<len(lines) and isinstance(lines[i],str) else (list(lines[i]) if i<len(lines) else [])
        slots.extend((seq+[SENTINEL]*20)[:20])
    return [op,style,token,value,n,*lens,*slots]

def frame_for(style, lines):
    labels=(Label(68,64,'AtlasOS'),)+tuple(Label(68,130+40*i,s) for i,s in enumerate(lines))
    buttons=(Button(317,320,220,50,OK_ACTION,'OK [Enter]'),) if style==1 else (Button(184,320,220,50,OK_ACTION,'OK'),Button(450,320,220,50,CANCEL_ACTION,'Cancel [Enter]'))
    return Frame(GUI,labels,buttons,None,None)

class Oracle:
    def __init__(self, generation=0):
        self.phase=0;self.generation=generation;self.result=0;self.style=0
        self.stage=[SENTINEL]*CAP;self.frame=None
    def call(self,req):
        op,style,tok,val,n,*tail=req;lens=tail[:4];chars=tail[4:]
        if op not in range(1,7):return 2
        if op==1:
            if self.phase:return 3
            if tok or val or style not in (1,2) or not 1<=n<=4:return 2
            if any(not 1<=x<=20 for x in lens[:n]) or any(lens[n:]):return 2
            lines=[chars[i*20:i*20+lens[i]] for i in range(n)]
            if any(not 32<=v<=126 for line in lines for v in line):return 2
            if self.generation>=32767:return 6
            self.frame=frame_for(style,[''.join(map(chr,line)) for line in lines]);expected=pack(self.frame)
            count,payload=expected[:2]
            self.stage[:4+8*count]=expected[:4+8*count]
            self.stage[260:260+payload]=expected[260:260+payload]
            self.style=style;self.generation+=1;self.result=0;self.phase=1
            return 1
        if self.phase!={2:1,3:2,4:2,5:3,6:1}[op]:return 3
        if tok!=self.generation:return 4
        if op in (2,5,6):
            if val:return 2
            if op==2:self.phase=2
            else:self.phase=0;self.result=0;self.style=0
            return 1
        if op==3:
            if val not in (10,13,128,27,140):return 5
            self.result=self.style
        else:
            if val==OK_ACTION:self.result=1
            elif val==CANCEL_ACTION and self.style==2:self.result=2
            else:return 5
        self.phase=3;return 1
    def output(self,status):return [status,self.phase,self.generation,self.result,self.style]

def assembled(source=None):
    src=['@AES_ALERT_CALL','0;JMP','(RETURN)','@RETURN','0;JMP']+(SOURCE.read_text() if source is None else source).splitlines()
    labels=first_pass(src);sym=labels.copy();rom=[int(w,2) for w in second_pass(src,sym)];assert sym==labels,(sym.keys()-labels.keys())
    return rom,labels

class Guarded(Hack):
    def __init__(self,generation=0):
        super().__init__();self.ram[:]=[SENTINEL]*len(self.ram);self.ram[122:126]=[0,generation,0,0];self.writes=[]
    def read(self,a):
        a&=32767;assert 32<=a<=139 or BASE<=a<BASE+CAP,(self.pc,a,'read')
        return super().read(a)
    def write(self,a,v):
        a&=32767;assert 121<=a<=139 or BASE<=a<BASE+CAP,(self.pc,a,'write')
        self.writes.append(a);super().write(a,v)

def fixtures():
    r=request
    yield 0,[r(1,1,lines=['Hello']),r(3,token=1,value=128),r(2,token=0),r(2,token=1,value=1),r(2,token=1),r(4,token=1,value=CANCEL_ACTION),r(3,token=1,value=65),r(3,token=1,value=128),r(4,token=1,value=OK_ACTION),r(1,2,lines=['Busy']),r(5,token=0),r(5,token=1),r(1,2,lines=['Delete this file?','Cannot be undone.']),r(2,token=2),r(4,token=1,value=OK_ACTION),r(3,token=2,value=10),r(5,token=2)]
    yield 0,[r(1,2,lines=['x'*20,'!'*20,'~'*20,'Z'*20]),r(6,token=0),r(6,token=1),r(1,2,lines=['Second']),r(2,token=2),r(6,token=2),r(4,token=2,value=OK_ACTION),r(5,token=2)]
    yield 32766,[r(1,2,lines=['Last']),r(2,token=32767),r(3,token=32767,value=140),r(5,token=32767),r(1,1,lines=['Exhausted'])]
    for style in (0,3,32768,65535):yield 0,[r(1,style,lines=['bad'])]
    for n in (0,5,32768,65535):yield 0,[r(1,1,lines=['bad'],count=n)]
    for index in range(4):
        for bad in (0,21,32768,65535):
            lengths=[1]*4;lengths[index]=bad;yield 0,[r(1,1,lines=['a']*4,lengths=lengths)]
        for bad in (0,10,31,127,32768,65535):
            lines=[[65]]*4;lines[index]=[bad];yield 0,[r(1,2,lines=lines)]
    # A too-long line may otherwise consume a valid next-slot character.
    yield 0,[r(1,1,lines=['A'*20,'B'],lengths=[21,1,0,0])]
    yield 0,[r(1,1,token=1,lines=['a']),r(1,1,value=1,lines=['a']),r(1,1,lines=['a'],lengths=[1,0,1,0]),r(1,1,lines=['a']),r(6,token=1,value=1),r(6,token=1),r(0),r(65535)]
    rng=random.Random(1616)
    for _ in range(64):
        generation=rng.randrange(0,32000);seq=[];oracle=Oracle(generation)
        for i in range(16):
            t=oracle.generation
            if oracle.phase==0:q=r(1,rng.choice([1,2]),lines=[''.join(chr(rng.randrange(32,127)) for _ in range(rng.randrange(1,21))) for _ in range(rng.randrange(1,5))])
            else:
                op=rng.choice([1,2,3,4,5,6,65535]);q=r(op,token=rng.choice([t,t,(t-1)&65535]),value=rng.choice([0,0,10,13,27,128,140,OK_ACTION,CANCEL_ACTION,65535]) if op in (3,4) else rng.choice([0,0,1]))
            seq.append(q);oracle.call(q)
        yield generation,seq

def verify(source=None):
    rom,labels=assembled(source);n=cycles=0;max_open=max_event=0
    for generation,seq in fixtures():
        model=Oracle(generation);cpu=Guarded(generation)
        for req in seq:
            cpu.ram[32:121]=req;before=cpu.ram[:];cpu.writes=[]
            status=model.call(req);count=run(cpu,rom,labels,'AES_ALERT_CALL',25000)
            assert cpu.ram[121:126]==model.output(status),(req[:9],cpu.ram[121:126],model.output(status))
            assert cpu.ram[BASE:BASE+CAP]==model.stage,(req[:9],model.output(status))
            assert cpu.ram[:121]==before[:121] and cpu.ram[140:BASE]==before[140:BASE] and cpu.ram[BASE+CAP:]==before[BASE+CAP:]
            if not(req[0]==1 and status==1):assert not any(a>=BASE for a in cpu.writes),'non-open frame write'
            if req[0]==1 and status==1:max_open=max(max_open,count)
            else:max_event=max(max_event,count)
            cycles+=count;n+=1
    print(f'PASS native alert {n} calls, {cycles} guest retirements, max open {max_open}, max other {max_event}, {len(rom)-4} words')
    return n,cycles,max_open,max_event,len(rom)-4

if __name__=='__main__':
    result=verify();budget=json.loads((ROOT/'Spec/atlas_modal_alert_cycles_v1.json').read_text())['native_core']
    assert tuple(budget[k] for k in ('calls','guest_retirements','max_open_retirements','max_other_retirements','rom_words'))==result,'AES1a core budget changed; review and measure again'
    print('PASS pinned native core cycle budget')
