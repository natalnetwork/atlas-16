"""Assemble the isolated native ATX3 guest, never modify the normal boot ROM."""
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"Software/tools"))
from hackasm import first_pass,second_pass
def assembled():
    src=["(RETURN)","@RETURN","0;JMP"]
    for file in ("atx3_load.asm","atx3_event.asm"):src+=(ROOT/"Software/os"/file).read_text().splitlines()
    labels=first_pass(src);symbols=labels.copy();words=[int(w,2) for w in second_pass(src,symbols)]
    if labels!=symbols:raise ValueError("unresolved guest symbol")
    return words,labels
def payload():
    rom,labels=assembled()
    return dict(rom=rom,load=labels["ATX3_LOAD"],event=labels["ATX3_EVENT"],ret=labels["RETURN"])
