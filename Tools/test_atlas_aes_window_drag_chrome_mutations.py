"""Runnable native outline mutants."""
import argparse
from pathlib import Path
from atlas_aes_window_drag_chrome import outline
from test_atlas_aes_window_drag_chrome import main as verify
def main(font):
    s=outline();mutants=[
      ('stale capture revision accepted','@49\nD=M\n@67\nD=D-M\n@AWO_INVALID\nD;JNE','@49\nD=M\n@67\nD=D-M\n@AWO_INVALID\nD;JGT'),
      ('outline below minimum accepted','@77\nD=M\n@58\nD=D-M\n@AWO_INVALID\nD;JLT','@77\nD=M\n@58\nD=D-M\n@AWO_INVALID\nD;JGT'),
      ('outline wrong color','@252\nD=A\n@13704\nM=D','@255\nD=A\n@13704\nM=D')]
    for name,a,b in mutants:
        assert a in s,name
        try:verify(font,outline_source=s.replace(a,b,1))
        except AssertionError:print('REJECT executable outline mutant',name)
        else:raise AssertionError('undetected '+name)
    print('PASS 3 native outline mutants rejected')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('font',type=Path);main(p.parse_args().font)
