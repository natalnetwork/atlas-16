"""Decimal formatter code-size option: same native results and signed limits."""
import random,sys
from atlas_app import AppMachine,AppError,TEXT,GUI,START,KEY,MODE
from test_atx3_native_event import ROOT,Native,assembled,STATUS
sys.path.insert(0,str(ROOT/'Software/sdk'))
from atlas_basic_app import compile_app,BasicError

def source(n):
    return f'''APP BOTH
DIM V
DIM A$(6)
ON START
 V={n}
ENDON
ON KEY
 V=V+1
ENDON
DRAW BOTH
 A$=STR$(V)
 LABEL 0,0,V
 LABELU 0,1,V
 LABEL 0,2,A$
ENDDRAW
'''
def labels(a):return [x.text for x in a.frame.labels]
def signed(v):return v if v<32768 else v-65536
def run_cases(r,l,factory=Native,*,full=True):
    vals=[0,1,9,10,99,100,999,1000,9999,10000,32767,32768,32769,65535]
    rng=random.Random(1604);vals.extend(rng.randrange(65536) for _ in range(16))
    if not full:vals=[0,32767,32768,65535,10000,9999]
    cycles=[0,0];sizes=[0,0];count=0
    for n0 in vals:
        for i,compact in enumerate((False,True)):
            raw=compile_app(source(n0),compact_formatter=compact)
            a=AppMachine(raw,TEXT);n=factory(r,l,raw)
            assert labels(a)==[str(signed(n0)),str(n0),str(signed(n0))]
            cycles[i]+=n.event(START,TEXT,0,1,a);sizes[i]+=len(raw);count+=1
            a.key(65);v=(n0+1)&65535
            assert labels(a)==[str(signed(v)),str(v),str(signed(v))]
            cycles[i]+=n.event(KEY,TEXT,65,1,a);count+=1
            a.switch(GUI)
            assert labels(a)==[str(signed(v)),str(v),str(signed(v))]
            cycles[i]+=n.event(MODE,GUI,0,1,a);count+=1
    assert sizes[1]<sizes[0]*.85,(sizes,cycles)
    assert cycles[1]<cycles[0]*1.28,(sizes,cycles)
    for name in ('SHEET.BAS','DB.BAS'):
        s=(ROOT/'Software/sdk'/name).read_text()
        a=compile_app(s,compact_bounds=True);b=compile_app(s,compact_bounds=True,compact_formatter=True)
        assert len(b)<len(a)-200,(name,len(a),len(b))
        print('PASS code capacity',name,len(a),len(b), 'bytes')
    print('PASS compact formatter',count,'native events',sizes,cycles)
if __name__=='__main__':run_cases(*assembled())
