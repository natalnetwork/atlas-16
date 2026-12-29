#!/usr/bin/env python3
"""Offline physical instruction-store image, no live HPS or FPGA writes.

Pack one original 32K logical ROM plus up to three opt-in 8K overlays.
All words are little endian; short source regions are explicitly padded
with zero words, not inferred ROM content or an execution-safety promise.
A manifest is integrity metadata, not an image signature.
"""
from pathlib import Path
import argparse,hashlib,json,os,stat

COMMON=24576
PAGE=8192
BASE=COMMON+PAGE
MAX_PAGES=4

def sha(data):
    return hashlib.sha256(data).hexdigest()

def require(cond,msg):
    if not cond:raise ValueError(msg)

def padded(data,words):
    require(type(data) is bytes and 0<len(data)<=words*2 and len(data)%2==0,
            "nonempty even little-endian word input within region required")
    return data+bytes(words*2-len(data))

def pack_image(base,overlays):
    require(type(overlays) in (list,tuple) and len(overlays)<MAX_PAGES,"one base and at most three overlays")
    banks=[padded(base,BASE),*(padded(data,PAGE) for data in overlays)]
    image=b"".join(banks)
    page_count=len(banks)
    metadata={
        "format":"ATLAS-IR1","version":1,"word_order":"little-endian",
        "common_words":COMMON,"page_words":PAGE,"published_pages":page_count,
        "physical_words":len(image)//2,"base":{"words":len(base)//2,"sha256":sha(base)},
        "overlays":[{"page":i,"words":len(data)//2,"sha256":sha(data)} for i,data in enumerate(overlays,1)],
        "common_sha256":sha(image[:COMMON*2]),
        "page_sha256":[sha(image[(COMMON+i*PAGE)*2:(COMMON+(i+1)*PAGE)*2]) for i in range(page_count)],
        "image_sha256":sha(image),"physical_access_allowed":False,
        "physical_qualification":"unverified; offline image only"
    }
    return image,metadata

def verify_image(image,manifest,expected_sha256=None):
    """Reconstruct canonical padding/regions; optional external digest pin."""
    require(type(image) is bytes and type(manifest) is dict,"invalid image or manifest type")
    if expected_sha256 is not None:require(sha(image)==expected_sha256,"wrong externally pinned image digest")
    try:
        count=manifest["published_pages"];base_n=manifest["base"]["words"];ov=manifest["overlays"]
        require(type(count) is int and 1<=count<=MAX_PAGES and type(base_n) is int and 1<=base_n<=BASE,
                "invalid page count or base length")
        require(len(image)==(COMMON+count*PAGE)*2 and type(ov) is list and len(ov)==count-1,
                "invalid image extent")
        extras=[]
        for i,rec in enumerate(ov,1):
            n=rec["words"]
            require(type(n) is int and 1<=n<=PAGE and type(rec["page"]) is int and rec["page"]==i,
                    "invalid overlay order or length")
            start=(COMMON+i*PAGE)*2
            extras.append(image[start:start+n*2])
        rebuilt,canonical=pack_image(image[:base_n*2],extras)
        # Compare serialization to distinguish bool from int. The output
        # bytes must also match canonical zero fill and exact region order.
        require(rebuilt==image and json.dumps(canonical,sort_keys=True)==json.dumps(manifest,sort_keys=True),
                "manifest, payload or padding mismatch")
    except (KeyError,TypeError,IndexError) as e:
        raise ValueError("invalid image metadata") from e
    return canonical

def read_bounded(path,limit):
    fd=os.open(path,os.O_RDONLY|os.O_NOFOLLOW|os.O_NONBLOCK)
    with os.fdopen(fd,"rb") as f:
        meta=os.fstat(f.fileno())
        require(stat.S_ISREG(meta.st_mode) and meta.st_size<=limit,"bounded regular input required")
        data=f.read(limit+1)
    require(len(data)<=limit,"input exceeds limit")
    return data

def build_from_files(base,page_files,output,base_sha256,page_sha256):
    require(len(page_files)<MAX_PAGES and len(page_files)==len(page_sha256),"one digest per explicit overlay required")
    base_bytes=read_bounded(base,BASE*2)
    require(sha(base_bytes)==base_sha256,"wrong externally pinned base digest")
    overlays=[]
    for p,digest in zip(page_files,page_sha256):
        data=read_bounded(p,PAGE*2)
        require(sha(data)==digest,"wrong externally pinned overlay digest")
        overlays.append(data)
    image,m=pack_image(base_bytes,overlays)
    verify_image(image,m,m["image_sha256"])
    output=Path(output);output.mkdir(exist_ok=False)
    created=[]
    try:
        for name,data in {
            "instruction_store.rom16le":image,
            "manifest.json":(json.dumps(m,indent=2,sort_keys=True)+"\n").encode(),
            "READ-ME.txt":b"Offline candidate only. No live HPS/MMIO/FPGA access. No linker or physical qualification. Unused source tails are zero-filled; never assume they trap.\n",
        }.items():
            f=output/name
            with f.open("xb") as h:
                created.append(f);h.write(data)
    except BaseException:
        for f in created:f.unlink(missing_ok=True)
        output.rmdir()
        raise
    return m

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("base",type=Path);p.add_argument("output",type=Path)
    p.add_argument("--base-sha256",required=True)
    p.add_argument("--page",type=Path,action="append",default=[])
    p.add_argument("--page-sha256",action="append",default=[])
    a=p.parse_args()
    print(json.dumps(build_from_files(a.base,a.page,a.output,a.base_sha256,a.page_sha256),indent=2))
if __name__=="__main__":main()
