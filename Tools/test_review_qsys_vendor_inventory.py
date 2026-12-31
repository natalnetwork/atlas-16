"""Syntactic inventory only: no vendor Tcl execution or physical pin approval."""
import tempfile
from pathlib import Path
from review_full_file_qsys import qip_inventory
from prepare_file_admin_profile import MODULE
SCRIPTS=("pin_map","report_timing","pin_assignments","parameters","report_timing_core","timing")
def main():
    with tempfile.TemporaryDirectory() as d:
        root=Path(d);gen=root/MODULE/"synthesis";sub=gen/"submodules";sub.mkdir(parents=True)
        qip=gen/(MODULE+".qip")
        refs=[("MISC_FILE",MODULE+"_hps_0_hps.svd"),("SOURCE_FILE","submodules/hps_sdram_p0.ppf")]
        refs.extend(("TCL_FILE","submodules/hps_sdram_p0_"+x+".tcl") for x in SCRIPTS)
        for role,ref in refs:(gen/ref).write_text("# synthetic inventory file only\n")
        lines=[f'set_global_assignment -library "{MODULE}" -name {role} [file join $::quartus(qip_path) "{ref}"]' for role,ref in refs]
        lines.extend([f"set_instance_assignment -name HPS_LOCATION PIN_P19A0T -entity {MODULE}_hps_0 -to hps_io|border|hps_io_emac1_inst_TX_CLK[0]",
                      f"set_instance_assignment -name HPS_LOCATION HPSPERIPHERALEMAC_X77_Y39_N111 -entity {MODULE}_hps_0_hps_io_border -to emac1_inst",
                      f"set_instance_assignment -name hps_partition on -entity {MODULE}_hps_0_hps_io_border -library {MODULE}"])
        qip.write_text("\n".join(lines)+"\n")
        assert len(qip_inventory(root,gen,qip))==len(refs)
        tests=0
        def reject(change):
            nonlocal tests
            qip.write_text(change)
            try:qip_inventory(root,gen,qip)
            except (ValueError,OSError):tests+=1
            else:raise AssertionError(change)
            finally:qip.write_text("\n".join(lines)+"\n")
        s=qip.read_text()
        (sub/"arbitrary.tcl").write_text("# not allowed")
        reject(s.replace("hps_sdram_p0_pin_map.tcl","arbitrary.tcl"))
        reject(s.replace("PIN_P19A0T","PIN_P19A0T; exec bad"))
        reject(s.replace("hps_io|border|hps_io_emac1_inst_TX_CLK[0]","[exec bad]"))
        reject(s+lines[-2]+"\n")
        reject(s+lines[-1]+"\n")
        reject(s.replace("hps_partition on","hps_partition off"))
        reject(s.replace(f"-entity {MODULE}_hps_0 -to", "-entity other -to"))
        reject(s.replace("-name TCL_FILE","-name QIP_FILE",1))
        print("PASS vendor inventory lexical forms;",tests,"defects rejected")
if __name__=="__main__":main()
