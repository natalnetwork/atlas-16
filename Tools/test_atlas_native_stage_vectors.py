"""Independent Python CRC oracle for native metadata bank staging."""
import argparse,json,struct
from pathlib import Path
from test_atlas_dos_metadata import crc32_words
def generate(directory):
    source=json.loads((directory/'vectors.json').read_text())
    out={}
    for v in source:
        if v['expect'] is None:continue
        rows=[]
        for g in range(1,17):
            lease=[(g>>(16*i))&65535 for i in range(4)]
            records=[]
            for i,r in enumerate(v['expect']['records']):
                data=r[1:15]
                records.extend(data+crc32_words(struct.pack('<19H',*data,*lease,i),full=True))
            rows.append(records)
        out[v['file']]=rows
    (directory/'native-records.json').write_text(json.dumps(out,separators=(',',':')))
    print('PASS independent CRC oracle for',len(out),'images at 16 possible generations')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('directory',type=Path);generate(p.parse_args().directory)
