"""Packed static responses must preserve the complete queue and caller RAM."""
import tempfile
from pathlib import Path
from build_atlas_os_boot import build_boot
from hackasm import first_pass
from test_atlas_shell_compact_responses import NAMES,run
ROOT=Path(__file__).resolve().parents[1]
def main():
    font=ROOT.parent/"font-research/extracted/usr/share/fonts/truetype/freefont/FreeSans.ttf"
    opts=dict(desktop_font=font,desktop_pointer=True,desktop_cursor=True,
              desktop_compact=True,cursor_compact=True,scene_compact=True,shell_compact=True,
              sound_test=True,monitor_import=True,app_text=True,app_gui=True,native_basic=True)
    with tempfile.TemporaryDirectory() as td:
        def make(name,opt):
            d=Path(td)/name
            build_boot(d,**opts,**opt)
            return [int(w,16) for w in (d/"atlas_boot.hex").read_text().splitlines()],first_pass((d/"atlas_boot.asm").read_text().splitlines())
        a,la=make("old",{"shell_packed_responses":False});b,lb=make("new",{"shell_packed_responses":True})
        assert len(b)<=len(a)-550,(len(a),len(b),"packed response must save at least 550 resident words")
        names=NAMES+["APP_ERROR","APP_DONE","FONT_OK","FONT_ERROR","FONT_REQUIRED","FONT_USAGE","RUNGUI_USAGE","BASIC_USAGE_TEXT","BASIC_MODE"]
        cases=0
        for n in names:
            if "SHELL_"+n not in la:continue
            x,_=run(a,la,n);y,_=run(b,lb,n)
            if n=="MODE_TEXT_OK":
                for addr,label in [(14070,"DESKTOP_POINTER_TEXT_READY"),(14087,"DESKTOP_CURSOR_TEXT_HIDDEN")]:
                    assert x[addr]==la[label] and y[addr]==lb[label]
                    x[addr]=y[addr]=0
            assert x==y,(n,[(i,u,v) for i,(u,v) in enumerate(zip(x,y)) if u!=v][:10])
            cases+=1
        print(f"PASS packed static shell responses {cases} cases, exact whole RAM and queue; {len(a)} -> {len(b)} words, saved {len(a)-len(b)}")
if __name__=="__main__":main()
