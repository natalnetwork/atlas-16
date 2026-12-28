"""Actual CPU + delayed bank backend + retired text MMIO and native 720p display."""
from pathlib import Path
import tempfile,struct,shutil,subprocess
from atlas_app import AppMachine,TEXT,GUI,START,KEY,MODE
from atlas_edit_app import editor_image
from test_atx3_banked import BankNative,LOCAL,STATE_BANKS,FRAME_BANKS,assembled
from test_atlas_basic_app import COUNTER,compile_app
from test_atx3_text_render import expected
from atlas_atx3_banked import source,ROOT,first_pass,second_pass

def main():
    cc=[shutil.which("iverilog")];vm=[shutil.which("vvp")]
    tool=ROOT.parent/"toolchain/iverilog/usr"
    if tool.exists():
        libs=tool/"lib/x86_64-linux-gnu/ivl"
        cc=[str(tool/"bin/iverilog"),"-B",str(libs)]
        vm=[str(tool/"bin/vvp"),"-M",str(libs)]
    if not cc[0] or not vm[0]:raise SystemExit("Install Icarus Verilog")
    r,l=assembled();apps=[]
    for image,keys in ((editor_image(),[65,10,66,261]),(compile_app(COUNTER),[43,45])):
        a=AppMachine(image,TEXT);n=BankNative(r,l,image);events=[];apps.append((image,n,events))
        def event(kind,mode,val,want=1):
            n.event(kind,mode,val,want,a if want==1 else None)
            m=n.m;b=m.ram[2806]
            status=0 if m.ram[2805]==TEXT else 3
            events.append(((kind,mode,val,want,m.ram[2805],b,m.ram[20],0),
                m.banks[STATE_BANKS[b]][:64+m.mem],m.banks[FRAME_BANKS[b]][:3764],
                status,expected(a.frame) if status==0 else []))
        event(START,TEXT,0)
        for k in keys:a.key(k);event(KEY,TEXT,k)
        a.switch(GUI);event(MODE,GUI,0);a.switch(TEXT);event(MODE,TEXT,0)
    with tempfile.TemporaryDirectory() as td:
        p=Path(td)
        src=["@143","A=M","0;JMP"]+source().splitlines()+(ROOT/"Software/os/text854.asm").read_text().splitlines()+(ROOT/"Software/os/atx3_text_render.asm").read_text().splitlines()+["(INIT_BANK)","@17767","D=A","@BANK_CTRL","M=D","@RETURN","0;JMP","(RETURN)","@RETURN","0;JMP"]
        labels=first_pass(src);symbols=labels.copy();rom=[int(w,2) for w in second_pass(src,symbols)];assert labels==symbols
        (p/"rom.hex").write_text("".join(f"{w:04x}\n" for w in rom+[0]*(32768-len(rom))))
        def hexwords(data):return " ".join(f"{w:04x}" for w in data)+"\n"
        with (p/"vectors").open("w") as out:
            out.write(f"{len(apps)}\n")
            for image,n,events in apps:
                size=len(image)//2;out.write(f"{size} {n.m.mem} {len(events)}\n")
                out.write(hexwords(struct.unpack(f"<{size}H",image)))
                for hdr,state,frame,status,cells in events:
                    out.write(" ".join(map(str,hdr))+"\n");out.write(hexwords(state));out.write(hexwords(frame));out.write(f"{status}\n");out.write(hexwords(cells))
        files=["hack_cpu.sv","hack_rom.sv","atlas_cpu_bank.sv","atlas_bank_window.sv","tb_atx3_banked.sv","experimental/atlas_854_text_mmio.sv","experimental/atlas_720_cell_coords.sv","experimental/atlas_720_text_mode.sv"]
        shutil.copy(ROOT/"Hardware/experimental/atlas_native12x21.hex",p/"atlas_native12x21.hex")
        subprocess.run(cc+["-g2005-sv","-s","tb_atx3_banked","-Ptb_atx3_banked.RENDER_TEST=1","-o",str(p/"tb")]+[str(ROOT/"Hardware"/file) for file in files],check=True)
        subprocess.run(vm+[str(p/"tb"),f"+rom={p/'rom.hex'}",f"+fixture={p/'vectors'}",f"+return_pc={labels['RETURN']}",f"+load_pc={labels['ATX3_LOAD']}",f"+event_pc={labels['ATX3_EVENT']}",f"+init_pc={labels['INIT_BANK']}",f"+text_pc={labels['ATX3_TEXT_RENDER']}"],check=True,timeout=600,cwd=p)
if __name__=="__main__":main()
