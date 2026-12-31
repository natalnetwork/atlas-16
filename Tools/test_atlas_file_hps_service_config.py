"""Service admission must be path-safe and passive before startup drain."""
import ctypes as C,os,tempfile
from pathlib import Path
from test_atlas_file_hps_service import Config,load_service
from test_atlas_file_hps_link import IO,READ32,WRITE32,LIVE,OK,FAULT
from test_atlas_file_supervisor import INVALID
from test_atlas_file_rpc import GenerationStore,build_image
from test_atlas_file_journal import MARKER,decode
def main():
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);l=load_service(d/"service.so");v=C.c_void_p
        root=d/"volume";GenerationStore.initialize(root,build_image({"A.TXT":b"x"}))
        journal=d/"journal";journal.mkdir(mode=0o700)
        calls=[]
        def rd(_,a,out):calls.append(("R",a));return -1
        def wr(_,a,value):calls.append(("W",a,value));return -1
        def live(_,g,w):calls.append(("live",));return 0
        callbacks=READ32(rd),WRITE32(wr),LIVE(live);io=IO(None,*callbacks)
        def config(j=journal,vol=root,create=1):return Config(os.fsencode(j),os.fsencode(vol),create,3,300,10000,io,io)
        def check(c,expected):
            h=v();rc=l.atlas_file_hps_service_open(C.byref(c),C.byref(h))
            assert rc==expected,(rc,expected)
            assert bool(h)==(rc==OK) and not calls
            return h
        check(config(vol=d/"missing"),FAULT);assert not list(journal.iterdir())
        link=d/"alias";link.symlink_to(root,target_is_directory=True)
        check(config(vol=link),FAULT);assert not list(journal.iterdir())
        sub=root/"nested";sub.mkdir(mode=0o700)
        check(config(j=sub),INVALID);assert not list(sub.iterdir())
        check(config(j=root),INVALID)
        check(config(create=0),FAULT);assert not list(journal.iterdir())
        c=config();c.retries=0;check(c,INVALID)
        h=check(config(),OK);assert decode((journal/MARKER).read_bytes())["boot"]==1
        assert l.atlas_file_hps_service_close(C.byref(h),1)==FAULT and h
        assert calls # only explicit close attempted control IO
        l.atlas_file_hps_service_abandon(h);calls.clear()
        # Explicit reopen must not reset durable epoch to 1.
        h=check(config(create=0),OK);assert decode((journal/MARKER).read_bytes())["boot"]==2
        l.atlas_file_hps_service_abandon(h)
        print("PASS service config eight cases: roots, overlap, missing journal, parameters, passive open, failed drain, reopen")
if __name__=="__main__":main()
