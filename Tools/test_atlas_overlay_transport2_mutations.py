"""ATO2 negative controls: actual store/SHA and compiling transport variants."""
import argparse, hashlib, struct, subprocess, tempfile
from pathlib import Path

ROOT=Path(__file__).resolve().parents[1]
MUTATIONS=(
    ("capability_alias","MAX_PAGES==8?32'h41544f32:32'd0","MAX_PAGES==8?32'h41544f31:32'd0"),
    ("page_count_truncated","target_words<=ADDR_WIDTH'(24576)+{req_pages,13'b0};",
     "target_words<=ADDR_WIDTH'(24576)+{req_pages[2:0],13'b0};"),
    ("address_latch_truncated","address_latched<=req_address;word_latched<=req_word;",
     "address_latched<=ADDR_WIDTH'(req_address[15:0]);word_latched<=req_word;"),
    ("sha_length_truncated","{8'h80,440'b0,{(60-ADDR_WIDTH){1'b0}},target_words,4'b0}",
     "{8'h80,440'b0,44'b0,target_words[15:0],4'b0}"),
    ("sha_mismatch_ignored","sha_out==expected_digest&&verified_words==target_words",
     "verified_words==target_words"),
    ("run_release_before_ack","release_pending<=1;respond(OK,current_epoch,req_sequence,0);",
     "hold_reg<=0;release_pending<=1;respond(OK,current_epoch,req_sequence,0);"),
    ("lease_loss_loses_to_ack","end else if(!lease_valid)begin",
     "end else if(!lease_valid&&!rsp_ready)begin"),
)

def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--verilator",type=Path,required=True)
    opt=parser.parse_args()
    hw=ROOT/"Hardware"
    source=(hw/"atlas_overlay_transport.sv").read_text()
    with tempfile.TemporaryDirectory() as d:
        p=Path(d);fixture=p/"digests.hex"
        digests=[]
        for count in range(1,9):
            n=24576+8192*count
            data=struct.pack(f"<{n}H",*((i*73^(count*0x1245)^(i>>3))&65535 for i in range(n)))
            digests.append(hashlib.sha256(data).hexdigest())
        fixture.write_text("\n".join(digests)+"\n")
        for label,old,new in MUTATIONS:
            assert source.count(old)==1,label
            mutant=p/"atlas_overlay_transport.sv";mutant.write_text(source.replace(old,new))
            build=p/label
            # Explicit source takes precedence over library autoload.
            proc=subprocess.run([str(opt.verilator.resolve()),"--binary","--timing","-Wno-fatal",
                "--top-module","tb_atlas_overlay_transport","-GMAX_PAGES=8","--Mdir",str(build),
                "-j","2","-y",str(hw),str(mutant),str(hw/"tb_atlas_overlay_transport.sv")],
                capture_output=True,text=True,timeout=240)
            assert proc.returncode==0,(label,proc.stderr[-5000:])
            run=subprocess.run([str(build/"Vtb_atlas_overlay_transport"),f"+fixture={fixture}"],
                               capture_output=True,text=True,timeout=240)
            assert run.returncode!=0 and ("Assertion failed" in run.stdout or "Assertion failed" in run.stderr),(
                label,run.stdout[-3000:],run.stderr[-3000:])
            print("PASS rejected",label,(run.stdout or run.stderr).splitlines()[0],flush=True)
    print(f"PASS {len(MUTATIONS)} ATO2 compiling variants rejected")
if __name__=="__main__":main()
