"""Measure compact checked cold-start banner; exact pixels via boot RTL."""
import argparse,tempfile
from pathlib import Path
from build_atlas_os_boot import build_boot
def main():
    p=argparse.ArgumentParser();p.add_argument("--legacy-red",action="store_true");a=p.parse_args()
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);old=build_boot(d/"old");new=build_boot(d/"new",**({} if a.legacy_red else {"banner_compact":True}))
        assert (d/"old/atlas_boot_screen.hex").read_bytes()==(d/"new/atlas_boot_screen.hex").read_bytes()
        assert old["rom_words"]-new["rom_words"]>=650,(old,new)
        print(f"PASS compact banner ROM {old['rom_words']} -> {new['rom_words']} words; {old['rom_words']-new['rom_words']} saved; identical expected 8192 screen words")
if __name__=="__main__":main()
