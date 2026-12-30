"""Independent actual app-load media fixtures for proof boundary tests."""
import argparse,hashlib,json,struct
from pathlib import Path
from atlasfs import build_image,parse_image
from test_atlas_mount_metadata import oracle
SDK_PIN='3310e5f00160be81514cc9757e129400f7b84ba7c2c63678e94fcde9a41f4f51'
OUT_PIN='c82125cbe78fd7fc9490a2e790b13657918f11557234a7fb1c3db3f7731c58de'
def generate(sdk,out):
    raw=sdk.read_bytes();assert hashlib.sha256(raw).hexdigest()==SDK_PIN
    files={e.name:e.data for e in parse_image(raw).entries};src=files['COUNTER.ATX'];words=struct.unpack(f'<{len(src)//2}H',src)
    assert words[:4]==(21569,13144,3,24) and len(src)==24+4*words[4]
    # Reach maximum native input size by adding unreachable but valid
    # PUSH 0 instructions after the existing event program.
    mx=bytearray(src+b'\x01\x00\x00\x00'*(1018-words[4]));struct.pack_into('<H',mx,8,1018);assert len(mx)==4096
    big=bytearray(mx+b'\x01\x00\x00\x00');struct.pack_into('<H',big,8,1019)
    hdr=bytearray(src);struct.pack_into('<H',hdr,20,1)
    files.update({'MAXAPP.ATX':bytes(mx),'TOOBIG.ATX':bytes(big),'BADHDR.ATX':bytes(hdr),'PADBAD.ATX':src,'SUMBAD.ATX':src})
    valid=build_image(files);expected=oracle(valid);raw=bytearray(valid)
    def filename(r):return b''.join(struct.pack('<H',w) for w in r[2:10])[:r[1]].decode()
    r=next(r for r in expected['records'] if filename(r)=='PADBAD.ATX');pad=r[10]*512+r[12];assert raw[pad:pad+4]==b'\0'*4
    # Preserve the additive checksum but violate the canonical pad.
    struct.pack_into('<HH',raw,pad,1,65535)
    r=next(r for r in expected['records'] if filename(r)=='SUMBAD.ATX');raw[r[10]*512+26]^=1
    try:parse_image(raw)
    except ValueError:pass
    else:raise AssertionError('full parser accepted corrupt files')
    p=out/'app-boundaries.img';pin=hashlib.sha256(raw).hexdigest();assert pin==OUT_PIN;p.write_bytes(raw)
    rows=json.loads((out/'vectors.json').read_text());assert all(v['file']!=p.name for v in rows)
    rows.append(dict(file=p.name,pin=pin,expect=expected,metadata_only=True));(out/'vectors.json').write_text(json.dumps(rows,indent=2)+'\n')
    print('PASS independent max/corrupt app fixture',pin,len(expected['records']))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('sdk',type=Path);p.add_argument('out',type=Path);a=p.parse_args();generate(a.sdk,a.out)
