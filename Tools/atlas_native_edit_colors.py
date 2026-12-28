#!/usr/bin/env python3
"""Data-only theme compilation for native Atlas16 fixed TEXT and RGB332 GUI.

ASC1 stores eight TEXT palette indices and eight GUI RGB332 values.
No native renderer binding yet. The user's JSON remains editable.
"""
import argparse,json,re,struct
from pathlib import Path
KINDS=("plain","keyword","builtin","constant","number","string","comment","operator")
# Exact current TEXT palette from atlas_720_text_mode.sv.
PALETTE=[0x00,0x02,0x10,0x12,0x80,0x82,0x94,0xb6,0x49,0x03,0x1c,0x1f,0xe0,0xe3,0xfc,0xff]
def expand(code):
    r=(code>>5)&7;g=(code>>2)&7;b=code&3
    return ((r<<5)|(r<<2)|(r>>1),(g<<5)|(g<<2)|(g>>1),b*85)
def nearest(rgb,pool):
    # Return index in palette, deterministic lower-index ties. For full
    # RGB332 code space, index is the code itself.
    return min(range(len(pool)),key=lambda i:sum((a-b)**2 for a,b in zip(rgb,expand(pool[i]))))
def encode_theme(config):
    if not isinstance(config,dict) or config.get("version")!=1 or not isinstance(config.get("colors"),dict):raise ValueError("invalid setup")
    result=[0x5341,0x3143,1,len(KINDS)]
    for theme,pool in (("text",PALETTE),("gui",range(256))):
        data=config["colors"].get(theme)
        if not isinstance(data,dict):raise ValueError("missing theme")
        for kind in KINDS:
            color=data.get(kind)
            if not isinstance(color,str) or not re.fullmatch(r"#[0-9a-fA-F]{6}",color):raise ValueError("invalid theme color")
            result.append(nearest(tuple(bytes.fromhex(color[1:])),pool))
    return result
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("setup",type=Path);p.add_argument("output",type=Path);a=p.parse_args()
    raw=a.setup.read_bytes()
    if len(raw)>65536:raise SystemExit("setup exceeds 64 KiB")
    try:words=encode_theme(json.loads(raw))
    except (ValueError,TypeError) as e:raise SystemExit(str(e))
    with a.output.open("xb") as f:f.write(struct.pack("<"+"H"*len(words),*words))
    print("ASC1 theme: 8 TEXT palette indices, 8 GUI RGB332 colors")
if __name__=="__main__":main()
