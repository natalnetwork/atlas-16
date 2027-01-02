"""Compiling typed receiver mutations; only synthetic regular-file test data."""
import argparse,os,subprocess,sys,tempfile
from pathlib import Path
from atlas_atx3_banked import ROOT
def main():
    p=argparse.ArgumentParser();p.add_argument('sheet',type=Path);p.add_argument('db',type=Path);p.add_argument('db2',type=Path);x=p.parse_args()
    source=(ROOT/'Software/tools/atlas_office_ingest.c').read_text()
    changes=[
        ('stale grant admitted','uint16_t c=atlas_doc_capture_check_live(s->capture,g,r);',
         'uint16_t c=FWR_OK;(void)g;(void)r;'),
        ('offset replay admitted','if(offset!=s->received)return FWR_BAD_OFFSET;',
         '(void)offset;'),
        ('early seal processed','if(s->received!=s->image_size+s->state_size)return failure(FWR_INCOMPLETE);',
         '(void)s->received;'),
        ('malformed final not sticky','if(result.code!=FWR_OK){revoke(s);return result;}',
         'if(result.code!=FWR_OK)return result;'),
        ('unsealed bytes observable','if(s->phase!=SEALED)return FWR_INCOMPLETE;\n    return atlas_doc_capture_read',
         'if(s->phase!=SEALED){if(out&&bytes<=sizeof s->raw)memcpy(out,s->raw,bytes);return FWR_OK;}\n    return atlas_doc_capture_read'),
        ('unknown profile accepted','default:return FWR_INVALID_REQUEST;',
         'default:ni=4088;ns=260;break;')
    ]
    with tempfile.TemporaryDirectory() as td:
        for i,(name,old,new) in enumerate(changes):
            assert source.count(old)==1,name
            path=Path(td)/f'm{i}.c';path.write_text(source.replace(old,new))
            r=subprocess.run([sys.executable,str(ROOT/'Tools/test_atlas_office_ingest.py'),str(x.sheet),str(x.db),str(x.db2)],
                env={**os.environ,'ATLAS_OFFICE_INGEST_SOURCE':str(path)},capture_output=True,text=True,timeout=60)
            assert r.returncode!=0 and 'AssertionError' in r.stderr,(name,r.stdout,r.stderr)
            print('PASS compiling mutation rejected:',name)
if __name__=='__main__':main()
