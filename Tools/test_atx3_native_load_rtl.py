"""Cross-check the ATX3 load oracle fixtures on the actual CPU RTL."""
from pathlib import Path
import shutil,struct,subprocess,tempfile
from test_atx3_native_load import cases,expect
ROOT=Path(__file__).resolve().parents[1]
def main():
    cc=[shutil.which("iverilog")]; vm=[shutil.which("vvp")]
    tool=ROOT.parent/"toolchain/iverilog/usr"
    if tool.exists():
        libs=tool/"lib/x86_64-linux-gnu/ivl"
        cc=[str(tool/"bin/iverilog"),"-B",str(libs)]
        vm=[str(tool/"bin/vvp"),"-M",str(libs)]
    if not cc[0] or not vm[0]:raise SystemExit("Install Icarus Verilog")
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)
        # Reset trampoline and distinct return loop; assemble with final addresses.
        from test_atx3_native_load import first_pass,second_pass
        src=["@ATX3_LOAD","0;JMP"]+(ROOT/"Software/os/atx3_load.asm").read_text().splitlines()+["(RETURN)","@RETURN","0;JMP"]
        labels=first_pass(src);rom=[int(w,2) for w in second_pass(src,labels.copy())]
        (p/"rom.hex").write_text("".join(f"{w:04x}\n" for w in rom+[0]*(32768-len(rom))))
        rows=list(cases())
        with (p/"vectors").open("w") as out:
            out.write(f"{len(rows)}\n")
            for raw,n,s in rows:
                data=raw[:4096];words=len(data)//2
                out.write(f"{s} {n} {words} {expect(raw,n,s)}\n")
                out.write(" ".join(f"{w:04x}" for w in struct.unpack(f"<{words}H",data[:2*words]))+"\n")
        subprocess.run(cc+["-g2005-sv","-s","tb_atx3_load","-o",str(p/"tb"),str(ROOT/"Hardware/hack_cpu.sv"),str(ROOT/"Hardware/tb_atx3_load.sv")],check=True)
        subprocess.run(vm+[str(p/"tb"),f"+rom={p/'rom.hex'}",f"+fixture={p/'vectors'}",f"+return_pc={labels['RETURN']}"],check=True,timeout=120)
if __name__=="__main__":main()
