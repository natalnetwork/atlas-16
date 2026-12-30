"""Opt-in IR2 canonical offline image and legacy exact byte compatibility."""
import copy
import hashlib
import json
from pathlib import Path
import struct
import subprocess
import sys
import tempfile
from atlas_instruction_image import pack_image, verify_image, build_from_files
from test_atlas_instruction_overlay_image import words
from atlas_overlay_host import load_pinned

ROOT = Path(__file__).resolve().parents[1]
# Captured from the pre-IR2 packer (IR1 source unchanged at this checkpoint).
LEGACY = (
    ("7b0baffd2bda12ec62dd6d7c017ab6d323a5a1ab5c292ef4079e3b4c213fc3f7","5c1e5489a3d09b0829b374170da32f1779ff4d422973acd65ff96cc1591046a1"),
    ("914260d9ee45aaf3c636b2637e3eae83bf3356037c5dbb0ede32b37c5b902631","803be74766757cec0f20f164f66cf2da86b0354a041602516252e50322a9953d"),
    ("a656f084c919899e279b769d69740f9bd2643f8cbc7f49394f8eb9045498ea29","87e3bf50df5e74d8e3c1e14bcc159118036c6f0503b2033f04cc19095cf47699"),
    ("8ea03e8da2be1d3510d0d1c9dd8d6222a424cb5348f83e955e83ff3de805167f","2616119243160160174a6dde6d412a81cc7ccda0a92b797f853726d003a8f5e4"),
)
def sha(b):
    return hashlib.sha256(b).hexdigest()

def serialized(m):
    return (json.dumps(m, indent=2, sort_keys=True)+"\n").encode()

def main():
    checks = negatives = 0
    def ck(ok, text):
        nonlocal checks
        assert ok, text
        checks += 1
    def rejects(fn, *args, **kwargs):
        nonlocal negatives
        try:
            fn(*args, **kwargs)
        except (ValueError, OSError):
            negatives += 1
            return
        raise AssertionError("accepted invalid " + fn.__name__)
    legacy_base = words(32728,0xface)
    legacy_pages = [words(8192,0xc0de),words(13,0x1234),words(8192,0x55aa)]
    for count,(payload_digest,meta_digest) in enumerate(LEGACY,1):
        a,m = pack_image(legacy_base,legacy_pages[:count-1])
        ck((sha(a),sha(serialized(m))) == (payload_digest,meta_digest), "IR1 regression pin")
        ck(pack_image(legacy_base,legacy_pages[:count-1],profile=4)==(a,m),"explicit IR1 same bytes")
        b,wide=pack_image(legacy_base,legacy_pages[:count-1],profile=8)
        ck(a==b and wide["format"]=="ATLAS-IR2","identical payload does not authorize IR2")
        rejects(verify_image,b,wide,sha(b))
        rejects(verify_image,a,m,sha(a),profile=8)
    class NoAccess:
        # Legacy production client must reject before any transport call.
        def read_status(self):raise AssertionError("legacy status read on IR2")
        def exchange(self,request):raise AssertionError("legacy command on IR2")
        def revoke(self):raise AssertionError("legacy revoke on IR2")
    base = words(32725,0x4321)
    pages = [words(n,0x6500+i*0x111) for i,n in enumerate([8192,5,8191,6012,8192,31,8192],1)]
    for count in range(1,9):
        image,m=pack_image(base,pages[:count-1],profile=8)
        ck(m["format"]=="ATLAS-IR2" and m["version"]==2,"format")
        ck(m["max_pages"]==8 and m["capacity_words"]==90112 and m["physical_address_bits"]==17
           and m["page_count_bits"]==4 and m["selector_bits"]==3,"profile widths")
        ck(m["physical_words"]==24576+8192*count and len(image)==2*m["physical_words"],"exact size")
        ck(m["published_pages"]==count and m["physical_access_allowed"] is False,"count and offline only")
        ck(image[:len(base)]==base and image[len(base):65536]==bytes(65536-len(base)),"base and padding")
        ck(m["base"]=={"words":len(base)//2,"sha256":sha(base)},"base digest")
        ck(m["common_sha256"]==sha(image[:49152]),"common digest")
        for i,data in enumerate(pages[:count-1],1):
            start=2*(24576+8192*i)
            ck(image[start:start+len(data)]==data,"page content")
            ck(image[start+len(data):start+16384]==bytes(16384-len(data)),"page tail")
            ck(m["overlays"][i-1]=={"page":i,"words":len(data)//2,"sha256":sha(data)},"source hash/order")
        for i in range(count):
            start=2*(24576+8192*i)
            ck(m["page_sha256"][i]==sha(image[start:start+16384]),"padded page digest")
        ck(verify_image(image,m,sha(image),profile=8)==m,"pinned exact image")
        ck(verify_image(image,m,profile=8)==m,"canonical integrity; not authentication")
        rejects(verify_image,image,m,sha(image))
        rejects(load_pinned,NoAccess(),image,m,sha(image),run=True)
        rejects(verify_image,image,m,"0"*64,profile=8)
        for key,value in (("published_pages",True),("published_pages",0),("published_pages",9),
                          ("version",1),("format","ATLAS-IR1"),("physical_access_allowed",True),
                          ("physical_words",m["physical_words"]+1),("max_pages",4),("capacity_words",57344),
                          ("physical_address_bits",16),("page_count_bits",3),("selector_bits",2),
                          ("common_sha256","0"*64),("extra","not canonical")):
            rejects(verify_image,image,{**m,key:value},profile=8)
        for pos in (0,len(base),len(image)-1):
            corrupt=image[:pos]+bytes([image[pos]^1])+image[pos+1:]
            rejects(verify_image,corrupt,m,sha(image),profile=8)
            rejects(verify_image,corrupt,m,profile=8)
        if count>1:
            for field,value in (("page",True),("page",0),("words",0),("words",8193),("sha256","0"*64)):
                invalid=copy.deepcopy(m);invalid["overlays"][0][field]=value
                rejects(verify_image,image,invalid,profile=8)
        if count>2:
            invalid=copy.deepcopy(m);invalid["overlays"][1]["page"]=1
            rejects(verify_image,image,invalid,profile=8)
            invalid=copy.deepcopy(m);invalid["overlays"].reverse()
            rejects(verify_image,image,invalid,profile=8)
        if count==5:
            ck(m["physical_words"]==0x10000,"exact 17-bit terminal count")
    ck(len(image)==180224 and m["physical_words"]==0x16000,"full capacity")
    for a in (0xffff,0x10000,0x15fff):
        expected=pages[(a-24576)//8192-1]
        off=2*((a-24576)%8192)
        ck(image[2*a:2*(a+1)]==(expected[off:off+2] or b"\0\0"),"high physical word")
    corrupt=bytearray(image);corrupt[len(base)]=1
    rejects(verify_image,bytes(corrupt),{**m,"image_sha256":sha(corrupt)},profile=8)
    reordered=bytearray(image)
    a,b=2*(24576+6*8192),2*(24576+7*8192)
    reordered[a:b],reordered[b:b+16384]=reordered[b:b+16384],reordered[a:b]
    rejects(verify_image,bytes(reordered),{**m,"image_sha256":sha(reordered)},profile=8)
    for profile in (True,False,0,1,7,9,8.0,"8",None):
        rejects(pack_image,base,pages,profile=profile)
        rejects(verify_image,image,m,profile=profile)
    for b,pp in ((b"",[]),(b"x",[]),(bytes(65538),[]),(base,[b""]),(base,[b"x"]),
                 (base,[bytes(16386)]),(base,pages+[b"12"])):
        rejects(pack_image,b,pp,profile=8)
    rejects(pack_image,base,pages)
    with tempfile.TemporaryDirectory() as d:
        p=Path(d);b=p/"base";b.write_bytes(base)
        paths=[]
        for i,data in enumerate(pages,1):
            f=p/f"p{i}";f.write_bytes(data);paths.append(f)
        hashes=[sha(x) for x in pages]
        out=p/"out"
        info=build_from_files(b,paths,out,sha(base),hashes,profile=8)
        ck(info==m and (out/"instruction_store.rom16le").read_bytes()==image,"file pack")
        ck((out/"manifest.json").read_bytes()==serialized(m),"canonical manifest file")
        ck("ATLAS-IR2" in (out/"READ-ME.txt").read_text(),"offline profile identified")
        rejects(build_from_files,b,paths,out,sha(base),hashes,profile=8)
        rejects(build_from_files,b,paths,p/"badbase","0"*64,hashes,profile=8)
        for i in range(7):
            wrong=hashes.copy();wrong[i]="0"*64
            rejects(build_from_files,b,paths,p/f"badhash{i}",sha(base),wrong,profile=8)
        rejects(build_from_files,b,paths,p/"badcount",sha(base),hashes[:-1],profile=8)
        rejects(build_from_files,b,paths,p/"legacy",sha(base),hashes)
        reordered_paths=paths.copy();reordered_paths[5],reordered_paths[6]=reordered_paths[6],reordered_paths[5]
        rejects(build_from_files,b,reordered_paths,p/"wrongorder",sha(base),hashes,profile=8)
        symlink=p/"symlink";symlink.symlink_to(paths[-1])
        rejects(build_from_files,b,paths[:-1]+[symlink],p/"badlink",sha(base),hashes,profile=8)
        ck(not any(x.name.startswith("bad") or x.name=="wrongorder" or x.name=="legacy" for x in p.iterdir()),"no failed output")
        args=[sys.executable,str(ROOT/"Tools/atlas_instruction_image.py"),str(b),str(p/"cli"),
              "--base-sha256",sha(base)]
        for f,digest in zip(paths,hashes):args+=["--page",str(f),"--page-sha256",digest]
        proc=subprocess.run(args+["--profile","8"],check=True,capture_output=True,text=True)
        ck(json.loads(proc.stdout)==m and (p/"cli"/"instruction_store.rom16le").read_bytes()==image,"explicit CLI")
        proc=subprocess.run([x if x!=str(p/"cli") else str(p/"cli-not-opted") for x in args],capture_output=True)
        ck(proc.returncode!=0 and not (p/"cli-not-opted").exists(),"default CLI refuses eight pages")
        proc=subprocess.run([sys.executable,str(ROOT/"Tools/atlas_instruction_image.py"),str(b),str(p/"cli-no-pin"),"--profile","8"],capture_output=True)
        ck(proc.returncode!=0 and not (p/"cli-no-pin").exists(),"CLI requires digest")
    print(f"PASS IR2 offline image {checks} checks, {negatives} rejected cases; four pinned IR1 image/manifest pairs")
if __name__=="__main__":
    main()
