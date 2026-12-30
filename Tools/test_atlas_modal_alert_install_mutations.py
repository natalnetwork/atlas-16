"""Compiling installer and decoration faults must fail the actual oracle."""
import argparse
from pathlib import Path
from atlas_graphics_font import import_font
from atlas_atx3_gui_font import encode_font
from test_atx3_gui_font import load
from test_atlas_modal_alert_render import INSTALL,Native,assembled,stage,install,render,renderer_source

def one(s,old,new):assert s.count(old)==1,old;return s.replace(old,new,1)

def main():
    p=argparse.ArgumentParser();p.add_argument('--font',required=True,type=Path);a=p.parse_args();font=import_font(a.font,size=14,codepoints=range(32,127));s=INSTALL.read_text();rejected=0
    mutants={
      'active destination':('@2806\nD=M\n@211\nD=A-D','@2806\nD=M\n@210\nD=D+A',None),
      'skipped readback mismatch':('@147\nD=D-M\n@AES_INSTALL_RESTORE\nD;JNE','@147\nD=D-M\n@AES_INSTALL_RESTORE\nD;JGT',260),
      'receipt identity':('@123\nD=M\n@151\nM=D','@123\nD=M+1\n@151\nM=D',None),
      'incorrect selector restore':('@142\nD=M\n@25648\nM=D\nD=M','@143\nD=M\n@25648\nM=D\nD=M',None),
      'overlong payload':('@513\nD=M\n@149\nM=D','@513\nD=M+1\n@149\nM=D',None),
    }
    for name,(old,new,corrupt) in mutants.items():
        rom,l=assembled(install_source=one(s,old,new));m=Native();f,e,n=stage(m,rom,l,2,['Delete this file?'])
        try:install(m,rom,l,e,want=3 if corrupt else 1,corrupt=corrupt)
        except AssertionError:print('REJECT',name);rejected+=1
        else:raise AssertionError(f'undetected installer mutant {name}')
    for name,old,new,field in (
      ('stale renderer receipt','@151\nD=M\n@123\nD=D-M\n@AG_BAD\nD;JNE','@151\nD=M\n@123\nD=D-M\n@AG_BAD\nD;JLT',151),
      ('wrong renderer bank','@152\nD=D-M\n@AG_BAD\nD;JNE','@152\nD=D-M\n@AG_BAD\nD;JGT',152),
      ('wrong background color','@22\nD=A\n@AG_ALERT_BG','@23\nD=A\n@AG_ALERT_BG',0),
    ):
        rom,l=assembled(render_transform=lambda src:one(renderer_source(src),old,new));m=Native();load(m,rom,l,encode_font(font),1)
        f,e,n=stage(m,rom,l,2,['Test']);install(m,rom,l,e)
        if field:m.ram[field]+=1
        try:render(m,rom,l,f,font,want=2 if field else 0,marker=1)
        except AssertionError:print('REJECT',name);rejected+=1
        else:raise AssertionError('undetected renderer mutant '+name)
    print(f'PASS {rejected} additional compiling install/renderer mutants rejected')
if __name__=='__main__':main()
