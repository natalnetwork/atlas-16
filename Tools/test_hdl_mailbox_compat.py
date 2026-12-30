"""Verilator all-source syntax and exact renamed mailbox hierarchy audit."""
import argparse,re,shutil,subprocess,tempfile,hashlib,json,sys
from concurrent.futures import ThreadPoolExecutor
from collections import Counter
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
HW=ROOT/'Hardware'
AFFECTED=('atlas_hdmi_audio_bridge','atlas_ne2000_bulk_launch_cdc',
          'atlas_ne2000_bulk_stage_cdc','atlas_ne2000_bulk_tx_cdc')
SUITES=('bulk_stage_cdc','bulk_launch_cdc','bulk_tx_cdc',
        'bulk_stage_cdc_frontend','bulk_rx_remote_frontend','bulk_remote_frontend',
        'authorized_remote_frontend')
def summary(name,stdout):
    records=[];count=0;passes=0
    for line in stdout.splitlines():
        if line.startswith('PASS'):
            records.append(line);passes+=1
            # Audio reports "535 checks 512 serialized bits", unlike
            # the other fixtures reporting "checks <N>".
            m=re.search(r'(\d+) checks \d+ serialized bits',line)
            if not m:m=re.search(r'\bchecks (\d+)',line)
            if not m:m=re.search(r'\b(\d+) checks\b',line)
            if m:count+=int(m.group(1))
        elif '$finish called at' in line:
            records.append('$finish called at'+line.split('$finish called at',1)[1])
    assert passes>0,name
    return dict(suite=name,pass_lines=passes,records=len(records),checks=count,
        sha256=hashlib.sha256(('\n'.join(records)+'\n').encode()).hexdigest())

def ledger(entries):
    return dict(schema='atlas-hdl-mailbox-name-paired-v1',
        measurement='Icarus functional PASS and simulated finish times, Yosys generic structural inventory, Tcl mock exact collections; no physical STA',
        total_explicit_rtl_checks=sum(r['checks'] for r in entries),
        suites=sorted(entries,key=lambda r:r['suite']))

def full(a):
    assert a.iverilog_root and a.yosys,'--full requires --iverilog-root and --yosys'
    tool=a.iverilog_root.resolve();libs=tool/'lib/x86_64-linux-gnu/ivl'
    def run(name):
        r=subprocess.run([sys.executable,str(ROOT/'Tools'/f'test_ne2000_{name}.py'),
            '--iverilog-root',str(tool),'--yosys',str(a.yosys.resolve())],capture_output=True,text=True,timeout=420)
        if r.returncode:print(r.stdout,r.stderr);r.check_returncode()
        return summary(name,r.stdout)
    with ThreadPoolExecutor(max_workers=2) as pool:
        rows=list(pool.map(run,SUITES))
    tcl=subprocess.run([sys.executable,str(ROOT/'Tools/test_ne2000_authorized_constraints.py'),'--tclsh',a.tclsh],
        capture_output=True,text=True,timeout=120,check=True)
    rows.append(summary('tcl',tcl.stdout))
    with tempfile.TemporaryDirectory() as td:
        binary=Path(td)/'audio.vvp'
        subprocess.run([str(tool/'bin/iverilog'),'-B',str(libs),'-g2012','-s','tb_atlas_hdmi_audio_bridge',
            '-o',str(binary),*[str(HW/(n+'.sv')) for n in ('atlas_hdmi_audio_bridge','atlas_audio_mailbox','atlas_i2s_tx','tb_atlas_hdmi_audio_bridge')]],check=True)
        r=subprocess.run([str(tool/'bin/vvp'),'-M',str(libs),str(binary)],capture_output=True,text=True,timeout=60,check=True)
        rows.append(summary('audio',r.stdout))
    actual=ledger(rows)
    assert actual==json.loads((ROOT/'Spec/atlas_hdl_mailbox_name_paired_v1.json').read_text()),'paired functional/timing/structural ledger drift'
    print('PASS exact paired ledger',actual['total_explicit_rtl_checks'],'explicit RTL assertions/checks on each side')
    return actual
def main(a):
    # All design sources are parsed, not merely the dependencies lazily
    # loaded by -y. Use the existing native graphics test top to elaborate
    # the real device hierarchy while the four other sources are parsed.
    exp=HW/'experimental'
    top='tb_atlas_native_graphics_present'
    sources=[*sorted(x for x in HW.glob('*.sv') if not x.name.startswith('tb_')),
             *sorted(exp.glob('atlas_*.sv')),exp/(top+'.sv')]
    result=subprocess.run([str(a.verilator.resolve()),'--lint-only','--timing','-Wno-fatal',
        '--top-module',top,f'-I{HW}',*map(str,sources)],capture_output=True,text=True,timeout=180)
    if result.returncode:
        print(result.stdout);print(result.stderr);result.check_returncode()
    warnings=re.findall(r'^%Warning-([^:]+):',result.stderr,re.M)
    print(f'PASS all {len(sources)} selected design/fixture files parse; chosen top elaborates in Verilator; {len(warnings)} nonfatal warnings (not a warning-free lint)')
    print('Warning categories:',dict(sorted(Counter(warnings).items())))
    for n in AFFECTED:
        text=(HW/(n+'.sv')).read_text()
        assert len(re.findall(r'\bmailbox_inst\s*\(',text))==1,n
        assert not re.search(r'\bmailbox\s*\(',text),n
    tcl=list((HW/'ne2000_cdc_fit').glob('*.tcl'))
    py=list((ROOT/'Tools').glob('test_ne2000_*.py'))
    count=0
    for p in tcl+py:
        src=p.read_text()
        assert not re.search(r':mailbox\||(?:[."\x27])mailbox\.(?:[A-Za-z_]|["\x27])',src),p
        count+=len(re.findall(r':mailbox_inst\||(?:[."\x27])mailbox_inst\.(?:[A-Za-z_]|["\x27])',src))
    assert count==180,count
    print(f'PASS {count} explicit renamed hierarchy references; no stale reserved identifier paths')
    # Negative test: restore just one old candidate's name in a disposable
    # copy. Keep the independent new mock hierarchy; its normal endpoints
    # exist, but the wrong selector must fail closed before any exceptions.
    src=HW/'ne2000_cdc_fit'
    profiles=('bulk_stage','bulk_remote_rx','bulk_remote','authorized')
    with tempfile.TemporaryDirectory() as td:
        copy=Path(td)/'constraints';shutil.copytree(src,copy)
        for profile in profiles:
            candidate=copy/f'atlas_ne2000_{profile}_candidate.tcl'
            original=candidate.read_text()
            assert ':mailbox_inst|' in original
            candidate.write_text(original.replace(':mailbox_inst|',':mailbox|',1))
            try:
                result=subprocess.run([a.tclsh,str(src/f'tb_ne2000_{profile}_constraints.tcl'),'stale_instance',str(candidate)],
                    capture_output=True,text=True,timeout=30,check=True)
                assert 'Rejected stale_instance' in result.stdout,(profile,result.stdout,result.stderr)
            finally:candidate.write_text(original)
    print('PASS four stale hierarchy mutants rejected before any timing exceptions')
    if a.full:full(a)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--verilator',type=Path,required=True);p.add_argument('--tclsh',default='tclsh');p.add_argument('--full',action='store_true');p.add_argument('--iverilog-root',type=Path);p.add_argument('--yosys',type=Path);main(p.parse_args())
