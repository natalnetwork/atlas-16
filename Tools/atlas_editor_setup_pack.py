#!/usr/bin/env python3
"""Build a data-only native editor setup manifest and six profile bundles.

One editable JSON source -> EDITOR.ASE and PLAIN/BASIC/PYTHON/C/JACK/HACK.ASP.
No actual guest loader or device operations in this host tool.
"""
import argparse,json,struct
from pathlib import Path
from atlas_lex_setup import encode_lex
from atlas_indent_setup import encode_indent
from atlas_native_edit_colors import encode_theme
from atlas_extension_setup import encode_extensions,IDS
NAMES=("PLAIN","BASIC","PYTHON","C","JACK","HACK")
def encode_bundle(setup,profile):
    if type(profile) is not int or not 0<=profile<=5:raise ValueError("invalid native profile ID")
    encode_extensions(setup)
    if profile==0:filename="NO_EXTENSION"
    else:
        p=next(x for x in setup["languages"] if IDS[x["id"]]==profile);filename="PROFILE"+p["extensions"][0]
    word,rules=encode_lex(setup,filename);indent=encode_indent(setup,filename);theme=encode_theme(setup)
    total=10+len(word)+len(rules)+len(indent)+len(theme)
    if total>1792:raise ValueError("native profile bundle exceeds exclusive staging")
    return [0x5341,0x3150,1,profile,total,len(word),len(rules),len(indent),len(theme),0,*word,*rules,*indent,*theme]
def build_files(setup,resident=False):
    def pack(w):return struct.pack("<"+"H"*len(w),*w)
    data={"EDITOR.ASE":pack(encode_extensions(setup))}
    data.update({name+".ASP":pack(encode_bundle(setup,i)) for i,name in enumerate(NAMES)})
    if resident:
        data.update({f"L{i}.ASP":data[name+".ASP"] for i,name in enumerate(NAMES)})
    return data
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("setup",type=Path);p.add_argument("output_directory",type=Path);p.add_argument("--resident",action="store_true",help="Include filename-selected L0..L5.ASP aliases");a=p.parse_args()
    raw=a.setup.read_bytes()
    if len(raw)>65536:raise SystemExit("setup exceeds 64 KiB")
    try:data=build_files(json.loads(raw),resident=a.resident)
    except (ValueError,TypeError) as e:raise SystemExit(str(e))
    a.output_directory.mkdir(parents=True,exist_ok=False)
    for name,value in data.items():(a.output_directory/name).write_bytes(value)
    print("ASE1 + six ASP1 profiles:",", ".join(f"{n}={len(v)} bytes" for n,v in data.items()))
if __name__=="__main__":main()
