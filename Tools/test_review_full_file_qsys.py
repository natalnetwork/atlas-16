"""Synthetic full source/QIP/metadata/top-HDL review, not vendor evidence."""
import hashlib
from pathlib import Path
import shutil
import tempfile
from prepare_file_qsys import derive,MODULE
from test_review_file_qsys import fixture
from review_full_file_qsys import review

def make(root,other):
    meta,hdl=fixture(other);derive(root)
    gen=root/MODULE/"synthesis";sub=gen/"submodules";sub.mkdir(parents=True)
    metadata=root/(MODULE+".sopcinfo");top=gen/(MODULE+".v")
    shutil.copyfile(meta,metadata);shutil.copyfile(hdl,top)
    refs=[f'set_global_assignment -entity "{MODULE}" -library "{MODULE}" -name IP_TOOL_NAME "Qsys"',
          f'set_global_assignment -library "{MODULE}" -name SOPCINFO_FILE [file join $::quartus(qip_path) "../../{MODULE}.sopcinfo"]',
          f'set_global_assignment -library "{MODULE}" -name MISC_FILE [file join $::quartus(qip_path) "../../{MODULE}.qsys"]',
          f'set_global_assignment -name VERILOG_FILE [file join $::quartus(qip_path) "{MODULE}.v"]']
    for src in sorted((root/"ip").rglob("*.sv")):
        shutil.copyfile(src,sub/src.name)
        refs.append(f'set_global_assignment -name SYSTEMVERILOG_FILE [file join $::quartus(qip_path) "submodules/{src.name}"]')
    (sub/"fabric.v").write_text("module vendor_fixture(); endmodule\n")
    refs.append('set_global_assignment -name VERILOG_FILE [file join $::quartus(qip_path) "submodules/fabric.v"]')
    (sub/"fixture.sdc").write_text("# Not executed; independent timing review required\n")
    refs.append('set_global_assignment -name SDC_FILE [file join $::quartus(qip_path) "submodules/fixture.sdc"]')
    (sub/"fixture.pre.c").write_text("/* fixture */\n")
    refs.append('set_instance_assignment -name HPS_ISW_FILE [file join $::quartus(qip_path) "submodules/fixture.pre.c"]')
    refs.append('set_global_assignment -name MISC_FILE [file join $::quartus(qip_path) "submodules/fixture.pre.c"]')
    qip=gen/(MODULE+".qip");qip.write_text("\n".join(refs)+"\n")
    return metadata,top,qip,sub
def main():
    with tempfile.TemporaryDirectory() as td:
        root=Path(td)/"candidate";meta,top,qip,sub=make(root,Path(td)/"synthetic")
        good=review(root)
        assert not good["physical_access_allowed"] and not good["authority_proven"]
        assert good["status"]=="full_file_generated_inventory_review_only"
        assert len(good["custom_source_sha256"])==7
        assert good["reviewed_qip_sha256"]==hashlib.sha256(qip.read_bytes()).hexdigest()
        assert good["generated_constraints_review_required"] and not good["generated_axi_completion_proven"]
        cases=0
        def reject(label):
            nonlocal cases
            try:review(root)
            except (ValueError,OSError) as exc:assert str(exc),label;cases+=1
            else:raise AssertionError(label)
        def mutate(path,fn,label):
            old=path.read_bytes();path.write_bytes(fn(old));reject(label);path.write_bytes(old)
        qsrc=root/(MODULE+".qsys")
        mutate(qsrc,lambda b:b+b"<!-- tampered -->","source Qsys")
        csrc=next((root/"ip").rglob("atlas_file_hps_windows.sv"))
        old=csrc.read_bytes();generated=sub/csrc.name;genold=generated.read_bytes()
        csrc.write_bytes(old+b"// tampered\n");generated.write_bytes(csrc.read_bytes());reject("matching altered source/generated");csrc.write_bytes(old);generated.write_bytes(genold)
        mutate(generated,lambda b:b+b"// stale\n","stale generated custom source")
        extra=root/"ip"/"unexpected.v";extra.write_text("module unknown; endmodule\n");reject("extra IP source");extra.unlink()
        mutate(top,lambda b:b.replace(b".d_avs_readdata(overlay_device_readdata)",b".d_avs_readdata(32'b0)",1),"overlay HDL not independently rechecked")
        mutate(top,lambda b:b.replace(b"output wire [7:0] file_afsb_address",b"output wire [6:0] file_afsb_address",1),"file HDL not rechecked")
        mutate(meta,lambda b:b.replace(b'kind="atlas_hps_ddr_guard"',b'kind="unprotected_guard"',1),"DDR metadata not rechecked")
        mutate(qip,lambda b:b.replace(b"submodules/atlas_file_hps_windows.sv",b"submodules/fabric.v",1),"custom source omitted")
        mutate(qip,lambda b:b.replace(b"submodules/atlas_file_hps_windows.sv",b"submodules/../submodules/atlas_file_hps_windows.sv",1),"noncanonical source alias")
        mutate(qip,lambda b:b+b'set_global_assignment -name SYSTEMVERILOG_FILE [file join $::quartus(qip_path) "submodules/atlas_file_hps_windows.sv"]\n',"duplicate custom source")
        mutate(qip,lambda b:b.replace(b"submodules/fabric.v",b"submodules/missing.v",1),"missing reference")
        mutate(qip,lambda b:b.replace(b"submodules/fabric.v",b"../../../../outside.v",1),"escaping reference")
        mutate(qip,lambda b:b+b"exec arbitrary-command\n","unknown Tcl command")
        mutate(qip,lambda b:b+b'set_global_assignment -name IP_TOOL_NAME "[exec arbitrary-command]"\n',"Tcl substitution")
        mutate(qip,lambda b:b+b'set_global_assignment -name IP_TOOL_NAME "Qsys"; exec arbitrary-command\n',"Tcl second command")
        mutate(qip,lambda b:b+b'set_global_assignment -name IP_TOOL_NAME "Qsys" \\\nexec arbitrary-command\n',"Tcl continuation")
        mutate(qip,lambda b:b+b'set_global_assignment -name QIP_FILE [file join $::quartus(qip_path) "submodules/fixture.qip"]\n',"nested unreviewed QIP")
        mutate(qip,lambda b:b.replace(b"-name SYSTEMVERILOG_FILE [file join $::quartus(qip_path) \"submodules/atlas_file_hps_windows.sv",b"-name MISC_FILE [file join $::quartus(qip_path) \"submodules/atlas_file_hps_windows.sv",1),"wrong assignment role")
        mutate(sub/"fabric.v",lambda b:b+b"\nmodule atlas_file_hps_windows(); endmodule\n","shadowed custom module")
        link=sub/"link.v";link.symlink_to(sub/"fabric.v");reject("generated symlink");link.unlink()
        mutate(qip,lambda b:b+b'set_global_assignment -name MISC_FILE [file join $::quartus(qip_path) "submodules/fixture.pre.c"]\n',"extra pre-source reference")
        assert review(root)==good
        print(f"PASS full synthetic QIP/source/DDR/ATB1/file review, {cases} independent defects rejected")
if __name__=="__main__":main()
