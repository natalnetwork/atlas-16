"""Actual journaled C FWR writes from an offline real native worksheet snapshot.

Only disposable regular-file stores. No live snapshot service, board,
mount, USB device, or guest write syscall.
"""
import tempfile
from pathlib import Path
from atlas_app import AppMachine,TEXT,START,KEY
from atlas_basic_app import compile_app
from atlas_sheet_exchange import snapshot,encode_sheet,decode_sheet,export_ods,SheetError
from test_atx3_native_event import Native,assembled,ROOT
from test_atlas_file_store import build,load,Store,Client
from test_atlas_file_journal import J,NEW,OK,RESOLVED
from test_atlas_file_rpc import GenerationStore,build_image,parse_image,COMMIT,BEGIN,md

def samples():
    r,l=assembled()
    raw=compile_app((ROOT/'Software/sdk/SHEET.BAS').read_text(),compact_bounds=True)
    a=AppMachine(raw,TEXT);n=Native(r,l,raw);n.event(START,TEXT,0,1,a)
    def keys(text):
        for ch in text:
            k=ord(ch);a.key(k);n.event(KEY,TEXT,k,1,a)
    def model():
        b=(8192,10304)[n.m.ram[166]]
        s=tuple(n.m.ram[b:b+130]);assert s==a._locals+a.memory
        return snapshot(raw,s)
    keys('E12\nNE7\nN=A+B\n')
    good=model();assert good.values[:3]==(12,7,19)
    keys('PP=C+B\n')
    bad=model();assert bad.values[:3]==(None,7,None)
    return good,bad

def main():
    good,bad=samples()
    ash=encode_sheet(good);ods=export_ods(good);cycle=encode_sheet(bad)
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);lib=d/'store.so';build(lib);l=load(lib)
        root=d/'store';jr=d/'journal';jr.mkdir(mode=0o700)
        disk=GenerationStore.initialize(root,build_image({'README.TXT':b'Atlas16'}))
        prior=disk.read();receipt=prior.receipt
        files={'README.TXT':b'Atlas16'}
        with J(l,jr,NEW) as j,Store(l,root) as b,Client(l,j,b) as c:
            for lease,name,data in ((1,'SHEET.ASH',ash),(2,'SHEET.ODS',ods),(3,'CYCLE.ASH',cycle)):
                assert c.bind(receipt,lease)=='OK'
                tx=c.fill(name,data);q=c.call(COMMIT,txid=tx)
                assert q['code']=='OK' and q['outcome']=='COMMITTED'
                assert c.call(COMMIT,txid=tx)==q
                now=disk.read();files[name]=data
                assert now.image==build_image(files)
                assert disk.read_retained(prior.receipt)==prior
                assert j.snapshot()['phase']==RESOLVED and j.snapshot()['observed']==now.receipt
                assert c.finish()==OK
                receipt=now.receipt
            try:export_ods(bad)
            except SheetError:pass
            else:raise AssertionError('unresolved formula offered for ODS saving')
            assert c.bind(receipt,4)=='OK'
            q=c.call(BEGIN,name=b'SHEET.ODS',offset=len(ods),payload=md(ods))
            assert q['code']=='EXISTS',q
            assert c.finish()==OK
            saved=disk.read();assert saved.receipt==receipt and saved.image==build_image(files)
        result={e.name:e.data for e in parse_image(saved.image).entries}
        assert decode_sheet(result['SHEET.ASH'])==good
        assert decode_sheet(result['CYCLE.ASH'])==bad
        assert result['SHEET.ODS']==ods
        blocked=d/'blocked';bj=d/'blocked-journal';bj.mkdir(mode=0o700)
        bd=GenerationStore.initialize(blocked,build_image({'SHEET.ASH':ash}))
        old=bd.read()
        with J(l,bj,NEW) as j,Store(l,blocked,blocked_write=(3,)) as b,Client(l,j,b) as c:
            assert c.bind(old.receipt,1)=='OK'
            tx=c.fill('SHEET.ODS',ods)
            q=c.call(COMMIT,txid=tx)
            assert q['code']=='BLOCKED_WRITE' and q['outcome']=='UNCHANGED',q
            assert c.finish()==OK
            assert bd.read()==old and bd.read_retained(old.receipt)==old
        print('PASS actual journaled C worksheet storage, three committed files; prior retained, overwrite/refused ODS and blocked sector unchanged')
if __name__=='__main__':main()
