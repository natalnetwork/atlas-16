"""Synthetic and mutation checks for conservative CDC inventory parsing."""
import tempfile,zipfile
from pathlib import Path
from review_atlas_afsm_cdc_inventory import report_tables,verify_warnings,classify,OLD,sha
def main():
    report="""; Input Port ; Comment ;
+----+
; GPIO_1_UART_RX ; No input delay ;
; KEY[0] ; Partially constrained ;
; HPS_USB_CLKOUT ; No input delay ;
; UNKNOWN ; No input delay ;
+----+
; Output Port ; Comment ;
+----+
; GPIO_1_UART_TX ; No output delay ;
+----+
; Target ; Clock ; Type ; Status ;
+----+
; CLOCK_50 ; sys_clk ; Base ; Constrained ;
; HPS_USB_CLKOUT ; ; Base ; Unconstrained ;
+----+
"""
    rows=report_tables(report+report)
    assert len(rows["input"])==4 and len(rows["clocks"])==1
    assert rows["input"][3]["category"]=="unclassified-review-required"
    assert classify("HPS_UNKNOWN")=="unclassified-review-required"
    assert classify("altera_reserved_unknown")=="unclassified-review-required"
    for corrupt in (report+report.replace("KEY[0]","KEY[1]"),report.replace("; Output Port ; Comment ;","; Other Port ; Comment ;"),report.replace("; UNKNOWN ; No input delay ;","; KEY[0] ; No input delay ;")):
        try:report_tables(corrupt)
        except ValueError:pass
        else:raise AssertionError(corrupt)
    with tempfile.TemporaryDirectory() as d:
        d=Path(d);kit=d/"kit.zip";p=d/"src.sv"
        source=b'// fixture\n(* async_reg = "true" *) logic [1:0] sync;\n'
        p.write_bytes(source)
        with zipfile.ZipFile(kit,"w") as z:z.writestr(OLD+"/rtl/src.sv",source)
        source_manifest=(sha(source)+"  rtl/src.sv\n").encode()
        qsys_manifest=(sha(source)+"  src.sv\n").encode()
        log='Warning (10335): Unrecognized synthesis attribute "async_reg" at rtl/src.sv(2) File: fixture\n'
        qlog=log.replace("rtl/src","qsys/src")
        assert len(verify_warnings(log+qlog,kit,source_manifest,qsys_manifest,d))==2
        for bad in (log.replace("(2)", "(1)"),log.replace("rtl/src","rtl/unknown"),log.replace("rtl/src","../src"),log+log):
            try:verify_warnings(bad,kit,source_manifest,qsys_manifest,d)
            except ValueError:pass
            else:raise AssertionError("incorrect warning accepted")
        p.write_bytes(b"changed")
        try:verify_warnings(qlog,kit,source_manifest,qsys_manifest,d)
        except ValueError:pass
        else:raise AssertionError("changed generated source accepted")
    print("PASS CDC inventory: known/unknown categories, setup/hold matching, 8 rejected mutations")
if __name__=="__main__":main()
