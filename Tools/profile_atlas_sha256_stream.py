#!/usr/bin/env python3
"""Cyclone-V primitive estimates and 4-state zero-delay mapped verification.

No ALM packing, actual Quartus fit, clock qualification or board action.
The distributed Yosys 0.52 M10K model requires two indexed-select syntax
normalizations and a 40-bit-mode enable fix matching its own techmap.
A separate no-BRAM map avoids the model entirely.
"""
import argparse,collections,hashlib,json,os,re,shutil,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SIZES=(0,1,55,56,63,64,65,127,128,129,512)
def run(argv,**kw):
    p=subprocess.run([str(x) for x in argv],capture_output=True,text=True,timeout=kw.pop("timeout",240),**kw)
    if p.returncode:raise RuntimeError(p.stdout[-3000:]+p.stderr[-3000:])
    return p.stdout
def map_rtl(yosys, env, target, out, no_bram, cwd=ROOT):
    bram=" -nobram -nolutram" if no_bram else ""
    commands=("read_verilog -sv Hardware/atlas_sha256_block.sv Hardware/atlas_sha256_stream.sv;"
              f" synth_intel_alm -family cyclonev -top {target} -noiopad -noclkbuf{bram};"
              f" check -assert; stat; write_verilog -noattr {out}.v; write_json {out}.json")
    run([yosys,"-Q","-T","-p",commands],cwd=cwd,env=env)
    cells=json.loads(out.with_suffix(".json").read_text())["modules"][target]["cells"]
    c=collections.Counter(cell["type"] for cell in cells.values() if cell["type"]!="$scopeinfo")
    assert set(c)<=set(["MISTRAL_ALUT2","MISTRAL_ALUT3","MISTRAL_ALUT4","MISTRAL_ALUT5","MISTRAL_ALUT6","MISTRAL_ALUT_ARITH","MISTRAL_FF","MISTRAL_NOT","MISTRAL_M10K"])
    return {"cells":dict(sorted(c.items())),"alut_primitives":sum(v for k,v in c.items() if k.startswith("MISTRAL_ALUT")),"flip_flops":c["MISTRAL_FF"],"m10k":c["MISTRAL_M10K"]}
def sim(iv,work,sources,fixture):
    out=work/"sim.vvp"
    run([iv/"bin/iverilog","-B",iv/"lib/x86_64-linux-gnu/ivl","-g2012","-DATLAS_MAPPED","-s","tb_atlas_sha256_stream","-o",out,ROOT/"Hardware/tb_atlas_sha256_stream.sv",*sources])
    text=run([iv/"bin/vvp",out,f"+fixture={fixture}"],timeout=240)
    m=re.search(r"PASS SHA stream: (\d+) messages, (\d+) checks, 4096B=(\d+) clocks, 4MiB=(\d+) clocks, total=(\d+)",text)
    assert m and int(m[1])==len(SIZES)
    return dict(zip(("messages","checks","cycles_4096","cycles_4mib","total_clocks"),map(int,m.groups())))
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--yosys-root",type=Path,required=True)
    p.add_argument("--iverilog-root",type=Path,required=True)
    p.add_argument("--report",type=Path,required=True)
    a=p.parse_args()
    tool=a.yosys_root.resolve();iv=a.iverilog_root.resolve();y=tool/"bin/yosys"
    env={**os.environ,"PATH":str(tool/"bin")+os.pathsep+os.environ.get("PATH","")}
    version=run([y,"-V"],env=env).strip()
    assert version.startswith("Yosys 0.52 "),version
    lib=tool/"share/yosys/intel_alm/common";hw=ROOT/"Hardware"
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);fixture=d/"vectors"
        fixture.write_text("".join(f"{n} 83 0 {hashlib.sha256(bytes(((i*73)^(i>>3)^(i>>11)^(i>>19)^83)&255 for i in range(n))).hexdigest()}\n" for n in SIZES))
        expected=sim(iv,d,[hw/"atlas_sha256_block.sv",hw/"atlas_sha256_stream.sv"],fixture)
        report={"schema":"atlas-sha256-stream-mapped-v1","scope":"isolated Yosys Cyclone-V mapped primitive counts and zero-delay Icarus; no ALM packing, fit or timing",
                "yosys":version,"source_sha256":hashlib.sha256((hw/"atlas_sha256_stream.sv").read_bytes()).hexdigest(),
                "compressor_sha256":hashlib.sha256((hw/"atlas_sha256_block.sv").read_bytes()).hexdigest(),
                "sizes":SIZES,"reference_4state":expected,"profiles":[]}
        report["existing_compressor_only"]=map_rtl(y,env,"atlas_sha256_block",d/"block",False)
        baseline=d/"indexed";(baseline/"Hardware").mkdir(parents=True)
        for name in ("atlas_sha256_stream.sv","atlas_sha256_block.sv"):
            shutil.copyfile(hw/name,baseline/"Hardware"/name)
        run(["patch","-p0","--batch","--forward","-i",ROOT/"Spec/atlas_sha256_stream_indexed_baseline.patch"],cwd=baseline)
        row=map_rtl(y,env,"atlas_sha256_stream",d/"indexed_map",False,cwd=baseline)
        row["source_sha256"]=hashlib.sha256((baseline/"Hardware/atlas_sha256_stream.sv").read_bytes()).hexdigest()
        row["external_checks"]=sim(iv,d,[baseline/"Hardware/atlas_sha256_block.sv",baseline/"Hardware/atlas_sha256_stream.sv"],fixture)
        assert row["external_checks"]==expected,row
        report["indexed_baseline"]=row
        mem=(lib/"mem_sim.v").read_text()
        techmap=(lib/"bram_m10k_map.v").read_text()
        assert "if (CFG_DBITS == 40)\n    assign a1en = A1EN;" in techmap
        for port in ("A1ADDR","B1ADDR"):
            old=f"[({port} + 1) * CFG_DBITS - 1 : {port} * CFG_DBITS]"
            assert mem.count(old)==1
            mem=mem.replace(old,f"[{port} * CFG_DBITS +: CFG_DBITS]")
        assert mem.count("if (!A1EN)")==1
        compat=d/"mem_sim_iverilog.v"
        compat.write_text(mem.replace("if (!A1EN)","if ((CFG_DBITS == 40) ? A1EN : !A1EN)"))
        report["model_compatibility"]="Two dynamic range expressions normalized to indexed selects. Write-enable at CFG_DBITS=40 made active high to match bundled bram_m10k_map.v; unmodified condition caused first empty-message digest failure. Model correction only in temporary test copy."
        for no_bram in (False,True):
            out=d/("no_bram" if no_bram else "normal")
            row=map_rtl(y,env,"atlas_sha256_stream",out,no_bram)
            row["no_bram"]=no_bram
            libs=[lib/"alm_sim.v",lib/"dff_sim.v",lib/"misc_sim.v"]
            if not no_bram:libs.append(compat)
            else:assert row["m10k"]==0
            row["external_checks"]=sim(iv,d,[out.with_suffix(".v"),*libs],fixture)
            assert row["external_checks"]==expected,row
            report["profiles"].append(row)
            print("PASS mapped",row,flush=True)
        a.report.write_text(json.dumps(report,indent=2)+"\n")
if __name__=="__main__":
    main()
