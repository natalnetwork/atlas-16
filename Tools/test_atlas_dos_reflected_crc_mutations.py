"""Compiling native driver mutations with matching real CPU controls."""
import argparse,concurrent.futures,subprocess,tempfile,struct
from pathlib import Path
from package_atlas_dir_glob import profile_source
from atlas_dos_native_check import build
import atlas_dos_reflected_crc as C
from test_atlas_dos_reflected_crc_faults import case
from test_atlas_dos_reflected_crc import compiler_host

def once(s,a,b):
    if s.count(a)!=1:raise ValueError((a,s.count(a)))
    return s.replace(a,b,1)
def variants(source):
    opts=dict(profile=8,lookup_recheck=True,phase_isolation=True,owner_publish=True,cold_messages=True,file_gate_candidate=True,file_crc_candidate=True)
    base=build(source,**opts);rows=[]
    # Distinct exact instruction mutations; each variant compiles and
    # reaches the relevant real linked CPU/C test.
    mutations=(
      ('idle proof before start','unverified-initial-idle',5,
       C.put(C.CTRL,0)+C.check_ne(C.STATUS,0,C.TRAP)+C.is_cap(C.TRAP)+C.move([C.MODE],[C.CTRL]),
       C.put(C.CTRL,0)+C.is_cap(C.TRAP)+C.move([C.MODE],[C.CTRL]),'idle-before-start'),
      ('poll timeout','bounded-busy-fallback',6,
       f'@{C.POLL}\nMD=M-1\n@DOS2L_CRC_POLL\nD;JGT\n',
       f'@{C.POLL}\nMD=M-1\n@DOS2L_CRC_POLL\n0;JMP\n','bounded-request-submitted'),
      ('request CRC endian','normal-exact',0,
       C.move([C.OUTLO,C.OUTHI],[4376,4377]),C.move([C.OUTHI,C.OUTLO],[4376,4377]),'request-byte-exact'),
      ('reply CRC high comparison','wire-crc-bit-flip',0,
       C.branch_equal(C.OUTHI,4441,'DOS2L_CRC_FALLBACK'),
       '', 'wire-crc-rejected'),
      ('reply idle proof after result','unverified-reply-idle-after-real-commit',7,
       C.branch_equal(C.STATUS,C.EXPECTED,C.RECOVER)+C.put(C.CTRL,0)+C.check_ne(C.STATUS,0,C.TRAP)+C.is_cap(C.TRAP),
       C.branch_equal(C.STATUS,C.EXPECTED,C.RECOVER)+C.put(C.CTRL,0)+C.is_cap(C.TRAP),'reply-idle-fail-stop'),
      ('revoke cannot become fallback','revoke-during-crc',0,
       C.label(C.RECOVER)+C.put(C.CTRL,0)+C.check_ne(C.STATUS,0,C.TRAP)+C.is_cap(C.TRAP)+C.jump('DOS2L_CRC_FALLBACK'),
       C.label(C.RECOVER)+C.put(C.CTRL,0)+C.check_ne(C.STATUS,0,C.TRAP)+C.jump('DOS2L_CRC_FALLBACK'),'revoked-crc-trap'),
    )
    for name,test,fault,a,b,tag in mutations:
        old=C.driver
        def mutant(_old=old,_a=a,_b=b):return once(_old(),_a,_b)
        C.driver=mutant
        try:
            model=build(source,**opts);assert model[0]!=base[0];rows.append((name,test,fault,model,tag))
        finally:C.driver=old
    return base,rows

def run_one(row,base,iv,vvp,host,d):
    name,test,fault,model,tag=row
    for role,img in [('control',base),('mutant',model)]:
        path=d/role;path.mkdir();rom=path/'rom';rom.write_text(''.join(f'{w:04x}\n' for w in struct.unpack('<90112H',img[0])))
        if role=='control':case(test,fault,iv,vvp,rom,img[2],host,path/'case')
        else:
            try:case(test,fault,iv,vvp,rom,img[2],host,path/'case')
            except AssertionError as e:
                assert tag in str(e),(name,tag,e)
            else:raise AssertionError(('mutation survived',name))
    print('PASS rejected compiling native CRC driver mutant:',name,flush=True)
    return name

def main():
    p=argparse.ArgumentParser();p.add_argument('font',type=Path);p.add_argument('--iverilog-root',required=True,type=Path);a=p.parse_args()
    base,rows=variants(profile_source(a.font,True));iv=a.iverilog_root.resolve();vvp=[str(iv/'bin/vvp'),'-M',str(iv/'lib/x86_64-linux-gnu/ivl')]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);host=d/'host';compiler_host(host)
        # Process isolation keeps each synthetic file lock private.
        paths=[d/f'case{i}' for i in range(len(rows))]
        for path in paths:path.mkdir()
        with concurrent.futures.ProcessPoolExecutor(max_workers=2) as pool:
            result=[f.result() for f in [pool.submit(run_one,r,base,iv,vvp,host,paths[i]) for i,r in enumerate(rows)]]
        assert len(result)==len(rows)
    print('PASS',len(rows),'compiled driver mutants with matching controls')
if __name__=='__main__':main()
