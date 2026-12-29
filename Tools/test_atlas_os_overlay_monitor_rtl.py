"""Third-page monitor on actual synchronous CPU and staged overlay RTL."""
import argparse,subprocess,tempfile,struct,json
from pathlib import Path
from build_atlas_os_overlay_candidate import build
from test_atlas_monitor_symbols_rtl import vectors,hex_vectors
from hackasm import first_pass,second_pass
ROOT=Path(__file__).resolve().parents[1]
def main():
    a=argparse.ArgumentParser(description=__doc__)
    a.add_argument("sdk",type=Path);a.add_argument("--font",type=Path,required=True);a.add_argument("--verilator",type=Path,required=True)
    opt=a.parse_args()
    with tempfile.TemporaryDirectory() as d:
        t=Path(d);target=t/"candidate";info=build(opt.sdk,opt.font,target,desktop_shell=True,monitor_page=True)
        labels=json.loads((target/"labels.json").read_text());raw=(target/"instruction_store.rom16le").read_bytes()
        rom=list(struct.unpack(f"<{len(raw)//2}H",raw))
        gates=[v[1] for n,v in labels.items() if n.startswith("OVERLAY_GATE_")]
        trampoline=info["common_linked_words"];assert max(gates)+16==trampoline
        # The only fixture patches: initial jump and a dynamic RAM test dispatch.
        code=[int(w,2) for w in second_pass(["@9997","A=M","0;JMP"],{})]
        assert all(w==0 for w in rom[trampoline:trampoline+len(code)])
        rom[:2]=[trampoline,0xea87];rom[trampoline:trampoline+len(code)]=code
        (t/"rom.hex").write_text("".join(f"{w:04x}\n" for w in rom))
        exe=t/"obj";sources=[ROOT/"Hardware"/n for n in ("hack_cpu.sv","atlas_instruction_overlay.sv","tb_atlas_overlay_monitor.sv")]
        subprocess.run([str(opt.verilator.resolve()),"--binary","--timing","-Wno-fatal","--top-module","tb_atlas_overlay_monitor","--Mdir",str(exe),"-j","2",*(str(s) for s in sources)],check=True,timeout=300)
        for group,rows in [("symbols",vectors()),("hex",hex_vectors())]:
            with (t/"vec").open("w") as f:
                f.write(" ".join(str(labels[x][1]) for x in ("SHELL_INIT","KEY_POLL","SHELL_DISPATCH","SHELL_START_OUTPUT"))+f" {len(rows)}\n")
                for cmd,status,msg,symbols,writes,inject,program in rows:
                    out=[ord(x) for x in "\n"+msg+"\nATLAS> "]+[0];out.extend([0xdead]*(41-len(out)))
                    chars=[ord(x) for x in cmd]+[0]*(24-len(cmd))
                    f.write(" ".join(map(str,[len(cmd),status,len(program),-1,0,-1,symbols,writes,inject]+chars+out+[x for pair in program for x in pair]))+"\n")
            subprocess.run([str(exe/"Vtb_atlas_overlay_monitor"),f"+ROM={t/'rom.hex'}",f"+VEC={t/'vec'}",f"+GATE_START={min(gates)}",f"+GATE_END={trampoline}"],check=True,timeout=600)
if __name__=="__main__":main()
