"""Real FAT32 format interoperability on disposable regular disk images."""
import argparse,hashlib,os,struct,subprocess,tempfile,sys,json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"Software/tools"))
if os.environ.get("ATLAS_FAT32_SOURCE"):
    import importlib.util
    spec=importlib.util.spec_from_file_location("atlas_fat32_exchange",os.environ["ATLAS_FAT32_SOURCE"])
    mod=importlib.util.module_from_spec(spec);sys.modules[spec.name]=mod;spec.loader.exec_module(mod)
from atlas_fat32_exchange import Fat32Image,Fat32Error,import_into_atlas,export_from_atlas
from atlasfs import build_image,parse_image,update_copy

def run(*cmd):
    r=subprocess.run([str(x) for x in cmd],check=True,capture_output=True,text=True,timeout=60)
    return r.stdout
REJECTED=[]
def bad(code,fn):
    try:fn()
    except Fat32Error as e:
        assert e.code==code,(e.code,code,str(e));REJECTED.append(code);return e
    raise AssertionError("accepted "+code)
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--mtools",required=True,type=Path);p.add_argument("--dosfstools",required=True,type=Path);p.add_argument("--report",type=Path);a=p.parse_args()
    mcopy=a.mtools/"mcopy";mdir=a.mtools/"mdir";mkfs=a.dosfstools/"mkfs.fat";fsck=a.dosfstools/"fsck.fat"
    out={}
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);base=d/"base.img"
        with base.open("wb") as f:f.truncate(64*1024*1024)
        run(mkfs,"-F","32","-s","1","-f","2","-n","ATLASUSB",base)
        seed=d/"seed";seed.write_bytes(b"hello from another computer")
        zero=d/"empty";zero.write_bytes(b"")
        run(mcopy,"-i",base,seed,"::OLD.TXT");run(mcopy,"-i",base,zero,"::ZERO.BIN")
        run(fsck,"-n",base);raw=base.read_bytes();sha=hashlib.sha256(raw).hexdigest()
        v=Fat32Image(raw)
        assert v.read("OLD.TXT")==seed.read_bytes() and v.read("ZERO.BIN")==b""
        assert set(v.names())=={"OLD.TXT","ZERO.BIN"}
        def oracle(image,name,payload,tag):
            path=d/(tag+".img");path.write_bytes(image)
            result=run(fsck,"-n",path)
            copy=d/(tag+".out");run(mcopy,"-i",path,"::"+name,copy)
            assert copy.read_bytes()==payload
            listing=run(mdir,"-i",path,"::")
            assert name.split(".")[0] in listing
            out[tag]={"bytes":len(payload),"sha256":hashlib.sha256(payload).hexdigest(),"fsck":result.strip().splitlines()[-1].split(": ")[-1]}
            return path
        payload=bytes(range(256))*5+b"tail"
        img=v.save("HELLO.BAS",payload)
        assert raw==base.read_bytes() and Fat32Image(img).read("OLD.TXT")==seed.read_bytes()
        path=oracle(img,"HELLO.BAS",payload,"new")
        replaced=Fat32Image(img).save("OLD.TXT",b"x"*2000,replace=True)
        assert Fat32Image(replaced).read("HELLO.BAS")==payload and Fat32Image(img).read("OLD.TXT")==seed.read_bytes()
        oracle(replaced,"OLD.TXT",b"x"*2000,"replace")
        # External tool modifies an atlas-produced image, then Atlas reads it.
        (d/"third").write_bytes(b"mtools round trip")
        run(mcopy,"-i",path,d/"third","::THIRD.BIN");run(fsck,"-n",path)
        assert Fat32Image(path.read_bytes()).read("THIRD.BIN")==b"mtools round trip"
        out["external_roundtrip"]=True
        # Interchange with the actual AtlasFS v1 regular-image codec.
        av=build_image({"README.TXT":b"Atlas native file"})
        imported=import_into_atlas(path.read_bytes(),av,"THIRD.BIN")
        assert {e.name:e.data for e in parse_image(imported).entries}=={"README.TXT":b"Atlas native file","THIRD.BIN":b"mtools round trip"}
        av2=update_copy(imported,{"HELLO.BAS":b'PRINT "HELLO"\n'})
        exchanged=export_from_atlas(av2,raw,"HELLO.BAS")
        oracle(exchanged,"HELLO.BAS",b'PRINT "HELLO"\n',"atlas_export")
        assert import_into_atlas(exchanged,av,"HELLO.BAS")==update_copy(av,{"HELLO.BAS":b'PRINT "HELLO"\n'})
        bad("NAME",lambda:export_from_atlas(build_image({"LONGFILENAME.BAS":b"x"}),raw,"LONGFILENAME.BAS"))
        out["atlasfs_roundtrip"]=True
        # Both FATs get the same bad marker; advisory FSInfo counts are unknown.
        def both(b,c,val):
            for fat in v.fat_offsets:struct.pack_into("<I",b,fat+c*4,val)
        b=bytearray(raw);bad_cluster=next(c for c in range(2,v.max_cluster+1) if v.fat[c]==0)
        both(b,bad_cluster,0x0ffffff7)
        for fsi in v.fsinfo_offsets:struct.pack_into("<II",b,fsi+488,0xffffffff,0xffffffff)
        vb=Fat32Image(bytes(b));badimg=vb.save("BADTEST.BIN",b"bad cluster bypass"*100)
        vr=Fat32Image(badimg);assert vr.fat[bad_cluster]&0x0fffffff==0x0ffffff7 and bad_cluster not in vr.entries["BADTEST.BIN"].chain
        oracle(badimg,"BADTEST.BIN",b"bad cluster bypass"*100,"bad_cluster")
        lock=v.cluster_lba(bad_cluster);blocked=v.save("LOCKED.BIN",b"safe",blocked_write={lock})
        assert lock!=Fat32Image(blocked).cluster_lba(Fat32Image(blocked).entries["LOCKED.BIN"].chain[0])
        assert Fat32Image(blocked).fat[bad_cluster]&0x0fffffff==0 # not marked bad
        e=bad("BLOCKED_WRITE",lambda:v.save("FAIL.BIN",b"data",blocked_write={v.fat_offsets[0]//512}))
        assert e.lba==v.fat_offsets[0]//512
        e=bad("BLOCKED_READ",lambda:v.read("OLD.TXT",blocked_read={v.cluster_lba(v.entries["OLD.TXT"].chain[0])}))
        assert e.lba==v.cluster_lba(v.entries["OLD.TXT"].chain[0])
        bad("EXISTS",lambda:v.save("OLD.TXT",b"x"));bad("NAME",lambda:v.save("../BAD.TXT",b"x"))
        bad("NAME",lambda:v.save("LONGFILENAME.TXT",b"x"))
        # Corrupt FAT mirror or live chain, and reject unsupported root objects.
        b=bytearray(raw);struct.pack_into("<I",b,v.fat_offsets[0]+bad_cluster*4,0x0fffffff)
        bad("FAT_MIRROR",lambda:Fat32Image(bytes(b)))
        c=v.entries["OLD.TXT"].chain[0]
        b=bytearray(raw);both(b,c,c);bad("CHAIN",lambda:Fat32Image(bytes(b)))
        b=bytearray(raw);both(b,c,0x0ffffff7);bad("BAD_CLUSTER",lambda:Fat32Image(bytes(b)))
        b=bytearray(raw);both(b,bad_cluster,0x0fffffff);bad("ORPHAN",lambda:Fat32Image(bytes(b)))
        b=bytearray(img);v2=Fat32Image(img);entry=v2.entries["HELLO.BAS"];o=entry.offset
        struct.pack_into("<H",b,o+20,c>>16);struct.pack_into("<H",b,o+26,c&65535);struct.pack_into("<I",b,o+28,5)
        bad("CROSS_LINK",lambda:Fat32Image(bytes(b)))
        b=bytearray(raw);b[v.entries["OLD.TXT"].offset+11]|=1;ro=Fat32Image(bytes(b));bad("READ_ONLY",lambda:ro.save("OLD.TXT",b"x",replace=True))
        # Mtools creates a genuine VFAT long filename; root-only profile
        # deliberately rejects instead of silently damaging its metadata.
        lf=d/"lfn.img";lf.write_bytes(raw);run(mcopy,"-i",lf,seed,"::Long File Name.txt")
        bad("UNSUPPORTED",lambda:Fat32Image(lf.read_bytes()))
        assert v.save("OLD.TXT",seed.read_bytes(),replace=True)==raw
        bad("BLOCKED_READ",lambda:Fat32Image(raw,blocked_read={v.fat_offsets[0]//512}))
        bad("BLOCKED_WRITE",lambda:v.save("FAIL.BIN",b"x",blocked_write={v.fsinfo_offsets[0]//512}))
        bad("BLOCKED_WRITE",lambda:v.save("FAIL.BIN",b"x",blocked_write={v.cluster_lba(v.root)}))
        # MBR/GPT is not accepted as a volume: a changed BPB hidden sector
        # is deliberately unsupported by this root-only image profile.
        b=bytearray(raw);struct.pack_into("<I",b,28,63);bad("UNSUPPORTED",lambda:Fat32Image(bytes(b)))
        # Existing multi-cluster root directory produced by mtools.
        crowded=d/"crowded.img";crowded.write_bytes(raw)
        for i in range(20):run(mcopy,"-i",crowded,seed,f"::A{i:02}.TXT")
        cv=Fat32Image(crowded.read_bytes());assert len(cv.root_chain)>1
        after=cv.save("EXTRA.TXT",b"root chain")
        oracle(after,"EXTRA.TXT",b"root chain","root_chain")
        # A full one-cluster root cannot silently overwrite a live slot.
        full=raw
        for i in range(13):full=Fat32Image(full).save(f"Z{i:02}.TXT",b"")
        fv=Fat32Image(full);assert len(fv.root_chain)==1 and len(fv.names())==15
        bad("NO_SPACE",lambda:fv.save("FULL.TXT",b"x"))
        assert fv.read("OLD.TXT")==seed.read_bytes()
        out["full_root_preserved"]=True
        # The maximum supported transfer is an actual 4 MiB file; compare
        # byte oracle independently using mtools, reject larger payload.
        big=bytes(range(256))*16384
        large=v.save("BIG.BIN",big);oracle(large,"BIG.BIN",big,"maximum_4mib")
        bad("BOUNDS",lambda:v.save("TOOBIG.BIN",big+b"x"))
        assert hashlib.sha256(base.read_bytes()).hexdigest()==sha
        out["negative_checks"]=REJECTED;out["negative_count"]=len(REJECTED);out["source_unchanged"]=True;out["scope"]="synthetic FAT32 volume images; no actual mount, USB or SD"
        print(json.dumps(out,indent=2))
    if a.report:a.report.write_text(json.dumps(out,indent=2)+"\n")
if __name__=="__main__":main()
