#!/usr/bin/env python3
"""Offline segmented Hack assembler/linker for the isolated overlay candidate.

Near references are checked against common + current page only; explicit
common far gates switch and read back a page, then jump to a known entry.
They are tail transfers (A and D clobbered); no stack or privilege claim.
Numeric/dynamic jumps remain the trusted assembly author's responsibility.
No canonical selector address or physical programming is performed.
"""
from pathlib import Path
import sys,struct
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"Software/tools"))
from hackasm import first_pass,second_pass,strip_line,PREDEFINED,SYMBOL,DECIMAL
from atlas_instruction_image import pack_image,COMMON,PAGE,MAX_PAGES,require_profile

def require(cond,msg):
    if not cond:raise ValueError(msg)

def collect(source,origin,capacity):
    require(type(source) is str,"assembly source must be text")
    lines=source.splitlines()
    symbols=first_pass(lines)
    ins=[t for s in lines if (t:=strip_line(s)) and not (t.startswith("(") and t.endswith(")"))]
    require(0<len(ins)<=capacity,"segment capacity exceeded or empty")
    labels={k:v+origin for k,v in symbols.items() if k not in PREDEFINED}
    require(all(origin<=v<origin+len(ins) for v in labels.values()),"label points outside initialized code")
    require(len(ins)>=2 and ins[-1].replace(" ","")=="0;JMP" and
            ins[-2].startswith("@") and SYMBOL.fullmatch(ins[-2][1:]),
            "segment must terminate with an explicit symbolic jump (no fallthrough)")
    return ins,labels

def compile_segment(ins,allowed):
    table={**PREDEFINED,**allowed}
    for line in ins:
        if line.startswith("@"):
            sym=line[1:]
            require(DECIMAL.fullmatch(sym) or sym in table,
                    "unknown or cross-page near symbol: "+sym)
    before=dict(table)
    result=second_pass(ins,table)
    require(before==table,"implicit RAM variables forbidden")
    return struct.pack(f"<{len(result)}H",*(int(w,2) for w in result))

def link(common,pages,gates,selector_address,fail_label,*,preserve_d_scratch=None,profile=MAX_PAGES):
    """Return canonical physical bytes, metadata, labels {name:[page|null,PC]}.

    selector_address is explicitly a logical fixture address within the
    reserved post-storage range; this does not allocate the address.
    """
    require_profile(profile)
    require(type(pages) in (list,tuple) and 1<=len(pages)<=profile,
            "one to four source pages required" if profile==MAX_PAGES else "one to eight source pages required")
    require(type(gates) is dict and all(type(k) is str for k in gates),"far gates must map string names")
    require(type(selector_address) is int and 0x6487<=selector_address<0x7000,
            "fixture selector must be in reserved post-storage range")
    ci,cl=collect(common,0,COMMON)
    require(type(fail_label) is str and fail_label in cl,"gate failure target must be common source code")
    infos=[collect(source,COMMON,PAGE) for source in pages]
    if preserve_d_scratch is not None:
        require(type(preserve_d_scratch) is int and 16<=preserve_d_scratch<16384,
                "D-preserving gate requires explicit private RAM scratch")
        for ins in [ci,*(part for part,_ in infos)]:
            for t in ins:
                require(not(t.startswith("@") and DECIMAL.fullmatch(t[1:]) and int(t[1:])==preserve_d_scratch),
                        "gate scratch is directly referenced in input source")

    labels={k:[None,v] for k,v in cl.items()}
    for n,(_,local) in enumerate(infos):
        for k,v in local.items():
            require(k not in labels,"duplicate global label: "+k)
            labels[k]=[n,v]
    gates_code=[]
    for name,pair in sorted(gates.items()):
        require(type(name) is str and SYMBOL.fullmatch(name) and name not in PREDEFINED and name not in labels,
                "invalid or duplicate far-gate symbol")
        require(type(pair) in (tuple,list) and len(pair)==2,"invalid far gate descriptor")
        n,target=pair
        require(type(n) is int and 0<=n<len(pages) and type(target) is str and target in infos[n][1],
                "far gate target must name initialized code in exact page")
        address=infos[n][1][target]
        pc=len(ci)+len(gates_code)
        # Bank selector is written with the selected page, then read back
        # before any transfer. A/D are deliberately clobbered by this ABI.
        ins=[f"@{n}","D=A",f"@{selector_address}","M=D","D=M",f"@{n}",
             "D=D-A","@"+fail_label,"D;JNE",f"@{address}","0;JMP"]
        if preserve_d_scratch is not None:
            # One private non-reentrant foreground word, never touched by
            # fixed common IRQ handlers. Restore D and clear scratch.
            scratch=f"@{preserve_d_scratch}"
            ins=[scratch,"M=D",*ins[:-2],scratch,"D=M","M=0",*ins[-2:]]
        require(pc+len(ins)<=COMMON,"common region has no space for far gates")
        labels[name]=[None,pc];cl[name]=pc;gates_code+=ins
    common_raw=compile_segment(ci+gates_code,cl)
    common_raw+=bytes(COMMON*2-len(common_raw))
    bank_bytes=[]
    for ins,local in infos:
        bank_bytes.append(compile_segment(ins,{**cl,**local}))
    image,meta=pack_image(common_raw+bank_bytes[0],bank_bytes[1:],profile=profile)
    return image,meta,labels
