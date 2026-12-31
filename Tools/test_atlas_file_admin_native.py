"""Actual full-system top, AFSM and actual overlay host/device CDC.
Host bus stimuli are fixtures; no real board or Qsys generation.
"""
import argparse,hashlib,json,os,re,struct,subprocess,tempfile
from pathlib import Path
from test_atlas_atx3_file_status import builds
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("--font",required=True,type=Path)
    p.add_argument("--verilator",required=True,type=Path);p.add_argument("--report",type=Path);p.add_argument("--direct",action="store_true");p.add_argument("--case",choices=("pinned","different_consistent"));a=p.parse_args()
    raw,_,_=builds(a.font)
    pin=json.loads((ROOT/"Spec/atlas_file_native_scope_profile_v1.json").read_text())["rom_sha"]
    assert hashlib.sha256(raw).hexdigest()==pin and len(raw)==90112*2
    wrong=bytearray(raw);wrong[0]^=1
    hw=ROOT/"Hardware";top="tb_atlas_file_admin_native"
    with tempfile.TemporaryDirectory() as td:
        d=Path(td)
        cmd=[str(a.verilator.resolve()),"--binary","--timing","-Wno-fatal","--top-module",top,"--Mdir",str(d/"obj"),"-j","4",
             "-I"+str(hw),"-y",str(hw),"-y",str(hw/"experimental"),str(hw/(top+".sv")),str(hw/"atlas16_top.sv"),
             str(hw/"atlas_file_guest_mmio.sv")]
        log=d/"compile.log"
        with log.open("w") as f:
            q=subprocess.run(cmd,stdout=f,stderr=subprocess.STDOUT,timeout=300)
        if q.returncode:raise RuntimeError(log.read_text()[-16000:])
        print("PASS Verilator full atlas16_top with actual board services elaboration",flush=True)
        results={}
        for name,data in (("pinned",raw),("different_consistent",bytes(wrong))):
            if a.case and a.case!=name:continue
            sha=hashlib.sha256(data).hexdigest();image=d/(name+".hex")
            image.write_text("".join(f"{w:04x}\n" for w in struct.unpack("<90112H",data)))
            out=subprocess.run([str(d/"obj"/("V"+top)),f"+rom={image}",f"+digest={sha}",*(["+wrong"] if name!="pinned" else []),*(["+direct"] if a.direct else [])],
                capture_output=True,text=True,timeout=600)
            if out.returncode:raise RuntimeError(out.stdout+out.stderr)
            print(out.stdout.strip(),flush=True)
            m=re.search(r"PASS admin native wrong=(\d+) typed=(\d+) checks=(\d+) retires=(\d+) direct=(\d+)",out.stdout);assert m
            wrongflag,typed,checks,retires,direct=map(int,m.groups());assert bool(direct)==a.direct
            assert typed==180228 and bool(wrongflag)==(name!="pinned") and (retires>0 if name=="pinned" else retires==0)
            results[name]={"rom_sha256":sha,"typed_transactions":typed,"checks":checks,"retired_instructions":retires}
        report={"cases":results,"actual_top":True,"host_bus_fixture":True,"actual_afsm":True,"actual_atb_cdc_lease":True,"atb_payload_through_cdc":not a.direct,"physical_board":False,"actual_qsys_generated":False}
        if a.report:a.report.write_text(json.dumps(report,indent=2)+"\n")
        print("PASS requested actual native AFSM cases; only pinned image runs")
if __name__=="__main__":main()
