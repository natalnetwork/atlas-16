"""Restore model into a brand-new offline worksheet without direct heap writes."""
from atlas_app import AppMachine,TEXT,GUI,START,KEY,MODE
from atlas_sheet_exchange import Cell,Sheet,SheetError,encode_sheet,decode_sheet,export_ods,import_ods,snapshot,stage_keys,stage_reference
from test_atx3_native_event import Native,assembled,ROOT
from atlas_basic_app import compile_app

GOOD=Sheet((Cell(1,0,8,1),Cell(literal=7),Cell(2,0,0,1),
            Cell(),Cell(literal=-999),Cell(1,0,4,2),Cell(literal=999),
            Cell(2,0,5,6),Cell(literal=12)))
BAD=Sheet((Cell(1,0,2,1),Cell(literal=7),Cell(2,0,0,1),
          Cell(),Cell(),Cell(),Cell(),Cell(),Cell()))
def run_cases(r,l,factory=Native,*,full=True):
    raw=compile_app((ROOT/'Software/sdk/SHEET.BAS').read_text(),compact_bounds=True)
    cases=((import_ods(export_ods(GOOD)),GUI),(decode_sheet(encode_sheet(BAD)),TEXT))
    for model,mode in cases if full else cases[1:]:
        keys=stage_keys(model)
        assert len(keys)<=70 and all(type(k) is int and 0<=k<=127 for k in keys)
        reference=stage_reference(raw,model,mode)
        assert snapshot(raw,reference._locals+reference.memory)==model
        assert reference.frame.mode==mode and reference._locals[0]==0
        a=AppMachine(raw,TEXT);n=factory(r,l,raw);n.event(START,TEXT,0,1,a)
        for key in keys:
            a.key(key);n.event(KEY,TEXT,key,1,a)
        if mode==GUI:
            a.switch(mode);n.event(MODE,mode,0,1,a)
        if hasattr(n.m,"banks"):
            from test_atx3_banked import LOCAL,STATE_BANKS
            bank=n.m.ram[LOCAL["event"]+6]
            words=tuple(n.m.banks[STATE_BANKS[bank]][:130])
        else:
            b=(8192,10304)[n.m.ram[166]]
            words=tuple(n.m.ram[b:b+130])
        assert snapshot(raw,words)==model
        assert a.memory==reference.memory and a._locals==reference._locals and a.frame==reference.frame
        assert [x.text for x in a.frame.labels[-18:][1::2]]==['ERROR' if v is None else str(v) for v in model.values]
        print('PASS fresh native worksheet restore',len(keys),'keys',n.cycles,'instructions, mode',mode)
    blank=Sheet((Cell(),)*9)
    assert stage_keys(blank)==()
    assert snapshot(raw,stage_reference(raw,blank,TEXT)._locals+stage_reference(raw,blank,TEXT).memory)==blank
    for image,model,mode in [(raw[:-1],GOOD,TEXT),(raw,Sheet((Cell(),)*8),TEXT),(raw,GOOD,0)]:
        try:stage_reference(image,model,mode)
        except SheetError:pass
        else:raise AssertionError('unsafe stage accepted')
if __name__=='__main__':run_cases(*assembled())
