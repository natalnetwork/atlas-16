"""Corrupt real rendering/validation instructions, require oracle rejection."""
import argparse
from pathlib import Path
from test_atlas_aes_window_chrome import CHROME,main as verify
def main(font):
    s=CHROME.read_text()
    changes=[
      ('stale snapshot compare relaxed','@104\nA=M\nD=D-M\n@AWC_INVALID\nD;JNE','@104\nA=M\nD=D-M\n@AWC_INVALID\nD;JGT'),
      ('titlebar close displaced','@104\nD=M\n@7\nD=D+A\n@14000\nM=D','@104\nD=M\n@8\nD=D+A\n@14000\nM=D')
    ]
    for name,a,b in changes:
        assert s.count(a)==1,name
        try:verify(font,None,None,chrome_source=s.replace(a,b,1))
        except AssertionError:print('REJECT executable chrome mutant',name)
        else:raise AssertionError('undetected '+name)
    print('PASS 2 native chrome mutants rejected')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('font',type=Path);main(p.parse_args().font)
