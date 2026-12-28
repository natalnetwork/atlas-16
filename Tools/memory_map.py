#!/usr/bin/env python3
"""Validate the versioned Atlas CPU word map and regenerate checked-in bindings.

Usage: python3 Tools/memory_map.py --write  (then review Git diff)
       python3 Tools/memory_map.py --check
No runtime JSON dependency is added to either assembler.
"""
import argparse
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
MAP = ROOT / "Spec/memory_map.json"
PY_ASM = ROOT / "Software/tools/hackasm.py"
JAVA = ROOT / "Software/atlas16/src/main/java/br/com/natalnetwork/atlas16/assembler/Symbols.java"
TOP = ROOT / "Hardware/atlas16_top.sv"


def load_map():
    return json.loads(MAP.read_text())


def require(ok, msg):
    if not ok:
        raise ValueError(msg)


def symbols(m):
    return {s["name"]: s["value"] for s in m["symbols"]}


def validate(m):
    require((m["schema_version"],m["address_unit"],m["word_bits"],m["address_bits"]) ==
            (1,"word",16,15), "wrong CPU address geometry")
    layout = [None]*32768
    regions = {}
    selects = set()
    for r in m["regions"]:
        name,lo,hi = r["name"],r["start"],r["end"]
        if "profile" in r:require(r["profile"]=="native_pointer" and (name,lo,hi)==("mouse_meta",0x6443,0x6443),"unknown optional decoder")
        require(0<=lo<=hi<32768, f"invalid range {r}")
        require(all(x is None for x in layout[lo:hi+1]), f"overlap: {name} {lo:04x}")
        layout[lo:hi+1] = [name]*(hi-lo+1)
        if r["kind"]=="reserved":
            require(r["modes"]==[] and r["access"]=="none", "reserved range cannot be selected")
        else:
            require(name not in regions, f"duplicate region {name}")
            regions[name]=r
        if lo>0x6000 and r["kind"]!="reserved":
            require(r["modes"]==["plus"],f"extension visible in classic: {name}")
            select=r.get("select")
            require(select and re.fullmatch(r"sel_[a-z_]+",select) and select not in selects,
                    f"invalid/duplicate decoder select {name}")
            selects.add(select)
    require(all(x is not None for x in layout),"gap: must be explicitly reserved")
    for name,lo,hi in (("ram",0,0x3fff),("screen",0x4000,0x5fff),("kbd",0x6000,0x6000)):
        r=regions[name]
        require((r["start"],r["end"],set(r["modes"]))==(lo,hi,{"classic","plus"}),f"classic boundary {name}")
    require(regions["kbd"]["access"]=="RO","keyboard is read-only")
    require(layout[0x7000:]==["bank_window"]*4096,"bank window must not contain MMIO")
    b=m["external_memory"]
    require(b["capacity_bytes"]==128*1024**2 and b["capacity_words"]*2==b["capacity_bytes"],"external capacity")
    require(b["window_words"]==4096 and b["bank_count"]*b["window_words"]==b["capacity_words"],"bank geometry")
    require(b["bank_count"]==1<<b["bank_bits"] and b["bank_bits"]==14 and
            b["capacity_words"]==1<<b["physical_word_address_bits"],"external address width")
    require((b["write_protect_bit"],b["reserved_bit"],b["bank_control_reset"])==(14,15,0),"BANK_CTRL layout")
    seen_names=set(); seen_addr=set(); registers={}
    for reg in m["registers"]:
        name,addr=reg["name"],reg["address"]
        require(name not in seen_names and addr not in seen_addr,f"duplicate register: {name}")
        require(0<=addr<32768 and layout[addr]==reg["region"] and reg["region"]!="reserved",
                f"register outside its decoder: {name}")
        require(reg["access"] in ("RW","RO","WO","RW1C"),f"unknown access: {name}")
        require(reg["reset"] is None or 0<=reg["reset"]<=65535,f"reset value {name}")
        require(bool(reg["status"]),f"missing register status {name}")
        seen_names.add(name); seen_addr.add(addr); registers[name]=addr
    require(registers.get("BANK_CTRL")==0x6430,"BANK_CTRL address")
    seen_names=set()
    for sym in m["symbols"]:
        name,val,kind=sym["name"],sym["value"],sym["kind"]
        require(name not in seen_names and re.fullmatch(r"[A-Za-z_.$:][A-Za-z0-9_.$:]*",name),f"invalid symbol {name}")
        seen_names.add(name)
        if kind=="constant":
            require(0<=val<=65535,f"bad 16-bit constant {name}")
        else:
            require(kind=="address" and 0<=val<32768,f"bad A address {name}")
            if val>=0x6001:
                require(registers.get(name)==val,f"symbol not matching register {name}")
            elif val>=0x4000:
                require((name,val) in (("SCREEN",0x4000),("KBD",0x6000)),f"invalid classic alias {name}")
    return layout


def renders(m):
    validate(m)
    # Replace only the generated table, not assembler implementation.
    begin="# BEGIN GENERATED CPU MEMORY SYMBOLS (Spec/memory_map.json)"
    end="# END GENERATED CPU MEMORY SYMBOLS"
    py=PY_ASM.read_text()
    if begin not in py:
        py=re.sub(r"PREDEFINED = \{.*?\n\}",begin+"\nPREDEFINED = {}\n"+end,py,count=1,flags=re.S)
    table=begin+"\nPREDEFINED = {\n"+"".join(
        f"    {s['name']!r}: 0x{s['value']:04X},\n" for s in m["symbols"])+"}\n"+end
    py=re.sub(re.escape(begin)+r".*?"+re.escape(end),lambda _:table,py,flags=re.S)
    java="""// Generated by Tools/memory_map.py from Spec/memory_map.json. Do not edit.
package br.com.natalnetwork.atlas16.assembler;

import java.util.HashMap;
import java.util.Map;

public final class Symbols {
    private Symbols() {}

    public static Map<String, Integer> predefined() {
        Map<String, Integer> t = new HashMap<>();
"""
    java+="".join(f'        t.put("{s["name"]}", 0x{s["value"]:04X});\n' for s in m["symbols"])
    java+="        return t;\n    }\n}\n"
    top=TOP.read_text()
    b="    // BEGIN GENERATED CPU DECODER (Spec/memory_map.json)"
    e="    // END GENERATED CPU DECODER"
    if b not in top:
        top=re.sub(r"    assign sel_vga\s*=.*?    assign sel_pad\s*=.*?;\n",b+"\n"+e+"\n",top,count=1,flags=re.S)
    decoder=b+"\n    logic sel_bank_window; // decoded, physical backing pending\n"
    for r in m["regions"]:
        if "select" not in r: continue
        lo,hi=r["start"],r["end"]
        cond=f"cpu_mem_addr == 16'h{lo:04X}" if lo==hi else f"(cpu_mem_addr >= 16'h{lo:04X}) && (cpu_mem_addr <= 16'h{hi:04X})"
        profile=" && (NATIVE_720P!=0 && NATIVE_POINTER_MMIO!=0)" if r.get("profile")=="native_pointer" else ""
        decoder+=f"    assign {r['select']} = hack_plus{profile} && ({cond});\n"
    decoder+=e
    top=re.sub(re.escape(b)+r".*?"+re.escape(e),lambda _:decoder,top,flags=re.S)
    require(b in top and begin in py,"cannot locate generated region")
    return {PY_ASM:py,JAVA:java,TOP:top}


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    group=parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--write",action="store_true")
    group.add_argument("--check",action="store_true")
    args=parser.parse_args()
    m=load_map()
    for path,content in renders(m).items():
        if args.write:
            path.write_text(content)
        elif path.read_text()!=content:
            raise SystemExit(f"Stale generated source: {path.relative_to(ROOT)}")
    print(f"PASS canonical word map: 32768 words, {len(m['registers'])} registers, {len(m['symbols'])} symbols")


if __name__=="__main__":
    main()
