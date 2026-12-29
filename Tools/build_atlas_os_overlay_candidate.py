#!/usr/bin/env python3
"""Offline candidate: partition the exact SDK0.11 source, not a board image.

Common: original boot/OS/renderers. Page0: editor services, Page1: native
BASIC. All cross-page symbolic transfers must be direct jumps; replace
with verified common gates preserving D. Same-page and common targets
remain near. This is a trusted source partition experiment, not a
general proof of indirect call safety or a new released SDK.
"""
import argparse,json,re,struct,sys,tempfile,zipfile
from pathlib import Path
from build_atlas_os_boot import build_boot
from build_sdk_boot_payload import read_sdk
from atlas_instruction_linker import link
from atlas_instruction_image import sha,verify_image
from hackasm import first_pass,second_pass,strip_line,PREDEFINED,DECIMAL
ROOT=Path(__file__).resolve().parents[1]
SDK_SHA="7b8aad32c1f279b16b81ee1f4c47e8bcaa988f53681b19113b60c6b22a14c435"
SELECTOR=25760 # fixture only, not canonical MMIO
SCRATCH=9998  # reserved for candidate gate (no direct old source reference)

def partition(source):
    tokens=[strip_line(s).replace(" ","") for s in source.splitlines() if strip_line(s)]
    a=tokens.index("(SHELL_BASIC_USAGE)");b=tokens.index("(SETUP_LOAD)")
    parts=[tokens[:a],tokens[b:],tokens[a:b]] # common, editor, BASIC
    assert all(p[-1]=="0;JMP" for p in parts),"segment fallthrough"
    labels={}
    counts=[]
    for group,part in enumerate(parts):
        symbols=first_pass(part);pc=sum(not w.startswith("(") for w in part);counts.append(pc)
        for k,v in symbols.items():
            if k not in PREDEFINED:
                if k in labels:raise ValueError("duplicate cross-segment label")
                labels[k]=(group,v)
    assert counts==[24009,4874,3845],counts
    gates={};sites=[]
    for group,part in enumerate(parts):
        for i,t in enumerate(part):
            if not t.startswith("@"):continue
            name=t[1:]
            if DECIMAL.fullmatch(name):
                if i+1<len(part) and ";" in part[i+1]:raise ValueError("untyped numeric jump in source")
                continue
            if name in PREDEFINED:continue
            if name not in labels:raise ValueError("unresolved original label "+name)
            dest=labels[name][0]
            if dest in (0,group):continue
            if i+1==len(part) or ";" not in part[i+1]:
                raise ValueError("cross-page reference is not direct branch: "+name)
            gate="OVERLAY_GATE_"+name
            gates[gate]=(dest-1,name);part[i]="@"+gate
            sites.append((group,name,part[i+1]))
    for part in parts:part.extend(["@FAIL","0;JMP"])
    common="\n".join(parts[0])+"\n";pages=["\n".join(p)+"\n" for p in parts[1:]]
    image,meta,locations=link(common,pages,gates,SELECTOR,"FAIL",preserve_d_scratch=SCRATCH)
    assert verify_image(image,meta,meta["image_sha256"])==meta
    for name,(segment,pc) in labels.items():
        assert locations[name]==([None,pc] if segment==0 else [segment-1,24576+pc])
    gate_addresses=sorted(locations[g][1] for g in gates)
    report={
        "base_legacy_words":sum(counts),"common_original_words":counts[0],
        "common_linked_words":counts[0]+2+16*len(gates),
        "page0_words":counts[1]+2,"page1_words":counts[2]+2,
        "free_overlay_words":2*8192-counts[1]-counts[2]-4,
        "published_pages":2,"gate_count":len(gates),"redirected_sites":len(sites),
        "selector_fixture":SELECTOR,"gate_scratch_candidate":SCRATCH,
        "physical_access_allowed":False
    }
    return image,meta,locations,report,gate_addresses

def test_html(html,image,addresses):
    words=list(struct.unpack(f"<{len(image)//2}H",image))
    rom=re.findall(r"const ROM=(\[[\d,]+\]);",html)
    if len(rom)!=1:raise ValueError("expected exact SDK ROM literal")
    html=html.replace("const ROM="+rom[0]+";","const ROM="+json.dumps(words[:32768],separators=(",",":"))+";",1)
    anchor="root.AtlasDesktopRuntime={AtlasDesktopCPU,render};\n})(globalThis);"
    if html.count(anchor)!=1:raise ValueError("runtime class anchor drift")
    code=(ROOT/"Software/simulator/instruction_overlay_core.js").read_text()
    model=anchor+"\n"+code+f"\nglobalThis.AtlasDesktopRuntime.AtlasDesktopCPU=globalThis.AtlasInstructionOverlay.bankedDesktop({json.dumps(words,separators=(',',':'))},{SELECTOR},{SCRATCH},{json.dumps(addresses)});\n"
    return html.replace(anchor,model,1).replace("Runtime 0.17 Preview","Banked ROM experiment (functional model; not released)")

def build(sdk,font,output):
    expected,raw,disk,info=read_sdk(sdk,SDK_SHA)
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        base=build_boot(tmp,desktop_font=font.resolve(),desktop_pointer=True,desktop_cursor=True,
            desktop_compact=True,cursor_compact=True,scene_compact=True,shell_compact=True,
            sound_test=True,monitor_import=True,app_text=True,app_gui=True,native_basic=True,native_editor_services=True,
            native_basic_division=True,shell_key_match=True,native_basic_compact=True,native_editor_open=True,
            native_basic_unpack_safe=True,rom_tail_merge=True,native_basic_for=True,native_basic_text=True,native_writer=True)
        words=[int(w,16) for w in (tmp/"atlas_boot.hex").read_text().splitlines()]
        assert words==expected and base["rom_words"]==32728,"source does not reproduce exact delivered ROM"
        image,manifest,labels,report,gates=partition((tmp/"atlas_boot.asm").read_text())
    with zipfile.ZipFile(sdk) as z:
        html=z.read(info["profile"]+"/Atlas16-Native-Editor-Runtime-0.17.html").decode()
    model=test_html(html,image,gates)
    output=Path(output);output.mkdir(exist_ok=False)
    created=[]
    try:
        for name,data in {
            "instruction_store.rom16le":image,"manifest.json":json.dumps(manifest,indent=2).encode(),
        "labels.json":json.dumps(labels,indent=2,sort_keys=True).encode(),
        "partition.json":json.dumps(report,indent=2).encode(),
        "Overlay-Candidate.html":model.encode(),"APPS11.IMG":disk
        }.items():
            path=output/name
            with path.open("xb") as f:
                created.append(path);f.write(data)
    except BaseException:
        for path in created:path.unlink(missing_ok=True)
        output.rmdir()
        raise
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("sdk",type=Path);p.add_argument("output",type=Path);p.add_argument("--font",type=Path,required=True);a=p.parse_args()
    print(json.dumps(build(a.sdk,a.font,a.output),indent=2))
if __name__=="__main__":main()
