"""Focused independent-oracle rejection of wire codec regressions."""
import os,resource,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main():
    source=(ROOT/'Software/tools/atlas_ne2000_host_driver.c').read_text()
    mutants=[
      ('drop third word on write','if(width>first+32)words[word+2]|=(uint32_t)(value>>(first+32));','if(0)words[word+2]|=(uint32_t)(value>>(first+32));'),
      ('drop third word on read','if(width>first+32)value|=(uint64_t)words[word+2]<<(first+32);','if(0)value|=(uint64_t)words[word+2]<<(first+32);'),
      ('missing read mask','if(width<64)value&=(UINT64_C(1)<<width)-1;\n    return value;','return value;'),
      ('incorrect little-endian first shift','uint64_t value=words[word]>>shift;','uint64_t value=words[word]<<(shift%32);'),
      ('overwriting adjacent packed fields','words[word]|=(uint32_t)(value<<shift);','words[word]=(uint32_t)(value<<shift);'),
      ('ignoring reserved response bits','if(!w||!r||w[5]>>26)return ATLAS_NE_INVALID;','if(!w||!r)return ATLAS_NE_INVALID;'),
      ('allow reserved admin result','if(!w||!r||w[12]>>13||get_bits(w,136,2)==3)return ATLAS_NE_INVALID;','if(!w||!r||w[12]>>13)return ATLAS_NE_INVALID;'),
    ]
    resource.setrlimit(resource.RLIMIT_CORE,(0,0))
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);src=d/'mutant.c';exe=d/'test'
        for name,a,b in mutants:
            assert source.count(a)==1,name
            src.write_text(source.replace(a,b,1))
            subprocess.run(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-I',str(ROOT/'Software/tools'),
                '-fsanitize=address,undefined','-fno-omit-frame-pointer','-no-pie',
                str(ROOT/'Tools/test_atlas_ne2000_codec_perf.c'),str(src),'-o',str(exe)],check=True)
            test=subprocess.run([str(exe)],capture_output=True,text=True,cwd=d,timeout=10,
                                env={**os.environ,'ASAN_OPTIONS':'detect_leaks=0'})
            assert test.returncode!=0 and ('failed at line' in test.stderr or 'runtime error:' in test.stderr or 'ERROR: AddressSanitizer' in test.stderr),(name,test)
            print('REJECTED',name)
    print('PASS 7 targeted native codec mutants rejected')
if __name__=='__main__':main()
