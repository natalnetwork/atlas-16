#!/usr/bin/env python3
"""ASE1 manifest of data-only filename extension -> language IDs."""
import argparse,json,struct
from pathlib import Path
from atlas_word_setup import encode_profile
IDS={"basic":1,"python":2,"c":3,"jack":4,"hack":5}
def encode_extensions(setup):
    encode_profile(setup,"")
    rows=[]
    for p in setup["languages"]:
        for ext in p["extensions"]:
            ext=ext.lower()[1:];rows.append((IDS[p["id"]],ext))
    data=[]
    for profile,ext in rows:data.extend((profile,len(ext),*map(ord,ext)))
    total=6+len(data)
    if len(rows)>80 or total>1024:raise ValueError("native extension table capacity")
    return [0x5341,0x3145,1,total,len(rows),0,*data]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("setup",type=Path);p.add_argument("output",type=Path);a=p.parse_args()
    raw=a.setup.read_bytes()
    if len(raw)>65536:raise SystemExit("setup exceeds 64 KiB")
    try:words=encode_extensions(json.loads(raw))
    except (ValueError,TypeError) as e:raise SystemExit(str(e))
    with a.output.open("xb") as f:f.write(struct.pack("<"+"H"*len(words),*words))
    print(f"ASE1 {words[4]} extension entries, {len(words)} words")
if __name__=="__main__":main()
