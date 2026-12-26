#!/usr/bin/env python3
"""Synthetic metadata/port fixtures; not generated Platform Designer proof."""
from pathlib import Path
import tempfile
import xml.etree.ElementTree as ET
import json
from verify_extended_hps import verify

ROOT=Path(__file__).resolve().parents[1]
BASE=ROOT/"Hardware/stage_a/hack_hps_sys.sopcinfo"
checks=0

def check(ok):
    global checks
    checks+=1
    assert ok

def reject(metadata,verilog):
    try:
        verify(metadata,verilog)
    except ValueError:
        check(True)
    else:
        raise AssertionError("invalid derived metadata accepted")

def main():
    with tempfile.TemporaryDirectory(prefix="atlas-hps-map-test-") as dirname:
        folder=Path(dirname)
        metadata=folder/"atlas_extended_hps.sopcinfo"
        verilog=folder/"atlas_extended_hps.v"
        orig=ET.parse(BASE)
        orig.getroot().set("name","atlas_extended_hps")
        for module in orig.findall(".//module"):
            if module.get("name")=="rom_loader":
                module.set("name","extended_mailbox")
                module.set("kind","atlas_hps_avalon_agent")
                module.set("path","extended_mailbox")
        # Reuse actual Stage A schema for an explicitly synthetic derivative.
        for block in orig.findall(".//memoryBlock"):
            if block.findtext("name")=="rom_loader.slave":
                block.find("name").text="extended_mailbox.slave"
                base=int(block.findtext("baseAddress"),0)
                block.find("baseAddress").text=str(base+0x1000)
                block.find("span").text="128"
        orig.write(metadata,encoding="utf-8")
        source="""module atlas_extended_hps (
        input wire clk_clk, input wire reset_reset_n,
        output wire [4:0] mailbox_ctrl_mailbox_addr,
        output wire [31:0] mailbox_ctrl_mailbox_wdata,
        output wire mailbox_ctrl_mailbox_read,
        output wire mailbox_ctrl_mailbox_write,
        input wire [31:0] mailbox_ctrl_mailbox_rdata,
        output wire mailbox_ctrl_protocol_fault
        );
        endmodule
        """
        verilog.write_text(source)
        result=verify(metadata,verilog)
        check(result["physical_access_allowed"] is False)
        check(result["candidate_physical_base"]=="0xFF209000")
        check(result["span_bytes"]==128)
        good=metadata.read_bytes()
        verilog.write_text(source.replace("[31:0] mailbox_ctrl_mailbox_rdata","[15:0] mailbox_ctrl_mailbox_rdata"))
        reject(metadata,verilog)
        verilog.write_text(source.replace("output wire mailbox_ctrl_mailbox_write","input wire mailbox_ctrl_mailbox_write"))
        reject(metadata,verilog)
        verilog.write_text(source)
        for field,bad in (("span","64"),("baseAddress","0x8000"),("name","rom_loader.slave")):
            tree=ET.fromstring(good)
            first=next(m for m in tree.findall(".//memoryBlock") if m.findtext("name")=="extended_mailbox.slave")
            first.find(field).text=bad
            metadata.write_bytes(ET.tostring(tree))
            reject(metadata,verilog)
        tree=ET.fromstring(good)
        # A colliding endpoint, not the interconnect container, invalidates the map.
        old=next(m for m in tree.findall(".//module[@name='hps_0']/interface[@name='h2f_lw_axi_master']/memoryBlock") if m.findtext("name")=="sysid_qsys.control_slave")
        old.find("baseAddress").text="0x9000"
        metadata.write_bytes(ET.tostring(tree))
        reject(metadata,verilog)
        metadata.write_bytes(good)
        tree=ET.fromstring(good)
        for m in tree.findall(".//memoryBlock"):
            if m.findtext("name")=="extended_mailbox.slave":
                m.find("baseAddress").text="0x9000"
        metadata.write_bytes(ET.tostring(tree))
        reject(metadata,verilog)
    print(f"PASS extended generated metadata guard {checks} checks (synthetic fixtures only)")

if __name__=="__main__":
    main()
