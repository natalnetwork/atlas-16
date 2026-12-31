"""Synthetic report-only gates; no vendor result or physical acceptance."""
import hashlib,io,json,tarfile,tempfile,zipfile
from pathlib import Path
from package_atlas_afsm_fit import package
from review_atlas_afsm_fit_evidence import review,expected_pins
from package_atlas_afsm_timing import package as package_timing
from test_review_atlas_afsm_map_evidence import sample,make_evidence,make_kit,REV,TOP
from audit_hps_ddr_fit import CORNERS,CHECKS
def sha(x):return hashlib.sha256(x).hexdigest()
def make_tar(path,rows):
    with tarfile.open(path,"w:gz") as t:
        for name,data in rows.items():
            f=tarfile.TarInfo("./"+name);f.size=len(data);t.addfile(f,io.BytesIO(data))
def main():
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);mapkit=d/"map.zip";maptar=d/"map.tar.gz";kit=d/"fit.zip";ev=d/"fit.tar.gz"
        m=sample();make_kit(mapkit,m);make_evidence(maptar,m);package(maptar,mapkit,kit)
        with zipfile.ZipFile(kit) as z:gate=z.read("Atlas16-AFSM-Fit/map-gate.json")
        pins="".join(f"{n} : {ball} : {direction} : {io_std} : extra\n" for n,(ball,direction,io_std) in expected_pins().items()).encode()
        timing="".join(f"Type : {c} Model {k} '{clock}'\nSlack : 0.123\nTNS : 0.000\n" for c in CORNERS for k,clocks in (("Setup",("sys_clk","clk_25","hdmi_fwd")),("Hold",("sys_clk","clk_25","hdmi_fwd")),("Recovery",("sys_clk","clk_25")),("Removal",("sys_clk","clk_25")),("Minimum Pulse Width",("sys_clk","clk_25"))) for clock in clocks).encode()
        sta="; sys_clk ; Base ; 20.000 ; 50.000 MHz ;\n; clk_25 ; Generated ; 40.000 ; 25.000 MHz ;\n; hdmi_fwd ; Generated ; 40.000 ; 25.000 MHz ;\n"
        sta += "; Slow 1100mV -40C Model Fmax Summary ;\n; 41.54 MHz ; 41.54 MHz ; sys_clk ; ;\n; Unconstrained Paths Summary ;\n; Unconstrained Clocks ; 3 ; 3 ;\n"
        hps="Core: hps_sdram_p0 - Instance: hps_sys|hps_0|hps_io|border|hps_sdram_inst\nPath,Setup Margin,Hold Margin\n"+"".join(f"{k} ({c} Model),0.234,0.345\n" for c in CORNERS for k in CHECKS)
        summary=f"Fitter Status : Successful - fixture\nQuartus Prime Version : 25.1std.0 fixture\nRevision Name : {REV}\nTop-level Entity Name : {TOP}\nFamily : Cyclone V\nDevice : 5CSEBA6U23I7\nTiming Models : Final\nLogic utilization (in ALMs) : 14,500 / 41,910 ( 35 % )\nTotal registers : 19278\nTotal pins : 172 / 288 ( 60 % )\nTotal block memory bits : 1,924,128 / 5,703,680 ( 34 % )\nTotal DSP Blocks : 2 / 112 ( 2 % )\nTotal RAM Blocks : 265 / 553 ( 48 % )\n"
        rows={k:m[k] for k in ("SOURCE-SHA256SUMS","QSYS-SHA256SUMS",REV+".map.summary")}
        rows.update({"map-gate.json":gate,"fit.log":b"Info: Quartus Prime Fitter was successful. 0 errors, 3 warnings\n","fit.exit-code":b"0\n","sta.log":b"Info: Quartus Prime Timing Analyzer was successful. 0 errors, 1 warning\n","sta.exit-code":b"0\n",REV+".fit.summary":summary.encode(),REV+".fit.rpt":b"Fitter report fixture\n",REV+".sta.summary":timing,REV+".sta.rpt":sta.encode(),REV+".pin":pins,"hps_sdram_p0_summary.csv":hps.encode()})
        make_tar(ev,rows);result=review(ev,kit)
        assert result["fit_success"] and result["timing_reports_available"] and result["pin_matches"]==172 and result["resource_use"]["logic_alms"]=={"used":14500,"total":41910}
        assert result["reported_timing_nonnegative"] and not result["physical_access_allowed"]
        assert result["resource_use"]["ram_blocks"]=={"used":265,"total":553}
        assert result["same_clock_fmax_MHz"]=={"Slow 1100mV -40C/sys_clk":41.54}
        assert result["unconstrained_summary"]=={"Unconstrained Clocks":{"setup":3,"hold":3}}
        reserved=b"altera_reserved_tck : AB5 : input : 3.3-V LVTTL : extra\n"
        make_tar(ev,dict(rows,**{REV+".pin":pins+reserved}))
        assert review(ev,kit)["pins_match"]
        make_tar(ev,dict(rows,**{REV+".pin":pins+reserved.replace(b"AB5",b"AB6")}))
        assert not review(ev,kit)["pins_match"]
        make_tar(ev,rows)
        tkit=d/"timing.zip";package_timing(ev,kit,tkit)
        with zipfile.ZipFile(tkit) as z:
            assert z.testzip() is None
            g=json.loads(z.read("Atlas16-AFSM-Timing/map-gate.json"))
            for n in (REV+".fit.rpt",REV+".sta.rpt",REV+".pin"):
                assert g["local_evidence_sha256"]["output_files_AFSM_MAP/"+n]==sha(rows[n])
            tcl=z.read("Atlas16-AFSM-Timing/paths.tcl").decode()
            assert "create_timing_netlist -model slow -voltage 1100 -temperature -40" in tcl
            assert "report_timing -setup -from_clock sys_clk -to_clock sys_clk" in tcl
            assert "quartus_fit" not in z.read("Atlas16-AFSM-Timing/timing.sh").decode()

        # TimeQuest success exit alone does not mean timing passed.
        bad=dict(rows,**{REV+".sta.summary":timing.replace(b"Slack : 0.123",b"Slack : -0.123",1)})
        make_tar(ev,bad);got=review(ev,kit)
        assert got["fit_success"] and not got["reported_timing_nonnegative"] and got["negative_timing_count"]==1
        # Fitter failure cannot be turned into STA success.
        fail={k:v for k,v in rows.items() if not (k.startswith(REV+".sta") or k.endswith(".pin") or k.startswith("hps_"))}
        fail["fit.exit-code"]=b"3\n";fail["sta.exit-code"]=b"not-run\n";fail["fit.log"]=b"Error: Quartus Prime Fitter was unsuccessful. 1 error, 2 warnings\n";fail["sta.log"]=b"TimeQuest not run because Fitter failed.\n"
        fail[REV+".fit.summary"]=summary.replace("Successful","Failed").encode()
        make_tar(ev,fail);assert not review(ev,kit)["fit_success"]
        count=0
        def reject(change):
            nonlocal count
            make_tar(ev,change)
            try:review(ev,kit)
            except (ValueError,OSError,tarfile.TarError):count+=1
            else:raise AssertionError("incorrectly accepted")
        reject(dict(rows,**{"SOURCE-SHA256SUMS":b"mismatch"}))
        reject(dict(rows,**{"map-gate.json":b"wrong"}))
        reject(dict(rows,**{"fit.exit-code":b"3\n"}))
        reject(dict(rows,**{"fit.log":fail["fit.log"]}))
        reject(dict(rows,**{"sta.log":b"Error: Quartus Prime Timing Analyzer was unsuccessful. 1 error, 0 warnings\n"}))
        reject(dict(rows,**{REV+".fit.summary":summary.replace("5CSEBA6U23I7","5CSEBA5U23I7").encode()}))
        reject(dict(rows,**{"../danger":b"trap"}))
        # Admission is read-only: incomplete timing or bad pins remain visibly blocked.
        missing=dict(rows);missing.pop(REV+".pin");make_tar(ev,missing);assert not review(ev,kit)["pins_match"]
        wrong=dict(rows,**{REV+".pin":pins.replace(b"V11",b"X99",1)});make_tar(ev,wrong);assert not review(ev,kit)["pins_match"]
        incomplete=dict(rows,**{REV+".sta.summary":timing.split(b"Type :",2)[1]});make_tar(ev,incomplete);assert not review(ev,kit)["timing_complete"]
        print("PASS synthetic fit/negative timing/failure, pin and corner gaps;",count,"malformed evidence cases rejected")
if __name__=="__main__":main()
