"""C codec deliberately weakened variants, using isolated regular-file fixtures."""
import struct,subprocess,tempfile
from pathlib import Path
from test_atlas_app_state_codec import cases,ROOT
def main():
    src=ROOT/'Software/tools';code=(src/'atlas_app_state_codec.c').read_text()
    all_cases=cases()
    bad=[(i,s) for i,s,p,_ in all_cases if p is None]
    raw=b''.join(struct.pack('<HH',len(i),len(s))+i+s for i,s in bad)
    changes=[
       ('wrong executable allowed','if(!p)return fail(AASC_IMAGE);','if(!p)p=&profiles[image_size==4096?2:0];'),
       ('pool drift allowed','if(word(m,p->pool_offset+i)!=(uint16_t)(uint8_t)p->pool[i])return fail(AASC_LAYOUT);',
        'if(word(m,p->pool_offset+i)>65535u)return fail(AASC_LAYOUT);'),
       ('cache value not checked','if(ready[i] && value[i]!=sw(word(m,6+i)))return fail(AASC_CACHE);',
        'if(ready[i] && value[i]>9999)return fail(AASC_CACHE);'),
       ('cache status not checked','if(flag[i] && ((flag[i]<0)!=(ready[i]!=0)))return fail(AASC_CACHE);',
        'if(flag[i] && flag[i]>2)return fail(AASC_CACHE);'),
       ('dangling parent admitted','if(!p||p>1999)return fail(AASC_RELATION);','if(p>1999)return fail(AASC_RELATION);'),
       ('absent child bytes admitted','if(!f) {if(w)return fail(AASC_RANGE);}','if(!f) {if(w>0u&&w<1u)return fail(AASC_RANGE);}')
    ]
    # Remove the pool check without introducing a tautological compiler
    # warning: the loop body remains valid but no longer compares words.
    changes[1]=(changes[1][0],changes[1][1],'(void)word(m,p->pool_offset+i);')
    changes[-1]=(changes[-1][0],changes[-1][1],'if(!f) {(void)w;}')
    with tempfile.TemporaryDirectory() as td:
        d=Path(td)
        for k,(name,old,new) in enumerate(changes):
            assert code.count(old)==1,name
            s=d/f'm{k}.c';s.write_text(code.replace(old,new));x=d/f'm{k}'
            subprocess.run(['cc','-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic','-I'+str(src),str(s),str(ROOT/'Tools/test_atlas_app_state_codec.c'),'-lcrypto','-o',str(x)],check=True)
            result=subprocess.check_output([str(x)],input=raw,timeout=60).decode().splitlines()
            assert len(result)==len(bad) and any(row.startswith('0 ') for row in result),name
            print('PASS compiling mutation rejected:',name)
if __name__=='__main__':main()
