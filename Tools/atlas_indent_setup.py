#!/usr/bin/env python3
"""Compile declarative AtlasEdit indent rules to isolated native ASI1."""
import argparse,json,struct
from pathlib import Path
from atlas_word_setup import encode_profile,filename_extension,WORD
KINDS=("none","explicit","colon","braces")
def encode_indent(setup,filename):
    encode_profile(setup,filename) # validate ID/extension/word subset
    ext=filename_extension(filename)
    p=next((x for x in setup["languages"] if ext in [e.lower() for e in x["extensions"]]),None)
    r=p.get("indent") if p else {"kind":"none","size":2,"open":[],"close":[],"middle":[],"ifEnd":""}
    if not isinstance(r,dict) or r.get("kind") not in KINDS or type(r.get("size")) is not int or not 1<=r["size"]<=8:raise ValueError("invalid indentation profile")
    fold=bool(p and p["caseInsensitive"]);canonical=lambda s:s.upper() if fold else s
    if_end=r.get("ifEnd")
    if not isinstance(if_end,str) or (if_end and not WORD.fullmatch(if_end)):raise ValueError("invalid conditional terminator")
    if_end=canonical(if_end)
    entries={}
    for i,k in enumerate(("open","close","middle")):
        words=r.get(k)
        if not isinstance(words,list) or len(words)>256 or any(not isinstance(w,str) or not WORD.fullmatch(w) for w in words):raise ValueError("invalid indentation words")
        for w in words:
            w=canonical(w);entries[w]=entries.get(w,0)|(1<<i)
    payload=list(map(ord,if_end))
    for w,flags in entries.items():payload.extend((flags,len(w),*map(ord,w)))
    total=9+len(payload)
    if len(entries)>128 or total>512:raise ValueError("native indentation table capacity")
    return [0x5341,0x3149,1,total,KINDS.index(r["kind"]),r["size"],int(fold),len(entries),len(if_end),*payload]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("setup",type=Path);p.add_argument("filename");p.add_argument("output",type=Path);a=p.parse_args()
    raw=a.setup.read_bytes()
    if len(raw)>65536:raise SystemExit("setup exceeds 64 KiB")
    try:words=encode_indent(json.loads(raw),a.filename)
    except (ValueError,TypeError) as e:raise SystemExit(str(e))
    with a.output.open("xb") as f:f.write(struct.pack("<"+"H"*len(words),*words))
    print(f"ASI1 {words[7]} indentation words, {len(words)} table words")
if __name__=="__main__":main()
