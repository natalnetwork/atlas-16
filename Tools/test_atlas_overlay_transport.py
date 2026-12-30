#!/usr/bin/env python3
"""Typed overlay protocol on real RTL memory, independent SHA-256 pin oracle."""
import argparse,hashlib,json,re,struct,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
FIELDS=("checks","responses","verified_words","held_cycles","running_cycles")
def check_budget(profile,stdout):
    budget=json.loads((ROOT/"Spec/atlas_overlay_transport_cycle_budget_v1.json").read_text())
    assert budget["format"]=="ATLAS-OVERLAY-RTL-BUDGET-1"
    expected=budget["profiles"][str(profile)]
    assert expected["capability"]==("ATO1" if profile==4 else "ATO2")
    match=re.findall(r"PASS typed overlay transport: (\d+) checks, (\d+) completed responses, (\d+) verified words, (\d+) held/(\d+) run cycles",stdout)
    assert len(match)==1,"one complete simulator result required"
    actual=dict(zip(FIELDS,map(int,match[0])))
    assert actual=={f:expected[f] for f in FIELDS},(profile,actual,expected)
    print(f"PASS {expected['capability']} exact versioned RTL cycle budget")
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("--verilator",type=Path,required=True);a.add_argument("--profile",type=int,choices=(4,8),default=4);opt=a.parse_args()
    with tempfile.TemporaryDirectory() as d:
        p=Path(d);fix=p/"digests.hex"
        digests=[]
        for count in range(1,opt.profile+1):
            n=24576+8192*count
            data=struct.pack(f"<{n}H",*((i*73^(count*0x1245)^(i>>3))&65535 for i in range(n)))
            digests.append(hashlib.sha256(data).hexdigest())
        fix.write_text("\n".join(digests)+"\n")
        hw=ROOT/"Hardware"
        subprocess.run([str(opt.verilator.resolve()),"--binary","--timing","-Wno-fatal","--top-module","tb_atlas_overlay_transport",f"-GMAX_PAGES={opt.profile}","--Mdir",str(p/"obj"),"-j","2","-y",str(hw),str(hw/"tb_atlas_overlay_transport.sv")],check=True,timeout=240)
        result=subprocess.run([str(p/"obj/Vtb_atlas_overlay_transport"),f"+fixture={fix}"],
                              stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,timeout=240 if opt.profile==8 else 90)
        print(result.stdout,end="")
        result.check_returncode()
        check_budget(opt.profile,result.stdout)
if __name__=="__main__":main()
