"""Generate independent Python AtlasFS codec vectors for JS metadata proof."""
import argparse,hashlib,json,random,struct
from pathlib import Path
from atlasfs import build_image,parse_image,sum16

def oracle(raw):
    v=parse_image(raw);w=struct.unpack_from('<11H',raw)
    records=[list(struct.unpack_from('<16H',raw,512+i*32)) for i in range(len(v.entries))]
    return dict(header=[w[4],w[6],w[7],w[8],w[9]],records=records,cache=[n for r in records for n in r[1:10]])
def recalc(b):
    h=struct.unpack_from('<11H',b)
    if 1<=h[6]<=16 and (h[6]+1)*512<=len(b):
        struct.pack_into('<H',b,18,sum16(b[512:(h[6]+1)*512]))
    struct.pack_into('<H',b,20,0)
    struct.pack_into('<H',b,20,(-sum16(b[:512]))&65535)
def main(disk,alt,out):
    out.mkdir(parents=True,exist_ok=True)
    valid=[('SDK32',disk.read_bytes()),('alternate',alt.read_bytes()),('empty',build_image({})),
           ('full',build_image({f'F{i:03}.BIN':bytes((x+i)&255 for x in range(i%9)) for i in range(256)})),
           ('boundaries',build_image({'A':b'','B.TXT':b'a','C'*16:bytes(512),'D.BIN':bytes(513),'Z':bytes(65537)}))]
    rng=random.Random(218)
    for i in range(12):
        valid.append((f'random-{i}',build_image({f'N{j:03}.TXT':rng.randbytes(rng.randrange(0,1000)) for j in range(rng.randrange(0,65))})))
    rows=[]
    for name,raw in valid:
        p=out/(name+'.img');p.write_bytes(raw)
        rows.append(dict(file=p.name,pin=hashlib.sha256(raw).hexdigest(),expect=oracle(raw)))
    base=valid[4][1]
    # Recalculate checksums after field mutation to distinguish format
    # validation from checksum-only rejection.
    cases=[(0,0x4444),(2,0),(3,2),(4,2),(5,2),(6,2),(7,257),(8,1),(11,1),
           (256,2),(257,0),(257,17),(258,0x0061),(259,65),(265,1),(266,1),(267,1),(268,1),(270,1),(271,1),
           (272+10,1),(272+11,0),(272+12,513),(272+13,1),(272+15,1),(272+2,0x0041),
           (256+5*16,1)]
    for i,(off,value) in enumerate(cases):
        b=bytearray(base);struct.pack_into('<H',b,off*2,value);recalc(b)
        try:parse_image(b)
        except ValueError:pass
        else:raise AssertionError(('oracle accepted semantic invalid',off,value))
        p=out/f'invalid-{i}.img';p.write_bytes(b);rows.append(dict(file=p.name,pin=hashlib.sha256(b).hexdigest(),expect=None))
    # File content/padding corruption is deliberately not metadata failure.
    # Host independent content pin authenticates exact bytes, not file semantics.
    b=bytearray(base);b[2*512+1]^=1
    try:parse_image(b)
    except ValueError:pass
    else:raise AssertionError('file corruption not detected by full Python parser')
    p=out/'file-data-corrupt.img';p.write_bytes(b);rows.append(dict(file=p.name,pin=hashlib.sha256(b).hexdigest(),expect=oracle(base),metadata_only=True))
    (out/'vectors.json').write_text(json.dumps(rows,indent=2)+'\n')
    print('PASS Python codec vectors',len(rows),'valid metadata',sum(r['expect'] is not None for r in rows))
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('disk',type=Path);p.add_argument('alt',type=Path);p.add_argument('out',type=Path);a=p.parse_args();main(a.disk,a.alt,a.out)
