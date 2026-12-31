"""DOS2l: paired real linked CPU and native C persistence across CRC profiles."""
import argparse,concurrent.futures,hashlib,json,struct,subprocess,tempfile
from pathlib import Path
from package_atlas_dir_glob import profile_source
from atlas_dos_native_check import build
from test_atlas_dos_write_gate import scenario
from test_atlas_file_rpc import ROOT

def compile_fixture(iv,exe,present=0,parallel=0,fault=0):
    lib=iv/'lib/x86_64-linux-gnu/ivl'
    files=['hack_cpu.sv','atlas_instruction_overlay.sv','atlas_cpu_bank.sv','atlas_bank_window.sv','atlas_file_transport.sv','atlas_file_guest_mmio.sv','experimental/atlas_reflected_file_crc.sv','tb_atlas_dos_write_gate.sv']
    subprocess.run([str(iv/'bin/iverilog'),'-B',str(lib),'-g2012','-s','tb_atlas_dos_write_gate',f'-Ptb_atlas_dos_write_gate.CRC_PRESENT={present}',f'-Ptb_atlas_dos_write_gate.CRC_PARALLEL={parallel}',f'-Ptb_atlas_dos_write_gate.CRC_FAULT={fault}','-o',str(exe),*[str(ROOT/'Hardware'/n) for n in files]],check=True)
def compiler_host(host):
    src=[ROOT/'Tools/atlas_file_store_process_fixture.c',*[ROOT/'Software/tools'/n for n in ('atlas_file_store.c','atlas_file_durable.c','atlas_file_journal.c','atlas_file_rpc.c')]]
    subprocess.run(['cc','-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic','-pthread','-I'+str(ROOT/'Software/tools'),*map(str,src),'-lcrypto','-o',str(host)],check=True)
def run_profile(profile,d,iv,vvp,host):
    name,model,present,parallel,fault=profile
    path=d/name;path.mkdir();rom=path/'rom';exe=path/'rtl'
    rom.write_text(''.join(f'{w:04x}\n' for w in struct.unpack('<90112H',model[0])))
    compile_fixture(iv,exe,present,parallel,fault)
    r=scenario(vvp,exe,rom,model[2],host,path/'scenario',hardware_profile=name)
    print('PASS profile',name,r['actual_total_retires'],r['wire_sha256'],flush=True)
    return name,r
def main():
    p=argparse.ArgumentParser();p.add_argument('font',type=Path);p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--report',type=Path);p.add_argument('--jobs',type=int,default=3);p.add_argument('--profiles',nargs='+');a=p.parse_args()
    base=profile_source(a.font,True)
    opts=dict(profile=8,lookup_recheck=True,phase_isolation=True,owner_publish=True,cold_messages=True,file_gate_candidate=True)
    old=build(base,**opts);new=build(base,**opts,file_crc_candidate=True)
    assert hashlib.sha256(old[0]).hexdigest()=='36085093ce8c2d82c814d37d6644e599ccfa1dd01d8787c1e789f3c92f1b0ccf'
    assert new[2]['DOS2L_CRC_DRIVER'][0]==5 and new[3]['common_linked_words']==old[3]['common_linked_words']
    start=(24576+5*8192)*2;end=start+8192*2
    assert old[0][:start]==new[0][:start] and old[0][end:]==new[0][end:],"only private bank5 may change"
    # Exact software-only linked baseline remains the previous pinned ROM.
    preserved_words=(len(old[0])-(end-start))//2
    iv=a.iverilog_root.resolve();vvp=[str(iv/'bin/vvp'),'-M',str(iv/'lib/x86_64-linux-gnu/ivl')]
    profiles=[('software',old,0,0,0),('absent',new,0,0,0),('serial',new,1,0,0),('parallel',new,1,1,0),
              ('bad_cap',new,1,0,1),('bad_count',new,1,0,2),('bad_reply_crc',new,1,0,3)]
    if a.profiles:profiles=[x for x in profiles if x[0] in a.profiles];assert len(profiles)==len(a.profiles)
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);host=d/'host';compiler_host(host)
        # Process isolation avoids a subprocess fork in another thread
        # inheriting a transient flock from an independent test store.
        with concurrent.futures.ProcessPoolExecutor(max_workers=a.jobs) as pool:
            result={};pending={pool.submit(run_profile,p,d,iv,vvp,host):p[0] for p in profiles}
            for f in concurrent.futures.as_completed(pending):
                try:name,r=f.result()
                except Exception:
                    print('PROFILE FAILED',pending[f],flush=True);raise
                result[name]=r
    if a.profiles:
        print(json.dumps(result,indent=2));return
    baseline=result['software']
    for name,r in result.items():
        for k in ('frames','wire_sha256','final_image_sha256','final_generation','native_puts','native_fetches','native_reads','invalid_typed','irq_count','stale_epoch_rejected'):
            assert r[k]==baseline[k],(name,k,r[k],baseline[k])
    for name in ('serial','parallel'):
        q=[x for x in result[name]['rows'] if x['payload']==512][0]
        assert q['total_retires']<50000,(name,q)
        assert result[name]['hardware_counts']['words']==12*(280+60)
    for name in ('software','absent','bad_cap'):
        assert result[name]['hardware_counts']['words']==0,(name,result[name]['hardware_counts'])
    for name in ('bad_count','bad_reply_crc'):
        assert result[name]['hardware_counts']['words']>0
        assert result[name]['software_fallbacks']>0
    report=dict(profiles=result,software_rom=hashlib.sha256(old[0]).hexdigest(),hardware_rom=hashlib.sha256(new[0]).hexdigest(),budget=new[3],unchanged_words_outside_bank5=preserved_words,physical=False)
    print(json.dumps(report,indent=2))
    if a.report:a.report.write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
