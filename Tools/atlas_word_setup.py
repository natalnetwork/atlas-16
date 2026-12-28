#!/usr/bin/env python3
"""Compile one filename-selected word profile from AtlasEdit JSON to ASW1.

Data-only subset (word classes and line-start comment words), not a full
lexer, theme, indentation or native editor service yet. No source eval.
"""
import argparse,json,re,struct
from pathlib import Path
IDS={"basic","python","c","jack","hack"}
WORD=re.compile(r"[A-Za-z_][A-Za-z0-9_]{0,63}\Z")
EXT=re.compile(r"\.[a-z0-9]{1,12}\Z",re.I)
def filename_extension(filename):
    name=str(filename).lower();i=name.rfind(".")
    return name[i:] if i>=0 else ""
def encode_profile(setup,filename):
    if not isinstance(setup,dict) or setup.get("version")!=1 or not isinstance(setup.get("languages"),list) or len(setup["languages"])!=5:raise ValueError("invalid setup version/languages")
    profiles={};exts={}
    for p in setup["languages"]:
        if not isinstance(p,dict) or p.get("id") not in IDS or p["id"] in profiles or type(p.get("caseInsensitive")) is not bool:raise ValueError("invalid language ID/fold")
        profiles[p["id"]]=p
        if not isinstance(p.get("extensions"),list) or not 1<=len(p["extensions"])<=16:raise ValueError("invalid extension list")
        for ext in p["extensions"]:
            if not isinstance(ext,str) or not EXT.fullmatch(ext) or ext.lower() in exts:raise ValueError("invalid/duplicate extension")
            exts[ext.lower()]=p
        if not isinstance(p.get("words"),dict) or not isinstance(p.get("comments"),dict):raise ValueError("word/comment data missing")
        for words in [p["words"].get(k) for k in ("keyword","builtin","constant")]+[p["comments"].get("lineWords")]:
            if not isinstance(words,list) or len(words)>256 or any(not isinstance(w,str) or not WORD.fullmatch(w) for w in words):raise ValueError("invalid identifier")
    ext=filename_extension(filename);p=exts.get(ext)
    entries=[];seen=set()
    if p:
        fold=lambda s:s.upper() if p["caseInsensitive"] else s
        for kind,words in [(6,p["comments"]["lineWords"]),*( (k,p["words"][name]) for k,name in enumerate(("keyword","builtin","constant"),1))]:
            for word in words:
                word=fold(word);key=(kind==6,word)
                if key in seen:continue
                seen.add(key);entries.append((kind,word))
    payload=[]
    for kind,word in entries:payload.extend((kind,len(word),*map(ord,word)))
    total=6+len(payload)
    if len(entries)>128 or total>2048:raise ValueError("native word table capacity")
    return [0x5341,0x3157,1,int(bool(p and p["caseInsensitive"])),len(entries),total,*payload]
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("setup",type=Path);a.add_argument("filename");a.add_argument("output",type=Path);p=a.parse_args()
    raw=p.setup.read_bytes()
    if len(raw)>65536:raise SystemExit("setup exceeds 64 KiB")
    try:words=encode_profile(json.loads(raw),p.filename)
    except (ValueError,TypeError) as e:raise SystemExit(str(e))
    with p.output.open("xb") as f:f.write(struct.pack("<"+"H"*len(words),*words))
    print(f"ASW1 {words[4]} entries, {len(words)} words")
if __name__=="__main__":main()
