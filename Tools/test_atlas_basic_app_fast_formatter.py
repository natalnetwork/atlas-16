"""Prebiased unrolled formatter: exact outputs, lower measured native cost."""
import sys
from atlas_app import AppMachine,TEXT,GUI,START,KEY,MODE
from test_atx3_native_event import ROOT,Native,assembled
sys.path.insert(0,str(ROOT/'Software/sdk'))
from atlas_basic_app import compile_app,BasicError
from test_atlas_basic_app_compact_formatter import source,labels,signed
def run_cases(r,l,factory=Native,*,full=True):
    values=(0,1,9,10,99,100,999,1000,9999,10000,32767,32768,32769,65535) if full else (0,32767,32768,65535,10000,9999)
    totals=[0,0];sizes=[0,0];events=0
    for v0 in values:
        for i,fast in enumerate((False,True)):
            raw=compile_app(source(v0),fast_formatter=fast)
            a=AppMachine(raw,TEXT);n=factory(r,l,raw)
            totals[i]+=n.event(START,TEXT,0,1,a);events+=1;sizes[i]+=len(raw)
            assert labels(a)==[str(signed(v0)),str(v0),str(signed(v0))]
            a.key(65);v=(v0+1)&65535;totals[i]+=n.event(KEY,TEXT,65,1,a);events+=1
            assert labels(a)==[str(signed(v)),str(v),str(signed(v))]
            a.switch(GUI);totals[i]+=n.event(MODE,GUI,0,1,a);events+=1
            assert labels(a)==[str(signed(v)),str(v),str(signed(v))]
    assert sizes[1]<sizes[0] and totals[1]<totals[0],(sizes,totals)
    try:compile_app(source(0),fast_formatter=True,compact_formatter=True)
    except BasicError:pass
    else:raise AssertionError('conflicting formatter modes accepted')
    print('PASS fast formatter',events,'native events, paired bytes and native instructions',sizes,totals)
if __name__=='__main__':run_cases(*assembled())
