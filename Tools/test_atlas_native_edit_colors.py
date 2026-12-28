"""Verify configurable colors against the actual 720p RGB332 text palette."""
import json,re,copy
from pathlib import Path
from atlas_native_edit_colors import PALETTE,KINDS,encode_theme,expand,nearest
ROOT=Path(__file__).resolve().parents[1]
def main():
    sv=(ROOT/"Hardware/experimental/atlas_720_text_mode.sv").read_text()
    actual=[int(m[1],16) for m in re.findall(r"(\d+):palette=8'h([0-9a-f]{2})",sv,re.I)]
    assert actual==PALETTE
    for v in range(256):assert nearest(expand(v),range(256))==v
    for i,v in enumerate(PALETTE):assert nearest(expand(v),PALETTE)==i
    cfg=json.loads((ROOT/"Software/apps/atlas_edit_languages.json").read_text())
    w=encode_theme(cfg);assert w[:4]==[0x5341,0x3143,1,8] and len(w)==20 and w[4]==14
    for i,k in enumerate(KINDS):
        for theme,pool,off in (("text",PALETTE,4),("gui",range(256),12)):
            rgb=tuple(bytes.fromhex(cfg["colors"][theme][k][1:]))
            errors=[sum((x-y)**2 for x,y in zip(rgb,expand(c))) for c in pool]
            assert w[off+i]==min(range(len(errors)),key=errors.__getitem__)
    new=copy.deepcopy(cfg);new["colors"]["text"]["keyword"]="#ff0000";new["colors"]["gui"]["keyword"]="#ff0000"
    newwords=encode_theme(new);assert newwords[5]==12 and newwords[13]==0xe0
    assert [i for i,(a,b) in enumerate(zip(w,newwords)) if a!=b]==[5,13]
    for value in ("red","#12345","#abcdex",0):
        bad=copy.deepcopy(cfg);bad["colors"]["text"]["keyword"]=value
        try:encode_theme(bad)
        except ValueError:pass
        else:raise AssertionError("invalid color accepted")
    print("PASS 272 canonical palette colors, 16 configured categories, custom and invalid themes, RTL palette identity")
if __name__=="__main__":main()
