"""Native two-table database prototype: real ATX3 guest event checks."""
from atlas_app import AppMachine,TEXT,GUI,START,KEY,ACTION,MODE,decode
from test_atx3_native_event import Native,assembled,ROOT
from atlas_basic_app import compile_app

def run_cases(r,l,factory=Native,*,query=False):
    raw=compile_app((ROOT/'Software/sdk'/('DB2.BAS' if query else 'DB.BAS')).read_text(),compact_bounds=True,compact_formatter=query)
    assert decode(raw).flags==3
    a=AppMachine(raw,TEXT);n=factory(r,l,raw);events=1;n.event(START,TEXT,0,1,a)
    def key(k):
        nonlocal events
        if type(k) is str:k=ord(k)
        a.key(k);n.event(KEY,a.frame.mode,k,1,a);events+=1
    def keys(s):
        for k in s:key(k)
    def click(i):
        nonlocal events
        a.action(i);n.event(ACTION,GUI,i,1,a);events+=1
    def mode(m):
        nonlocal events
        a.switch(m);n.event(MODE,m,0,1,a);events+=1
    def text():return [x.text for x in a.frame.labels]
    # Storage layout: three arrays of 3 slots after scratch. Independent
    # reference by semantic field, not the UI.
    def rows():
        m=a.memory
        def s(v):return v if v<32768 else v-65536
        v,w,f=tuple(tuple(s(x) for x in m[6+j*3:9+j*3]) for j in range(3))
        return tuple(int(x!=0) for x in v),tuple(x-1000 if x else 0 for x in v),tuple(int(x!=0) for x in f),w,f
    assert rows()==((0,0,0),)*5
    # Parent 1 quantity -12; parent 2 34.
    keys('E-12\nNE34\n');assert rows()[:2]==((1,1,0),(-12,34,0))
    # Child table: cannot reference absent parent 3; creating R1
    # creates child with default zero and FK=1. Editing value creates no row.
    keys('TE99\nR3\n');assert rows()[2:]==((0,0,0),(0,0,0),(0,0,0))
    keys('R1\nE7\n');assert rows()[2:]==((1,0,0),(7,0,0),(1,0,0))
    assert '-12' in text()
    # Child 2 points at parent 2. Rejected reassignment retains FK.
    keys('NR2\nE8\nR3\n');assert rows()[2:]==((1,1,0),(7,8,0),(1,2,0))
    # Parent 2 cannot delete while child references it.
    keys('TND');assert rows()[0]==(1,1,0) and 'IN USE' in text()
    # GUI selects child 2, deletes it, parent 2 then deletes safely.
    mode(GUI);assert len(a.frame.buttons)==1
    click(1);keys('ND');assert rows()[2]==(1,0,0)
    click(1);keys('ND');assert rows()[:2]==((1,0,0),(-12,0,0))
    # Invalid numeric entry, cancel, failed FK and join through edits.
    key('P');keys('E9999\nQ');assert rows()[1][0]==-12
    keys('E19\n');assert rows()[1][0]==19
    click(1);assert '19' in text()
    mode(TEXT);assert rows()[1][0]==19 and rows()[4][0]==1
    # Remove last child, then parent; no dangling references or stale data.
    key('D');keys('TD');assert rows()==((0,0,0),)*5
    print('PASS native relational DB',events,'events',n.cycles,'instructions',len(raw),'bytes')
if __name__=='__main__':run_cases(*assembled())
