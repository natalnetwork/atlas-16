"""Actual 251/252-line BASIC terminal/structural error and input fixtures."""
import argparse,hashlib
from pathlib import Path
from atlasfs import build_image,parse_image
PIN='3310e5f00160be81514cc9757e129400f7b84ba7c2c63678e94fcde9a41f4f51'
OUT_PIN='04d2f329404f77ab8ed86ec072ce8bcc1af92aeb529e283e91d2ca3c5df85653'
def main(sdk,out):
    raw=sdk.read_bytes();assert hashlib.sha256(raw).hexdigest()==PIN
    files={e.name:e.data for e in parse_image(raw).entries};n=b'REM X\n'*250
    added={'LONGIDX.BAS':n+b'EXIT 0\n','LONGERR.BAS':n+b'BOGUS\n','LONGIN.BAS':n+b'INPUT A\nEXIT A\n','LONGIF.BAS':b'REM X\n'*177+b'IF 1=1 THEN\nREM X\nENDIF\n'+b'REM X\n'*70+b'INPUT A\nEXIT A\n'}
    assert not files.keys()&added.keys();files.update(added);new=build_image(files)
    assert hashlib.sha256(new).hexdigest()==OUT_PIN;out.write_bytes(new);print('PASS deterministic BASIC phase fixture',hashlib.sha256(new).hexdigest())
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('sdk',type=Path);p.add_argument('out',type=Path);a=p.parse_args();main(a.sdk,a.out)
