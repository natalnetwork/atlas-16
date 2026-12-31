"""Reject executable linked mutants using real native app and renderer tests."""
import argparse,subprocess,tempfile
from pathlib import Path
import atlas_aes_calc_client as native
import package_atlas_calc_client_candidate as package
from atlas_aes_window_drag import within,rd,j
ROOT=Path(__file__).resolve().parents[1]
def main(previous,font):
    original=native.transform
    changes=[
      ('lost X offset','@204\nD=A\n@3052\nM=D+M\n','@0\nD=A\n@3052\nM=D+M\n','test_calc_client_window.cjs'),
      ('unchecked raw x',within(3052,0,431,'AWI_INVALID'),'','test_calc_client_faults.cjs'),
      ('modal pointer treated as app',rd(3706)+'@2\nD=D-A\n'+j('AWI_HIT_CONTENT','D;JEQ'),'','test_calc_client_window.cjs'),
      ('native X sent to app','@32767\nD=D-A\n@SHELL_APP_EXIT\nD;JEQ\n','@32767\nD=D-A\n@AWI_APP_EVENT\nD;JEQ\n','test_calc_client_window.cjs'),
      ('inclusive right X edge',within(14076,614,635,'AWI_HIT_CONTENT'),within(14076,614,636,'AWI_HIT_CONTENT'),'test_calc_client_window.cjs')
    ]
    package.ROM_PIN=None;package.HTML_PIN=None
    with tempfile.TemporaryDirectory() as td:
        for i,(name,a,b,test) in enumerate(changes):
            def transformed(*args):
                if name=='modal pointer treated as app':
                    # The original failure was the missing modal phase
                    # exclusion in *every* common geometry caller.
                    scope=native.scope
                    native.scope=lambda other:scope(other).replace(rd(3706)+'@2\nD=D-A\n'+j(other,'D;JEQ'),'')
                    try:return original(*args)
                    finally:native.scope=scope
                h,c,p=original(*args);assert h.count(a)==1,(name,h.count(a));return h.replace(a,b),c,p
            native.transform=transformed
            d=Path(td)/str(i);package.create(previous,font,d)
            r=subprocess.run(['node',str(ROOT/'Software/simulator'/test),str(d)],capture_output=True,text=True,timeout=60)
            assert r.returncode!=0 and ('AssertionError' in r.stderr or 'budget pc=' in r.stderr),(name,r.returncode,r.stdout,r.stderr)
            print('REJECT executable mutant:',name, r.stderr.splitlines()[0:5])
    native.transform=original
    print('PASS',len(changes),'executable native Calc mutations rejected')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('previous',type=Path);p.add_argument('font',type=Path);a=p.parse_args();main(a.previous,a.font)
