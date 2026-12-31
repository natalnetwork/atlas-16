"""Source-only Stage-A derived separate AFSB/AFGE LW windows.
No Platform Designer invocation, physical addresses, or device access.
"""
from pathlib import Path
import tempfile
import json
import xml.etree.ElementTree as ET
from prepare_overlay_qsys import derive as overlay, MODULE as OLD
from prepare_file_qsys import derive, MODULE, INSTANCE, COMPONENT, AFSB, AFGE, SPAN_AFSB, SPAN_AFGE

def main():
    with tempfile.TemporaryDirectory() as td:
        root=Path(td);base=root/"base";new=root/"new"
        overlay(base);derive(new)
        assert (AFSB,AFGE,SPAN_AFSB,SPAN_AFGE)==(0x40400,0x40800,1024,128)
        a=ET.parse(base/(OLD+".qsys")).getroot();b=ET.parse(new/(MODULE+".qsys")).getroot()
        keep=lambda tag,key:{x.get(key):ET.tostring(x) for x in a.findall(tag)}
        for key,x in keep("module","name").items():assert ET.tostring(b.find(f"module[@name='{key}']"))==x
        for key,x in keep("interface","name").items():assert ET.tostring(b.find(f"interface[@name='{key}']"))==x
        before={ET.tostring(x) for x in a.findall("connection")};after={ET.tostring(x) for x in b.findall("connection")}
        assert before<=after
        extra=[x for x in b.findall("connection") if ET.tostring(x) not in before]
        endpoints={(x.get("start"),x.get("end"),x.get("kind")) for x in extra}
        assert endpoints=={("hps_0.h2f_lw_axi_master",INSTANCE+".afsb","avalon"),
            ("hps_0.h2f_lw_axi_master",INSTANCE+".afge","avalon"),
            ("clk_0.clk",INSTANCE+".clock_sink","clock"),
            ("clk_0.clk_reset",INSTANCE+".reset_sink","reset"),
            ("hps_0.h2f_reset",INSTANCE+".reset_sink","reset")}
        for x in extra:
            if x.get("kind")=="avalon":
                expected=AFSB if x.get("end").endswith(".afsb") else AFGE
                assert int(x.find("parameter[@name='baseAddress']").get("value"),0)==expected
        assert AFSB%SPAN_AFSB==0 and AFGE%SPAN_AFGE==0 and AFSB+SPAN_AFSB<=AFGE
        assert {x.get("name") for x in b.findall("interface")}-{x.get("name") for x in a.findall("interface")}=={"file_afsb","file_afge"}
        component=new/"ip"/COMPONENT
        tcl=(component/(COMPONENT+"_hw.tcl")).read_text()
        # Explicit independent address widths and byteenable/read/write flow.
        for bus,width in (("afsb",8),("afge",5)):
            for role,n,di in (("address",width,"Input"),("read",1,"Input"),("write",1,"Input"),
                ("byteenable",4,"Input"),("writedata",32,"Input"),("readdata",32,"Output"),("waitrequest",1,"Output")):
                assert f"add_interface_port {bus} h_{bus}_{role} {role} {di} {n}" in tcl
                assert f"add_interface_port {bus}_link d_{bus}_{role} {role} "+("Output" if di=="Input" else "Input")+f" {n}" in tcl
            assert f"set_interface_property {bus} addressUnits WORDS" in tcl
            assert f"set_interface_property {bus} maximumPendingReadTransactions 0" in tcl
            assert f"set_interface_property {bus} maximumPendingWriteTransactions 0" in tcl
        m=json.loads((new/(MODULE+"_source.json")).read_text())
        assert not m["physical_access_allowed"] and m["generated_review_required"]
        assert m["windows"]=={"AFSB":{"offset_bytes":AFSB,"span_bytes":SPAN_AFSB,"address_units":"WORDS"},
                             "AFGE":{"offset_bytes":AFGE,"span_bytes":SPAN_AFGE,"address_units":"WORDS"}}
        assert "rom_trusted" not in tcl.lower() and "owner_id" not in tcl.lower()
        try:derive(new);raise AssertionError("existing destination overwritten")
        except FileExistsError:pass
        print("PASS separate relative AFSB/AFGE Qsys source, prior topology unchanged, no authority export")
if __name__=="__main__":main()
