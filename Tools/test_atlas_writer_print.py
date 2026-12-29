"""Independent native grid/pagination/AFN1 oracle against JS writer PDF."""
import base64,json,subprocess,tempfile
from pathlib import Path
import fitz
from atlas_writer_print import layout,pdf
from atlas_atx3_gui_font import encode_font
from atlas_graphics_font import import_font
from atlas_app import AppMachine,GUI
from atlas_edit_app import editor_image
from test_atx3_gui_render import raster
ROOT=Path(__file__).resolve().parents[1]
def main():
    font=import_font(ROOT.parent/"font-research/extracted/usr/share/fonts/truetype/freefont/FreeSans.ttf",size=14,codepoints=range(32,127))
    raw=encode_font(font)
    cases=["","Dear Reader,\nA letter from Atlas16.\nRegards","A"*56+"\nB","A"*57,
           'Quotes "!" and trailing spaces  \n\nX',"A\n"*200,"Z"*1024]
    driver=ROOT/"Software/simulator/atlas_writer_print.js"
    node='const fs=require("fs"),w=require(process.argv[1]),d=JSON.parse(fs.readFileSync(0,"utf8"));const f=Buffer.from(d.font,"base64"),a=Array.from({length:f.length/2},(_,i)=>f.readUInt16LE(i*2));console.log(JSON.stringify({layout:w.layout(d.text,a),pdf:Buffer.from(w.pdf(d.text,a)).toString("base64")}));'
    for text in cases:
        got=layout(text,raw);js=json.loads(subprocess.check_output(["node","-e",node,str(driver)],input=json.dumps({"font":base64.b64encode(raw).decode(),"text":text}),text=True))
        assert got==js["layout"],text[:60]
        document=pdf(text,raw)
        assert document==base64.b64decode(js["pdf"]),text[:60]
        with fitz.open(stream=document,filetype="pdf") as doc:
            assert len(doc)==len(got["pages"])
            assert all(abs(p.rect.width-595.28)<.01 and abs(p.rect.height-841.89)<.01 for p in doc)
    # Native renderer independent oracle, same fixed-column view and
    # clipping, compare every local content pixel except caret overlay.
    text="".join(chr(32+i%95) for i in range(120))+"\nAtlas!"
    f=AppMachine(editor_image(writer=True,seeded=True),GUI,editor_services=True,editor_open=True,seed=text).frame
    surface=raster(f,font,view_pitch=14);plan=layout(text,raw);x,y,w,h=f.viewport
    pitch=plan["rowPitch"];rows=(h-8)//pitch;grid=bytearray([255])*(784*rows*pitch)
    for px,py,n in plan["pages"][0]:
        if py<rows*pitch:
            grid[py*784+px:py*784+px+n]=bytes(n)
    # Writer starts at caret 0; blue cursor overlays first two pixels.
    for yy in range(rows*pitch):
        start=(y+4+yy)*854+x+4
        expected=surface[start:start+784]
        actual=grid[yy*784:(yy+1)*784]
        skip=2 if yy<pitch else 0
        assert bytes(actual[skip:])==expected[skip:],yy
    for bad in ("é","\t","x"*1025):
        try:layout(bad,raw)
        except ValueError:pass
        else:raise AssertionError("invalid text accepted")
    for bad in (raw[:-1],bytes(len(raw))):
        try:layout("A",bad)
        except ValueError:pass
        else:raise AssertionError("invalid font accepted")
    print("PASS Writer native fixed grid pixel parity, 7 cross-language layouts/PDFs, A4 pagination and validation")
if __name__=="__main__":main()
