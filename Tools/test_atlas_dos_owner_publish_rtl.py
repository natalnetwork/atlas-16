"""Synchronous CPU/store/protected-bank acceptance for native owner gate."""
import argparse,json,re,struct,subprocess,tempfile
from pathlib import Path
from atlas_dos_native_owner_publish import build
from package_atlas_dir_glob import profile_source
from atlasfs import build_image,parse_image
from test_atlas_dos_metadata import header
from test_atlas_dos_snapshot import record
ROOT=Path(__file__).resolve().parents[1]
def simulate(raw,l,rows,tool,*,crc_observe=False,crc_present=False,crc_fault=0):
    lib=tool/'lib/x86_64-linux-gnu/ivl';cc=[str(tool/'bin/iverilog'),'-B',str(lib)];vm=[str(tool/'bin/vvp'),'-M',str(lib)]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);(d/'rom').write_text(''.join(f'{w:04x}\n' for w in struct.unpack(f'<{len(raw)//2}H',raw)))
        with (d/'vectors').open('w') as f:
            f.write(str(len(rows))+'\n')
            for k,n,sel,owner,mode in rows:
                im=build_image({f'F{i:03}.BIN':bytes([i&255])*(i%9) for i in range(n)});es=parse_image(im).entries
                f.write(f'{k} {n} {sel} {owner} {mode}\n'+' '.join(f'{x:04x}' for x in header(im))+'\n')
                f.write(' '.join(f'{w:04x}' for i,e in enumerate(es) for w in record(e,i))+'\n')
        names=('hack_cpu.sv','atlas_instruction_overlay.sv','atlas_cpu_bank.sv','atlas_bank_window.sv','tb_atlas_dos_owner_publish.sv')
        files=[str(ROOT/'Hardware'/n) for n in names]
        if crc_present:files += [str(ROOT/'Hardware/experimental'/n) for n in ('atlas_crc32_experiment.sv','atlas_crc32_mmio.sv')]
        parameters=[f'-Ptb_atlas_dos_owner_publish.{k}={int(v)}' for k,v in (('CRC_OBSERVE',crc_observe),('CRC_PRESENT',crc_present),('CRC_FAULT',crc_fault))] if crc_observe else []
        subprocess.run(cc+['-g2012','-s','tb_atlas_dos_owner_publish',*parameters,'-o',str(d/'tb')]+files,check=True,capture_output=True,text=True)
        args=dict(entry='DOS1D_APP_BOUNDARY',return_='KEY_POLL',read='APP_READ',commit='APP_COMMIT',timer='TIMER_ISR',stop='DOS_OWNER_STOP',phase='BP_PHASE_TRAP',restore='SHELL_APP_RESTORE',restore_done='DOS_OWNER_AFTER_RESTORE',qentry='DOS1D_CALL_QUERY',qreturn='DOS1D_AFTER_QUERY',toggle='SHELL_APP_TOGGLE')
        if crc_observe:args['crc_soft']='WIDE_CHECK_CRC_SOFTWARE'
        return subprocess.run(vm+[str(d/'tb'),f'+rom={d/"rom"}',f'+fixture={d/"vectors"}']+[f'+{a.rstrip("_")}={l[b][1]}' for a,b in args.items()],capture_output=True,text=True,timeout=500)
def mutations(raw,l,tool,*,crc_observe=False,crc_present=False):
    original=list(struct.unpack('<90112H',raw));off=lambda n:l[n][1]+(l[n][0] or 0)*8192
    def skip_seq(pattern,lo,hi,n=None):
        found=[i for i in range(lo,hi) if original[i:i+len(pattern)]==pattern];assert found and (n is None or len(found)==n),(pattern,found)
        words=original[:]
        for i in found:words[i+len(pattern)-1]=58128
        return words
    trap=l['OVERLAY_GATE_META_CORRUPT'][1]
    high=skip_seq([3528,64528,3611,62672,trap,58117],off('DOS1D_APP_CHECK'),off('APP_COMMIT'),2)
    crc=original[:];p=off('APP_CRC_DONE');assert crc[p+5]==crc[p+11]==58117;crc[p+5]=crc[p+11]=58128
    commit=original[:];p=off('APP_COMMIT');assert commit[p+14]==3341 and commit[p+16]==3254;commit[p+14],commit[p+16]=commit[p+16],commit[p+14]
    mode=original[:];n=0
    for p in range(49152,57344-5):
        if original[p:p+4]==[3529,64528,2805,62672] and original[p+5]==58117:mode[p+5]=58128;n+=1
    assert n==17,n
    revoke=original[:];p=off('APP_GRANT_CLEAR_SHARED')-2;assert revoke[p]==58114 and revoke[p-1]==l['APP_GRANT_NO_REVOKE'][1];revoke[p]=60039
    toggle=original[:];p=off('SHELL_APP_TOGGLE');assert toggle[p+8:p+10]==[3254,60040];toggle[p+9]=60048
    cases=[('owner high-water comparison',high,3,'denied grant never ready'),('CRC comparison',crc,8,'denied grant never ready'),('status-last commit ordering',commit,0,'mounted prepared'),('owner mode comparison',mode,18,'wrong mode denies native query'),('owner teardown',revoke,0,'authority cleared'),('mode toggle revocation',toggle,19,'actual toggle revokes marker')]
    for name,words,k,why in cases:
        p=simulate(struct.pack('<90112H',*words),l,[(k,5,1,7,2)],tool,crc_observe=crc_observe,crc_present=crc_present)
        # A compiling mutant is rejected at the exact violated invariant.
        # The CRC-aware fixture also rejects an otherwise-denied operation
        # performing extra CRC sessions before its forbidden publication.
        expected=[why]+(['exact CRC checks and cleared device session'] if crc_observe and name in ('owner high-water comparison','CRC comparison') else [])
        assert p.returncode!=0 and any(msg in p.stdout+p.stderr for msg in expected),(name,p.returncode,p.stdout[-1000:],p.stderr[-1000:]);print('PASS rejected RTL machine-code mutant:',name,flush=True)
def main(font,tool,report,mutants=False,cold_profile=False):
    if cold_profile:
        from atlas_dos_native_check import build as native
        raw,_,l,_,_=native(profile_source(font,True),profile=8,lookup_recheck=True,phase_isolation=True,owner_publish=True,cold_messages=True)
    else:raw,_,l,_,_=build(profile_source(font,True))
    if mutants:mutations(raw,l,tool);return
    rows=[(0,1,1,1,2),(0,5,0,2,1),(0,256,2,65535,2)]+[(k,0 if k==17 else 5,1,7,2) for k in range(1,18)]+[(18,5,3,7,2),(19,5,1,7,2),(20,5,2,7,1)]
    p=simulate(raw,l,rows,tool);print(p.stdout,end='');print(p.stderr,end='');p.check_returncode()
    m=re.search(r'PASS DOS1f4b2b owner gate (\d+) cases, (\d+) positive, (\d+) checks, (\d+) retires, (\d+) reads, (\d+) IRQs, (\d+) cold selector requests',p.stdout);assert m
    data=dict(zip('cases positive checks retires reads irqEntries coldSelectorRequests'.split(),map(int,m.groups())));data['rows']=[list(map(int,x.split()[1:])) for x in p.stdout.splitlines() if x.startswith('OWNER ')]
    if report:report.write_text(json.dumps(data,indent=2)+'\n')
    else:assert data==json.loads((ROOT/'Spec/atlas_dos1f4_owner_publish_cycles_v1.json').read_text())['rtl']
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('font',type=Path);p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--cold-profile',action='store_true');g=p.add_mutually_exclusive_group();g.add_argument('--report',type=Path);g.add_argument('--mutations',action='store_true');a=p.parse_args();main(a.font,a.iverilog_root.resolve(),a.report,a.mutations,a.cold_profile)
