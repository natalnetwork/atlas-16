"""Actual logical full top exact SDK0.13 boot + read-only machine code BASIC."""
import argparse,subprocess,tempfile,struct,sys,json
from pathlib import Path
from atlas_instruction_image import verify_image
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/"Software/tools"))
from atlasfs import parse_image
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument("candidate",type=Path);a.add_argument("--verilator",type=Path,required=True);opt=a.parse_args()
    c=opt.candidate;raw=(c/"instruction_store.rom16le").read_bytes()
    m=json.loads((c/"manifest.json").read_text());verify_image(raw,m,m["image_sha256"])
    disk=(c/"APPS13.IMG").read_bytes();vol=parse_image(disk);hw=ROOT/"Hardware";exp=hw/"experimental"
    targets={"ARRAY":"ARRAY.BAS","ARRERR":"ARRERR.BAS","STRING":"STRINGS.BAS","STRERR":"STRERR.BAS","FONT":"ATLAS.FNT"}
    params=[f"-GSECTOR_COUNT={len(disk)//512}",f"-GDIR_SECTORS={max(1,(len(vol.entries)+15)//16)}",f'-GFONT_FILE="{exp/"atlas_native12x21.hex"}"']
    for k,n in targets.items():
        i,e=next((i,e) for i,e in enumerate(vol.entries) if e.name==n)
        params.extend([f"-G{k}_DIR={1+i//16}",f"-G{k}_LBA={e.first_lba}"])
        if k=="FONT":params.append(f"-GFONT_N={e.sectors}")
    with tempfile.TemporaryDirectory() as d:
        p=Path(d)
        for name,content in [("rom",raw),("disk",disk)]:
            (p/(name+".hex")).write_text("".join(f"{w:04x}\n" for w in struct.unpack(f"<{len(content)//2}H",content)))
        sources=[hw/"hack_cpu.sv",hw/"atlas16_top.sv",exp/"tb_atlas_overlay_guest.sv"]
        subprocess.run([str(opt.verilator.resolve()),"--binary","--timing","-Wno-fatal","--top-module","tb_atlas_overlay_guest","--Mdir",str(p/"obj"),"-j","2","-I"+str(hw),"-y",str(hw),"-y",str(exp),*params,*map(str,sources)],check=True,timeout=300)
        subprocess.run([str(p/"obj/Vtb_atlas_overlay_guest"),f"+ROM={p/'rom.hex'}",f"+DISK={p/'disk.hex'}"],check=True,timeout=600)
if __name__=="__main__":main()
