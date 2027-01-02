"""Native DB2 query follows foreign-key relation, not a host filter."""
from atlas_basic_app import compile_app
from atlas_db_exchange import snapshot,Database,Child,export_csv,import_csv
from atlas_app import AppMachine,TEXT,GUI,START,KEY,MODE
from test_atx3_native_event import ROOT,Native,assembled
def run_cases(r,l,factory=Native):
    raw=compile_app((ROOT/'Software/sdk/DB2.BAS').read_text(),compact_bounds=True,compact_formatter=True)
    a=AppMachine(raw,TEXT);n=factory(r,l,raw);n.event(START,TEXT,0,1,a);events=1
    def keys(seq):
        nonlocal events
        for ch in seq:
            k=ord(ch);a.key(k);n.event(KEY,a.frame.mode,k,1,a);events+=1
    def sel():return a._locals[:2]
    def values():return [x.text for x in a.frame.labels]
    keys('J');assert sel()==(0,0) and 'NO MATCH' in values()
    keys('E11\nNE22\nTR1\nE7\nNR2\nE8\nNR1\nE9\nT')
    assert sel()==(0,0)
    keys('J');assert sel()==(1,0) and values()[-3:]==['7','1','11']
    keys('J');assert sel()==(1,2) and values()[-3:]==['9','1','11']
    keys('J');assert sel()==(1,2) and 'NO MATCH' in values()
    keys('TNJ');assert sel()==(1,1) and values()[-3:]==['8','2','22']
    a.switch(GUI);n.event(MODE,GUI,0,1,a);events+=1
    keys('J');assert sel()==(1,1) and 'NO MATCH' in values()
    keys('D');assert a.memory[13]==0
    keys('J');assert sel()==(1,1) and 'NO MATCH' in values()
    keys('TNJ');assert sel()==(0,1) and 'NO MATCH' in values()
    if hasattr(n.m,"banks"):
        from test_atx3_banked import LOCAL,STATE_BANKS
        bank=n.m.ram[LOCAL["event"]+6];words=tuple(n.m.banks[STATE_BANKS[bank]][:149])
    else:
        b=(8192,10304)[n.m.ram[166]];words=tuple(n.m.ram[b:b+149])
    assert words==a._locals+a.memory
    model=snapshot(raw,words)
    assert model==Database((11,22,None),(Child(1,7),None,Child(1,9)))
    assert import_csv(*export_csv(model))==model
    print('PASS native DB2 foreign-key query',events,'events;',n.cycles,'instructions;',len(raw),'bytes')
if __name__=='__main__':run_cases(*assembled())
