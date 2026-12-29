"""Exact offline overlay image, order/length/hash checks, no live loader."""
import hashlib,json,struct,tempfile,subprocess,sys
from pathlib import Path
from atlas_instruction_image import pack_image,verify_image,build_from_files,read_bounded
ROOT=Path(__file__).resolve().parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def words(n,seed):return struct.pack(f"<{n}H",*((i*73^seed)&65535 for i in range(n)))
def fails(fn,*args):
    try:fn(*args)
    except (ValueError,OSError):return
    raise AssertionError(f"accepted malformed {fn.__name__}")
def main():
    base=words(32728,0xface)
    pages=[words(8192,0xc0de),words(13,0x1234),words(8192,0x55aa)]
    for count in range(1,5):
        extras=pages[:count-1]
        image,manifest=pack_image(base,extras)
        assert image[:len(base)]==base
        assert image[len(base):65536]==bytes(65536-len(base))
        assert len(image)==(24576+8192*count)*2
        for nr,data in enumerate(extras,1):
            start=(24576+8192*nr)*2
            assert image[start:start+len(data)]==data
            assert image[start+len(data):start+16384]==bytes(16384-len(data))
        assert manifest["published_pages"]==count
        assert manifest["image_sha256"]==sha(image)
        assert manifest["physical_words"]==len(image)//2
        assert manifest["physical_access_allowed"] is False
        assert verify_image(image,manifest,sha(image))==manifest
        for pos in (0,len(base),len(image)-1):
            bad=image[:pos]+bytes([image[pos]^1])+image[pos+1:]
            fails(verify_image,bad,manifest,sha(image))
            fails(verify_image,bad,manifest,None)
        for key,value in (("published_pages",True),("physical_access_allowed",True),("physical_words",0),("common_sha256","0"*64)):
            modified={**manifest,key:value}
            fails(verify_image,image,modified,None)
        fails(verify_image,image,manifest,"0"*64)
    for b,p in [(b"",[]),(b"x",[]),(bytes(65538),[]),(base,[b""]),(base,[b"x"]),(base,[bytes(16386)]),(base,pages+[b"12"])]:
        fails(pack_image,b,p)
    image,m=pack_image(base,pages)
    # A self-consistent tampered padding and a reordered page cannot be
    # accepted against original metadata, even if the whole digest changes.
    bad=bytearray(image);bad[len(base)]=1
    fails(verify_image,bytes(bad),{**m,"image_sha256":sha(bad)},None)
    reordered=bytearray(image);reordered[65536:81920],reordered[81920:98304]=reordered[81920:98304],reordered[65536:81920]
    fails(verify_image,bytes(reordered),{**m,"image_sha256":sha(reordered)},None)
    with tempfile.TemporaryDirectory() as d:
        p=Path(d);b=p/"base";b.write_bytes(base)
        pp=[]
        for i,data in enumerate(pages):
            path=p/f"page{i+1}";path.write_bytes(data);pp.append(path)
        out=p/"out"
        info=build_from_files(b,pp,out,sha(base),[sha(v) for v in pages])
        assert info==m
        assert (out/"instruction_store.rom16le").read_bytes()==image
        assert json.loads((out/"manifest.json").read_text())==m
        fails(build_from_files,b,pp,out,sha(base),[sha(v) for v in pages])
        fails(build_from_files,b,pp,p/"badbase","0"*64,[sha(v) for v in pages])
        fails(build_from_files,b,pp,p/"badpage",sha(base),["0"*64,*[sha(v) for v in pages[1:]]])
        fails(build_from_files,b,pp,p/"badcount",sha(base),[])
        symlink=p/"link";symlink.symlink_to(b)
        fails(read_bounded,symlink,65536)
        assert not any((p/n).exists() for n in ("badbase","badpage","badcount"))
    print("PASS offline instruction image 1..4 pages, canonical zero padding, ordered exact hashes, malformed/oversize/tamper/symlink/exclusive output checks")
if __name__=="__main__":main()
