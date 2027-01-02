"""Native ATX3 prototype spreadsheet: actual real guest source events."""
from pathlib import Path
import sys
from atlas_app import AppMachine,TEXT,GUI,START,KEY,ACTION,MODE,decode
from test_atx3_native_event import Native,assembled,ROOT
sys.path.insert(0,str(ROOT/'Software/sdk'))
from atlas_basic_app import compile_app,BasicError
def run_cases(rom,labels,factory=Native,*,full=True):
    src=(ROOT/'Software/sdk/SHEET.BAS').read_text();raw=compile_app(src,compact_bounds=True);p=decode(raw)
    assert p.flags==3
    try:compile_app(src)
    except BasicError as e:assert 'instruction limit' in str(e)
    else:raise AssertionError('sheet exceeded baseline capacity expectation')
    a=AppMachine(raw,TEXT);n=factory(rom,labels,raw);events=1
    n.event(START,TEXT,0,1,a)
    def key(k):
        nonlocal events
        a.key(k if isinstance(k,int) else ord(k));mode=a.frame.mode
        n.event(KEY,mode,k if isinstance(k,int) else ord(k),1,a);events+=1
    def keys(s):
        for k in s:key(k)
    def mode(m):
        nonlocal events
        a.switch(m);n.event(MODE,m,0,1,a);events+=1
    def click(i):
        nonlocal events
        a.action(i);n.event(ACTION,a.frame.mode,i,1,a);events+=1
    def values():
        # Last nine cell labels must be one for each stable grid position.
        return [l.text for l in a.frame.labels[-18:][1::2]]
    assert values()==['0']*9
    keys('E12');key(10);assert values()==['12']+['0']*8
    keys('NE7');key(10);assert values()[:3]==['12','7','0']
    keys('N=A+B');key(10);assert values()[:3]==['12','7','19']
    mode(GUI);assert values()[:3]==['12','7','19'];assert len(a.frame.buttons)==9
    click(1);keys('E20');key(10);assert values()[:3]==['20','7','27']
    if not full:
        mode(TEXT);assert values()[:3]==['20','7','27']
        print('PASS banked worksheet focused text/GUI and shared state',events,'events;',n.cycles,'instructions')
        return
    click(4);keys('=C-B');key(10);assert values()[:4]==['20','7','27','20']
    click(1);keys('=D+B');key(10);assert values()[:4]==['ERROR','7','ERROR','ERROR']
    click(1);keys('E-3');key(10);assert values()[:4]==['-3','7','4','-3']
    mode(TEXT);assert values()[:4]==['-3','7','4','-3']
    keys('E123Q');assert values()[:4]==['-3','7','4','-3']
    keys('E1234');key(10);assert values()[:4]==['-3','7','4','-3'];key('Q')
    print('PASS native AtlasCalc worksheet prototype',events,'actual native events;',n.cycles,'instructions;',(len(raw)-24)//4,'ATX3 instructions')
def overflow_cases(rom,labels,factory=Native):
    # Large dependency chains must not wrap silently or reuse stale values.
    raw=compile_app((ROOT/'Software/sdk/SHEET.BAS').read_text(),compact_bounds=True)
    a=AppMachine(raw,TEXT);n=factory(rom,labels,raw);n.event(START,TEXT,0,1,a);events=1
    def key(k):
        nonlocal events
        a.key(k);n.event(KEY,TEXT,k,1,a);events+=1
    def keys(src):
        for c in src:key(ord(c))
        key(10)
    keys('E999');keys('N=A+A');keys('N=B+B');keys('N=C+C');keys('N=D+D')
    values=lambda:[l.text for l in a.frame.labels[-18:][1::2]]
    assert values()[:5]==['999','1998','3996','7992','ERROR']
    keys('N=E+A');assert values()[:6]==['999','1998','3996','7992','ERROR','ERROR']
    for _ in range(5):key(ord('P'))
    keys('E100');assert values()[:6]==['100','200','400','800','1600','1700']
    print('PASS native worksheet overflow/dependency error and recovery',events,'events;',n.cycles,'instructions')
if __name__=='__main__':r,l=assembled();run_cases(r,l);overflow_cases(r,l)
