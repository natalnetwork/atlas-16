"""Actual native Window drag and outline proof over exact back-surface pixels."""
import argparse,hashlib,json
from pathlib import Path
from PIL import Image
from atlas_atx3_banked import first_pass,second_pass,ROOT
from test_atlas_aes_window_drag import Oracle,request
from test_atlas_aes_window_chrome import pixels,W,H
from test_atx3_gui_font import FontCPU,load,run
from atlas_graphics_font import import_font
from atlas_atx3_gui_font import encode_font
from test_atlas_graphics_execute import A,B,SPAN
from atlas_aes_window_drag import source as core_source

def assembled(red=False,outline_source=None):
    if red:
        from test_atlas_aes_window_chrome import CHROME
        chrome=CHROME.read_text().replace('@3\nD=D-A\n@AWC_INVALID\nD;JGT\n@48','@15\nD=D-A\n@AWC_INVALID\nD;JGT\n@48')
        outline='(AES_WINDOW_DRAG_OUTLINE)\n@RETURN\n0;JMP\n'
    else:
        from atlas_aes_window_drag_chrome import chrome_source,outline
        chrome=chrome_source();outline=outline_source if outline_source is not None else outline()
    src=['(RETURN)','@RETURN','0;JMP']+core_source().splitlines()+chrome.splitlines()+outline.splitlines()
    for f in ('atx3_gui_font.asm','graphics_native_clip.asm','graphics_native_fill.asm','graphics_native_glyph.asm'):
        src+=(ROOT/'Software/os'/f).read_text().splitlines()
    labels=first_pass(src);sym=labels.copy();rom=[int(w,2) for w in second_pass(src,sym)];assert sym==labels,(sym.keys()-labels.keys())
    return rom,labels

def outline_pixels(row,font,capture):
    p=bytearray(pixels(row,font));x,y,w,h=capture[11:15]
    for xx in range(x,x+w):p[y*W+xx]=p[(y+h-1)*W+xx]=0xfc
    for yy in range(y,y+h):p[yy*W+x]=p[yy*W+x+w-1]=0xfc
    return bytes(p)

def main(font_path,report=None,png=None,red=False,outline_source=None):
    font=import_font(font_path,size=14,codepoints=range(32,127))
    rom,l=assembled(red,outline_source);m=FontCPU();load(m,rom,l,encode_font(font),1)
    m.ram[60:62]=[0,0];m.ram[64:80]=[0]*16;m.ram[512:576]=[0]*64
    model=Oracle();results=[]
    def call(req):
        m.ram[32:41]=req[:9];m.ram[62:64]=req[9:11];m.ram[110]=req[11]
        run(m,rom,l,'AES_WINDOW_CALL');want=model.call(req);assert m.ram[41:60]==want
        assert m.ram[60:62]==[model.last,model.active] and m.ram[512:576]==model.table() and m.ram[64:80]==model.capture
        return want
    def render(row,capture,name,shot=False,invalid=None,fail=False):
        m.front=0;m.ram[13722]=0;m.ram[13721]=1;m.ram[100]=0xdead;m.ram[121]=0xdead
        m.writes={B+i:0x2d2d for i in range(SPAN)};old_bank=m.bank
        n=run(m,rom,l,'AES_WINDOW_CHROME_DRAW',6_000_000);assert m.ram[100]==0,(name,m.ram[100])
        old=m.writes.copy();old_table=m.ram[512:576];old_out=m.ram[41:62];starts=m.starts
        if invalid:
            a,v=invalid;save=m.ram[a];m.ram[a]=v
        old_capture=m.ram[64:80];offset=m.starts
        if fail:m.error_at=m.starts+2
        n2=run(m,rom,l,'AES_WINDOW_DRAG_OUTLINE',6_000_000);want=1 if invalid else 2 if fail else 0
        assert m.ram[121]==want,(name,m.ram[121],want)
        assert m.front==0 and m.ram[13722]==0 and m.bank==old_bank and m.ram[512:576]==old_table and m.ram[41:62]==old_out and m.ram[64:80]==old_capture
        if invalid:
            assert m.starts==starts and m.writes==old;m.ram[a]=save
        elif fail:
            assert m.starts>offset and m.writes!=old
            m.error_at=0;m.failed=0
        else:
            expected=outline_pixels(row,font,capture)
            actual=bytes(c for i in range(SPAN) for c in (m.writes[B+i]>>8,m.writes[B+i]&255))
            assert actual==expected,(name,hashlib.sha256(actual).hexdigest(),hashlib.sha256(expected).hexdigest())
            if shot and png:
                rgb=bytes(c for v in actual for c in (((v>>5)&7)*255//7,((v>>2)&7)*255//7,(v&3)*255//3))
                Image.frombytes('RGB',(W,H),rgb).save(png)
        results.append(dict(name=name,status=want,chrome_cycles=n,outline_cycles=n2,outline_blits=m.starts-starts))
    out=call(request(1,flags=15,rect=(160,90,520,340),mins=(180,120)));h=out[1]
    out=call(request(2,handle=h,rev=1));r=out[3:]
    call(request(9,handle=h,rev=2,rect=(200,101,0,0),seq=9))
    call(request(10,handle=h,rev=2,rect=(325,150,0,0),seq=10));assert model.rows[0][6:10]==[160,90,520,340]
    render(r,model.capture,'move preview',shot=True)
    for a,v in ((64,0),(65,2),(66,2),(67,3),(68,0),(75,65535),(77,179),(78,119),(79,65535),(71,161)):
        render(r,model.capture,f'denied {a}',invalid=(a,v))
    render(r,model.capture,'injected later outline fill',fail=True)
    out=call(request(11,handle=h,rev=2,rect=(325,150,0,0),seq=11));assert out[9:13]==[285,114,520,340]
    # Original move clamps to y=114 given bottom bar. Exact committed state
    # already compared against independent model. Now exercise resize.
    x,y,w,ht=out[9:13];rev=out[8]
    out=call(request(9,handle=h,rev=rev,rect=(x,y+ht//2,0,0),seq=12));assert out[2]==3
    out=call(request(10,handle=h,rev=rev,rect=(x+w-1,y+ht//2,0,0),seq=13));render(out[3:],model.capture,'left edge min preview')
    render(out[3:],model.capture,'denied resize anchor',invalid=(77,model.capture[13]+1))
    render(out[3:],model.capture,'denied unused resize axis',invalid=(76,model.capture[12]-1))
    call(request(12,handle=h,rev=rev));assert model.capture==[0]*16
    print('PASS native drag chrome exact preview pixels',json.dumps(results))
    if report:report.write_text(json.dumps(results,indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--font',required=True,type=Path);p.add_argument('--report',type=Path);p.add_argument('--png',type=Path);p.add_argument('--red',action='store_true');a=p.parse_args();main(a.font,a.report,a.png,a.red)
