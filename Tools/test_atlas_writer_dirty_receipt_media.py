"""Deterministic actual long BASIC line-index collision fixture."""
import argparse,hashlib
from pathlib import Path
from atlasfs import build_image,parse_image
PIN='3310e5f00160be81514cc9757e129400f7b84ba7c2c63678e94fcde9a41f4f51'
OUT_PIN='9811594f77aaaca01b37833d39aa0efc29c85b215d70ec8c2362cec028c765b1'
def main(sdk,out):
    raw=sdk.read_bytes();assert hashlib.sha256(raw).hexdigest()==PIN
    files={e.name:e.data for e in parse_image(raw).entries};assert 'LONGIDX.BAS' not in files
    files['LONGIDX.BAS']=b'REM X\n'*250+b'EXIT 0\n';new=build_image(files)
    assert hashlib.sha256(new).hexdigest()==OUT_PIN;out.write_bytes(new);print('PASS deterministic 251-line BASIC fixture',OUT_PIN)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('sdk',type=Path);p.add_argument('out',type=Path);a=p.parse_args();main(a.sdk,a.out)
