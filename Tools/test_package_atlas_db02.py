import argparse,base64,subprocess,tempfile
from pathlib import Path
from package_atlas_db02 import BASE,KIT,BASE_SHA,IMAGE_SHA,ROOT,package,sha
from test_package_atlas_sheet01 import read
from atlasfs import parse_image
from atlas_basic_app import compile_app
def main():
    a=argparse.ArgumentParser();a.add_argument('base',type=Path);a.add_argument('kit',type=Path);a.add_argument('--capture',type=Path);x=a.parse_args()
    assert sha(x.base.read_bytes())==BASE_SHA
    old,new=read(x.base,BASE),read(x.kit,KIT)
    prior={e.name:e.data for e in parse_image(old['BASICCC.IMG']).entries};now={e.name:e.data for e in parse_image(new['BASICCC.IMG']).entries}
    assert len(prior)==95 and len(now)==96 and all(now[n]==b for n,b in prior.items())
    assert now['DB2.ATX']==new['examples/DB2.ATX']==compile_app(new['examples/DB2.BAS'].decode(),compact_bounds=True,compact_formatter=True)
    assert sha(now['DB2.ATX'])==IMAGE_SHA
    assert new['Atlas16-DB-Test.html']==old['Atlas16-DB-Test.html'].replace(base64.b64encode(old['BASICCC.IMG']),base64.b64encode(new['BASICCC.IMG']),1)
    assert {n for n in old if n in new and old[n]!=new[n]}=={'BASICCC.IMG','START-HIER.txt','Atlas16-DB-Test.html','sdk/atlas_basic.py','sdk/atlas_basic_app.py'}
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);repeat=d/'repeat.zip';package(x.base,repeat);assert repeat.read_bytes()==x.kit.read_bytes()
        try:package(x.base,repeat)
        except ValueError:pass
        else:raise AssertionError('overwrite accepted')
        h=d/'db.html';p=d/'disk.img';h.write_bytes(new['Atlas16-DB-Test.html']);p.write_bytes(new['BASICCC.IMG'])
        subprocess.run(['node',str(ROOT/'Software/simulator/test_db02_core.cjs'),str(h),str(p),*([str(x.capture.resolve())] if x.capture else [])],check=True,timeout=240)
        assert p.read_bytes()==new['BASICCC.IMG']
    print('PASS exact reproducible DB2 kit, all 95 prior disk entries preserved')
if __name__=='__main__':main()
