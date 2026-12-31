"""Writer ODT/AWD through existing journaled C interchange and real FAT32 images.
Disposable regular files and directory fixtures only. No actual mounted USB,
SD, HPS, MMIO or native Writer/guest execution in this test.
"""
import argparse,ctypes as C,errno,hashlib,json,os,subprocess,tempfile
from pathlib import Path
from test_atlas_writer_odf import document,compare_office
from atlas_writer_odf import export_odt,import_odt,encode_awd,decode_awd,DocumentError
from test_atlas_file_store import build,load,Store,Client,HOOK
from test_atlas_file_durable import Backend
from test_atlas_file_journal import J,NEW,OK as AJ_OK,RESOLVED
from test_atlas_file_rpc import ROOT,GenerationStore,build_image,parse_image,rcp,pyr,Rcp,Result,COMMIT,CODE
from test_atlas_vfat_exchange import P,GUARD,MAX,Result as XResult,OK,EXISTS
from test_atlas_vfat_interchange import Export
from atlas_fat32_exchange import Fat32Image,import_into_atlas,export_from_atlas
def sha(data):return hashlib.sha256(data).hexdigest()
def run(*cmd):return subprocess.run([str(x) for x in cmd],check=True,capture_output=True,text=True,timeout=60).stdout
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--mtools",required=True,type=Path);p.add_argument("--dosfstools",required=True,type=Path)
    p.add_argument("--pc-odt",required=True,type=Path);p.add_argument("--report",type=Path);a=p.parse_args()
    pc=a.pc_odt.read_bytes();model=import_odt(pc);delta=compare_office(document(),model)
    awd=encode_awd(model);odt=export_odt(decode_awd(awd));assert import_odt(odt)==model
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);lib=d/"i.so";s=ROOT/"Software/tools"
        build(lib,flags=tuple(str(s/n) for n in ("atlas_file_mount_witness.c","atlas_vfat_mount.c","atlas_vfat_exchange.c","atlas_vfat_interchange.c")))
        l=load(lib)
        sigs={
            "atlas_mount_witness_open":([C.c_char_p,C.POINTER(P)],C.c_int),
            "atlas_mount_witness_dup_fd":([P],C.c_int),"atlas_mount_witness_close":([P],None),
            "atlas_store_open_guarded":([C.c_int,C.c_uint,C.POINTER(C.c_uint16),C.c_size_t,C.POINTER(C.c_uint16),C.c_size_t,HOOK,P,GUARD,P,C.POINTER(P)],C.c_uint16),
            "atlas_vfat_exchange_open_guarded":([C.c_int,GUARD,P,C.POINTER(P)],XResult),
            "atlas_vfat_exchange_close":([P],None),
            "atlas_vfat_interchange_export":([P,C.POINTER(Rcp),C.c_char_p,P,C.c_char_p,C.POINTER(Export)],C.c_int),
            "atlas_vfat_interchange_prepare_import":([P,C.c_char_p,P,P,C.c_size_t,C.POINTER(C.c_size_t),P],XResult)
        }
        for f,(args,restype) in sigs.items():
            fn=getattr(l,f);fn.argtypes=args;fn.restype=restype
        internal=d/"store";image=GenerationStore.initialize(internal,build_image({"README.TXT":b"Atlas16"}));original=image.read()
        journal=d/"journal";journal.mkdir(mode=0o700);ext=d/"external";ext.mkdir()
        (ext/"PCWORD.ODT").write_bytes(pc)
        (ext/"BAD.ODT").write_bytes(pc[:-9])
        w=P();assert l.atlas_mount_witness_open(os.fsencode(internal),C.byref(w))==0
        fd=l.atlas_mount_witness_dup_fd(w);assert fd>=0
        b=Store.__new__(Store);b.l=l;b.s=P();b.cb=HOOK();b.backend=Backend()
        guard=GUARD(("atlas_mount_witness_guard",l))
        try:
            assert l.atlas_store_open_guarded(fd,3,None,0,None,0,b.cb,None,guard,w,C.byref(b.s))==0
        finally:os.close(fd)
        assert l.atlas_store_backend(b.s,C.byref(b.backend))==0
        x=P()
        @GUARD
        def ext_guard(_,fd):
            try:
                a=os.fstat(fd);z=ext.stat();return 0 if (a.st_dev,a.st_ino)==(z.st_dev,z.st_ino) else errno.ESTALE
            except OSError:return errno.ESTALE
        fd=os.open(ext,os.O_RDONLY|os.O_DIRECTORY)
        try:assert l.atlas_vfat_exchange_open_guarded(fd,ext_guard,None,C.byref(x)).code==OK
        finally:os.close(fd)
        def capture(name,source):
            buf=C.create_string_buffer(MAX);n=C.c_size_t();digest=(C.c_uint8*32)()
            res=l.atlas_vfat_interchange_prepare_import(x,name,hashlib.sha256(source).digest(),buf,MAX,C.byref(n),digest)
            assert res.code==OK and n.value==len(source) and bytes(digest)==hashlib.sha256(source).digest()
            assert buf.raw[:n.value]==source
            return buf.raw[:n.value]
        def output(receipt,source,dest):
            r=Export();assert l.atlas_vfat_interchange_export(b.s,C.byref(rcp(receipt)),source,x,dest,C.byref(r))==r.phase
            return r
        try:
            invalid=capture(b"BAD.ODT",pc[:-9])
            try:import_odt(invalid);raise AssertionError("corrupt ODT eligible to save")
            except DocumentError:pass
            assert image.read()==original
            captured=capture(b"PCWORD.ODT",pc);assert import_odt(captured)==model
            # The actual durable C FWR path, not direct writes to the
            # generation store. Explicit owner/receipt and each COMMIT.
            results=[]
            with J(l,journal,NEW) as j,Client(l,j,b) as c:
                receipt=original.receipt
                for lease,name,blob in ((1,"WORD.AWD",awd),(2,"WORD.ODT",odt)):
                    assert c.bind(receipt,lease)=="OK"
                    tx=c.fill(name,blob);q=c.call(COMMIT,txid=tx)
                    assert q["code"]=="OK" and q["outcome"]=="COMMITTED"
                    state=image.read();assert j.snapshot()["phase"]==RESOLVED and j.snapshot()["observed"]==state.receipt
                    assert c.finish()==AJ_OK
                    receipt=state.receipt
                    results.append({"name":name,"length":len(blob),"sha256":sha(blob),"generation":receipt.generation})
            final=image.read()
            assert parse_image(final.image).entries[1].name=="WORD.AWD"
            assert final.image==build_image({"README.TXT":b"Atlas16","WORD.AWD":awd,"WORD.ODT":odt})
            assert image.read_retained(original.receipt)==original
            assert output(original.receipt,b"README.TXT",b"STALE.TXT").phase==1
            r=output(final.receipt,b"WORD.ODT",b"ATLAS.ODT")
            assert r.phase==0 and r.length==len(odt) and bytes(r.digest)==hashlib.sha256(odt).digest()
            assert (ext/"ATLAS.ODT").read_bytes()==odt and import_odt((ext/"ATLAS.ODT").read_bytes())==model
            r=output(final.receipt,b"WORD.AWD",b"ATLAS.AWD");assert r.phase==0 and (ext/"ATLAS.AWD").read_bytes()==awd
            r=output(final.receipt,b"WORD.ODT",b"PCWORD.ODT");assert r.phase==2 and r.destination.code==EXISTS
            assert (ext/"PCWORD.ODT").read_bytes()==pc
            print("PASS actual C journal/guarded interchange, 2 committed document files, corrupt input/stale receipt/overwrite denied")
        finally:l.atlas_vfat_exchange_close(x);b.close();l.atlas_mount_witness_close(w)
        # Actual FAT32-format media image, never mounted, independent mtools
        # and dosfstools oracle. PC import and verified Atlas export.
        fat=d/"fat.img"
        with fat.open("wb") as f:f.truncate(64*1024*1024)
        mkfs=a.dosfstools.resolve()/"mkfs.fat";fsck=a.dosfstools.resolve()/"fsck.fat";mcopy=a.mtools.resolve()/"mcopy"
        run(mkfs,"--invariant","-F","32","-s","1","-f","2","-n","ATLASUSB",fat)
        pcf=d/"PCWORD.ODT";pcf.write_bytes(pc);run(mcopy,"-i",fat,pcf,"::PCWORD.ODT");run(fsck,"-n",fat)
        untouched=fat.read_bytes();av=build_image({"README.TXT":b"Atlas16"})
        av2=import_into_atlas(untouched,av,"PCWORD.ODT")
        assert next(e.data for e in parse_image(av2).entries if e.name=="PCWORD.ODT")==pc
        after=export_from_atlas(final.image,untouched,"WORD.ODT")
        path=d/"after.img";path.write_bytes(after);run(fsck,"-n",path)
        out=d/"BACK.ODT";run(mcopy,"-i",path,"::WORD.ODT",out)
        assert out.read_bytes()==odt and import_odt(out.read_bytes())==model
        assert Fat32Image(after).read("PCWORD.ODT")==pc and fat.read_bytes()==untouched
        print("PASS real FAT32 regular-image ODT export and PC import, mcopy/fsck independent validation")
        report={"scope":"actual C and real FAT32 regular-file fixtures; no mounted USB/HPS/native guest Writer",
            "pc_input_sha256":sha(pc),"office_layout_max_delta_0_01mm":delta,"commits":results,
            "original_store_retained":True,"export_sha256":sha(odt),"fat32_independent_readback":True}
        if a.report:a.report.write_text(json.dumps(report,indent=2)+"\n")
        print(json.dumps(report,indent=2))
if __name__=="__main__":main()
