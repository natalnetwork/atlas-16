"""Native DB state through real C journaled file storage, file fixtures only."""
from pathlib import Path
import tempfile
from test_atlas_db_exchange import run
from atlas_db_exchange import encode_db,decode_db,export_csv,import_csv,DBError
from test_atlas_file_store import build,load,Store,Client
from test_atlas_file_journal import J,NEW,OK,RESOLVED
from test_atlas_file_rpc import GenerationStore,build_image,parse_image,COMMIT

def main():
    model=run()
    parents,children=export_csv(model)
    payloads={'DATA.ADB':encode_db(model),'PARENT.CSV':parents,'CHILD.CSV':children}
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);lib=d/'store.so';build(lib);l=load(lib)
        root=d/'store';jr=d/'journal';jr.mkdir(mode=0o700)
        disk=GenerationStore.initialize(root,build_image({'README.TXT':b'Atlas DB'}))
        prior=disk.read();receipt=prior.receipt
        expected={'README.TXT':b'Atlas DB'}
        with J(l,jr,NEW) as j,Store(l,root) as b,Client(l,j,b) as c:
            for lease,(name,data) in enumerate(payloads.items(),1):
                assert c.bind(receipt,lease)=='OK'
                tx=c.fill(name,data);q=c.call(COMMIT,txid=tx)
                assert q['code']=='OK' and q['outcome']=='COMMITTED'
                assert c.call(COMMIT,txid=tx)==q
                now=disk.read();expected[name]=data
                assert now.image==build_image(expected)
                assert j.snapshot()['phase']==RESOLVED and j.snapshot()['observed']==now.receipt
                assert c.finish()==OK
                receipt=now.receipt
            saved=disk.read()
            assert saved.image==build_image(expected) and disk.read_retained(prior.receipt)==prior
        files={e.name:e.data for e in parse_image(saved.image).entries}
        assert decode_db(files['DATA.ADB'])==import_csv(files['PARENT.CSV'],files['CHILD.CSV'])==model
        # Do not permit a partially parsed foreign-key-invalid CSV pair to
        # become a database candidate. The binary and both source files remain.
        try:import_csv(files['PARENT.CSV'],files['CHILD.CSV']+b'3,3,1\r\n')
        except DBError:pass
        else:raise AssertionError('dangling FK accepted')
        assert disk.read()==saved
        print('PASS native DB snapshot through real C journaled store, three exact files and prior retained')
if __name__=='__main__':main()
