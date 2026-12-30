"""Independent expected logical pixels for the linked F2 help fixture."""
import argparse,hashlib,json,struct
from pathlib import Path
from atlas_graphics_font import import_font
from test_atlas_modal_alert import frame_for
from test_atlas_modal_alert_render import oracle

def main(font,out):
    f=import_font(font,size=14,codepoints=range(32,127))
    pix=oracle(frame_for(1,['F1: dual-mode view','Esc: close app']),f,True)
    packed=struct.pack('<%dH'%(len(pix)//2),*((pix[i]<<8)|pix[i+1] for i in range(0,len(pix),2)))
    h=hashlib.sha256(packed).hexdigest();out.write_text(json.dumps({'sha256':h})+'\n');print(h)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('font',type=Path);p.add_argument('output',type=Path);a=p.parse_args();main(a.font,a.output)
