"""Actual native Window table -> native fill and mask glyphs on back surface."""
import argparse,hashlib,json
from pathlib import Path
from PIL import Image
from atlas_atx3_banked import first_pass,second_pass,ROOT
from test_atlas_aes_window import SOURCE,Oracle,request
from test_atx3_gui_font import FontCPU,load,run
from atlas_graphics_font import import_font
from atlas_atx3_gui_font import encode_font
from test_atlas_graphics_execute import A,B,SPAN

W,H=854,480
CHROME=ROOT/'Software/os/atlas_aes_window_chrome_candidate.asm'
EDGE,PAPER,BAR,BUTTON,HILITE,INK,BG=0x24,0xdb,0x0a,0xb6,0xff,0,0x2d

def assembled(chrome=None):
    raw=CHROME.read_text() if chrome is None else chrome
    src=['(RETURN)','@RETURN','0;JMP']+SOURCE.read_text().splitlines()+raw.splitlines()
    for f in ('atx3_gui_font.asm','graphics_native_clip.asm','graphics_native_fill.asm','graphics_native_glyph.asm'):
        src+=(ROOT/'Software/os'/f).read_text().splitlines()
    labels=first_pass(src);sym=labels.copy();rom=[int(w,2) for w in second_pass(src,sym)];assert sym==labels,(sym.keys()-labels.keys())
    return rom,labels

def pixels(row,font):
    p=bytearray([BG])*(W*H)
    def rect(x,y,w,h,c):
        assert 0<=x<x+w<=W and 0<=y<y+h<=H
        for yy in range(y,y+h):p[yy*W+x:yy*W+x+w]=bytes([c])*w
    def icon(x,y,kind):
        # Independent pixel geometry (not generated ROM mask words).
        for i in range(10):
            for j in range(10):
                if kind=='close':on=i==j or i+j==9
                elif kind=='max':on=i in (0,9) or j in (0,9)
                else:
                    back=2<=j<=9 and 0<=i<=7 and (j in (2,9) or i in (0,7))
                    front=0<=j<=7 and 2<=i<=9
                    on=(back and not front) or (front and (j in (0,7) or i in (2,9)))
                if on:p[(y+i)*W+x+j]=INK
    x,y,w,h=row[6:10];flags=row[3]
    rect(x,y,w,h,EDGE);rect(x+1,y+1,w-2,h-2,PAPER);rect(x+1,y+1,w-2,23,BAR)
    pos=x+4;base=y+4+font.ascent
    for ch in ('Window' if w>=120 else 'W'):
        g=font.glyphs[ord(ch)];gx=pos+g.left;gy=base+g.top
        for j,mask in enumerate(g.rows[:g.height]):
            for i in range(g.width):
                if mask>>i&1:p[(gy+j)*W+gx+i]=HILITE
        pos+=g.advance
    right=x+w
    for f,k in ((1,'close'),(2,'restore' if row[4]==3 else 'max')):
        if flags&f:
            right-=24;rect(right,y,24,24,EDGE);rect(right+1,y+1,22,22,BUTTON)
            rect(right+1,y+1,22,1,HILITE);rect(right+1,y+1,1,22,HILITE)
            icon(right+7,y+7,k)
    return bytes(p)

def main(font_path,out_png,report,red=False,chrome_source=None):
    font=import_font(font_path,size=14,codepoints=range(32,127))
    rom,l=assembled('(AES_WINDOW_CHROME_DRAW)\n@RETURN\n0;JMP\n' if red else chrome_source);m=FontCPU();load(m,rom,l,encode_font(font),1)
    m.ram[60:62]=[0,0];m.ram[512:576]=[0]*64
    model=Oracle();results=[]
    def call(req):
        m.ram[32:41]=req;n=run(m,rom,l,'AES_WINDOW_CALL');want=model.call(req);assert m.ram[41:60]==want
        assert m.ram[60:62]==[model.last,model.active] and m.ram[512:576]==model.table()
        return want,n
    def draw(expected,front=0,name='',screenshot=False,fail=False):
        m.front=front;m.ram[13722]=front;m.ram[13721]=1-front;m.ram[100]=0xdead
        base=B if front==0 else A;m.writes={base+i:0x2d2d for i in range(SPAN)}
        old=m.writes.copy();old_bank=m.bank;old_table=m.ram[512:576];old_out=m.ram[41:62];starts=m.starts
        n=run(m,rom,l,'AES_WINDOW_CHROME_DRAW',6_000_000);want=1 if expected is None else 2 if fail else 0
        assert m.ram[100]==want,(name,m.ram[100],want)
        assert m.front==front and m.ram[13722]==front and m.bank==old_bank and m.ram[512:576]==old_table and m.ram[41:62]==old_out
        if expected is None:assert m.writes==old and m.starts==starts
        elif not fail:
            proof=pixels(expected,font);actual=bytes(c for i in range(SPAN) for c in (m.writes[base+i]>>8,m.writes[base+i]&255))
            assert actual==proof,(name,hashlib.sha256(actual).hexdigest(),hashlib.sha256(proof).hexdigest())
            if screenshot and out_png:
                rgb=bytes(c for v in actual for c in (((v>>5)&7)*255//7,((v>>2)&7)*255//7,(v&3)*255//3))
                Image.frombytes('RGB',(W,H),rgb).save(out_png)
        if fail and name.startswith('injected later'):assert m.writes!=old and m.starts-starts>1
        results.append(dict(name=name,status=want,guest_retirements=n,blits=m.starts-starts))
    for flags,rect in ((3,(31,39,471,301)),(0,(0,26,72,48)),(1,(781,406,73,48)),(2,(20,40,400,300)),(3,(0,26,72,48))):
        out,n=call(request(1,flags=flags,rect=rect));h=out[1]
        out,n=call(request(2,handle=h,rev=1));draw(out[3:],name=f'normal flags{flags} {rect}',screenshot=flags==3 and rect[0]==31)
        if flags&2:
            x,y,w,ht=rect;mx=x+w-(25 if flags&1 else 1)
            out,n=call(request(5,handle=h,rev=2,rect=(mx,y,0,0)));assert out[2]==2
            draw(out[3:],front=1,name=f'maximized flags{flags}')
            mx=854-(25 if flags&1 else 1)
            out,n=call(request(5,handle=h,rev=3,rect=(mx,26,0,0)));assert out[2]==2
            draw(out[3:],name=f'restored flags{flags}');assert out[9:13]==list(rect)
        if flags&1:
            out,n=call(request(5,handle=h,rev=out[8],rect=(rect[0]+rect[2]-1,rect[1],0,0)));assert out[2]==1
        rev=out[8]
        # Corrupted/stale snapshot and incorrect active token: reject before any fill.
        m.ram[49]^=1;draw(None,name='stale revision snapshot');m.ram[49]^=1
        m.ram[61]=0;draw(None,name='not active');m.ram[61]=h
        call(request(6,handle=h,rev=rev));draw(None,name='closed')
    out,n=call(request(1,flags=3,rect=(20,40,400,300)));h=out[1];out,n=call(request(2,handle=h,rev=1))
    m.error_at=m.starts+1;draw(out[3:],fail=True,name='injected first fill failure');m.error_at=0;m.failed=0
    m.error_at=m.starts+2;draw(out[3:],fail=True,name='injected later fill failure');m.error_at=0;m.failed=0
    print('PASS native Window chrome exact back pixels and guarded lifecycle',json.dumps(results))
    if report:report.write_text(json.dumps(results,indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--font',required=True,type=Path);p.add_argument('--png',type=Path);p.add_argument('--report',type=Path);p.add_argument('--red',action='store_true');a=p.parse_args();main(a.font,a.png,a.report,a.red)
