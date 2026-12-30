"""Generate independent bounded file payloads on actual SDK32 app media."""
import argparse,hashlib,json,random
from pathlib import Path
from atlasfs import build_image,parse_image
from test_atlas_mount_metadata import oracle
OUT_PIN='036a1a62bfc302162810453c1f44383ef1e1f4300c18b51f3dbda6b5878d32ca'
SDK_PIN='3310e5f00160be81514cc9757e129400f7b84ba7c2c63678e94fcde9a41f4f51'
def generate(sdk,out):
    raw=sdk.read_bytes();assert hashlib.sha256(raw).hexdigest()==SDK_PIN
    files={e.name:e.data for e in parse_image(raw).entries}
    rng=random.Random(219)
    for n in (0,1,511,512,513,4096,4097):
        name=f'FILE{n}.BIN';assert name not in files;files[name]=rng.randbytes(n)
    image=build_image(files);expected=oracle(image)
    assert {e.name:e.data for e in parse_image(image).entries}==files
    pin=hashlib.sha256(image).hexdigest();assert pin==OUT_PIN
    p=out/'file-boundaries.img';p.write_bytes(image)
    rows=json.loads((out/'vectors.json').read_text())
    rows=[r for r in rows if r['file']!=p.name]
    rows.append(dict(file=p.name,pin=pin,expect=expected))
    (out/'vectors.json').write_text(json.dumps(rows,indent=2)+'\n')
    print('PASS independent bounded file fixtures',pin,len(expected['records']))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('sdk',type=Path);p.add_argument('out',type=Path);a=p.parse_args();generate(a.sdk,a.out)
