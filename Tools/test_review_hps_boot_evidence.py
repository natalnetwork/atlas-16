#!/usr/bin/env python3
"""Archive/boot evidence gates; synthetic tests never authorize a board."""
from pathlib import Path
import io,json,subprocess,sys,tarfile,tempfile
from test_hps_ddr_reservation import fixture
ROOT=Path(__file__).resolve().parents[1]
AUDIT=ROOT/'Tools/review_hps_boot_evidence.py'
def make_archive(path,folder,defect):
    folder.mkdir();dt=folder/'device-tree';fixture(dt,'no_owner' if defect=='no_owner' else None)
    (dt/'model').write_bytes(b'Terasic DE10-Nano\0')
    (dt/'compatible').write_bytes(b'terasic,de10-nano\0')
    (folder/'identity-and-state.txt').write_text('kind=synthetic-fixture\narch=armv7l\nkernel=fixture\nmodel=Terasic DE10-Nano\ncompatible=terasic,de10-nano\nmemory-related command line: mem=511M memmap=513M$511M\nMemTotal: 520000 kB\n\nFPGA bridge/manager state (read only):\nf2sdram: enabled\n')
    if defect=='r1':
        chosen=dt/'chosen';chosen.mkdir();(chosen/'atlas16,boot-profile').write_bytes(b'diagnostic-ddr-v1\0')
        ident=folder/'identity-and-state.txt';text=ident.read_text()
        ident.write_text(text.replace('FPGA bridge/manager state (read only):','root-profile=diagnostic-ddr-v1\nboot-id=12345678-1234-1234-1234-123456789abc\nmister-process-count=0\nmenu-rbf-sha256='+'a'*64+'\nFPGA bridge/manager state (read only):'))
    ram='00000000-1fefffff : System RAM\n30000000-37ffffff : reserved\n'
    if defect=='overlap':ram='00000000-3fffffff : System RAM\n  30000000-37ffffff : reserved\n'
    if defect=='zero':ram='00000000-00000000 : System RAM\n00000000-00000000 : reserved\n'
    (folder/'iomem-memory.txt').write_text(ram)
    (folder/'boot-memory.txt').write_text('Synthetic fixture; no real boot log.\n')
    if defect=='wrong_board':(dt/'model').write_bytes(b'other\0');(dt/'compatible').write_bytes(b'other,board\0')
    with tarfile.open(path,'w:gz') as z:
        z.add(folder,arcname='atlas16-boot-evidence')
        if defect=='symlink':
            info=tarfile.TarInfo('atlas16-boot-evidence/device-tree/link');info.type=tarfile.SYMTYPE;info.linkname='/etc/passwd';z.addfile(info)
        if defect=='traversal':
            info=tarfile.TarInfo('atlas16-boot-evidence/../../escape');info.size=1;z.addfile(info,io.BytesIO(b'x'))
        if defect=='duplicate':
            z.add(folder/'boot-memory.txt',arcname='atlas16-boot-evidence/boot-memory.txt')
def main():
    cases=[None,'r1','no_owner','overlap','zero','wrong_board','symlink','traversal','duplicate']
    with tempfile.TemporaryDirectory() as d:
        for i,defect in enumerate(cases):
            folder=Path(d)/str(i);archive=Path(d)/f'{i}.tar.gz';make_archive(archive,folder,defect)
            p=subprocess.run([sys.executable,str(AUDIT),str(archive)],capture_output=True,text=True)
            valid=defect in (None,'r1','no_owner','overlap','zero')
            assert (p.returncode==0)==valid,(defect,p.stdout,p.stderr)
            if valid:
                j=json.loads(p.stdout);assert j['physical_access_allowed'] is False and j['kind']=='synthetic-fixture'
                assert j['dt_window_review_passed']==(defect!='no_owner')
                assert j['candidate_excluded_from_system_ram']==(True if defect in (None,'r1') else False if defect=='overlap' else None)
                assert j['iomem_visible']==(defect!='zero')
                if defect=='r1':
                    assert j['root_profile']=='diagnostic-ddr-v1' and j['dt_profile']=='diagnostic-ddr-v1' and j['boot_id']=='12345678-1234-1234-1234-123456789abc' and j['mister_process_count']==0 and j['menu_rbf_sha256']=='a'*64

            else:assert 'FAIL' in p.stderr
    print(f'PASS boot evidence archive review {len(cases)} synthetic fixtures')
if __name__=='__main__':main()
