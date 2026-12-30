"""Reproduce ARM code-size and dynamic QEMU one-instruction TB profiles.
No network, MMIO or physical Cortex-A9 cycle claim."""
import argparse,hashlib,json,re,subprocess,tempfile
from pathlib import Path
from ne2000_host_test_target import ARM_FLAGS,verify_arm_executable
ROOT=Path(__file__).resolve().parents[1]
BASE_SHA='61506bed14ceacfc84579952072b9692d82e20f5c598875c9bdec0bdbb4d7de4'
BASE_COMMIT='fe4241b8a8d8bfe4d80e360a963a340b365bbb9e'
PATH='Software/tools/atlas_ne2000_host_driver.c'
FUNCS={'encode':'atlas_ne_packet_encode','request_decode':'atlas_ne_packet_decode',
       'response_decode':'atlas_ne_packet_response_decode','key_decode':'atlas_ne_admin_key_decode',
       'reply_decode':'atlas_ne_admin_reply_decode','invalid_encode':'atlas_ne_packet_encode',
       'invalid_request':'atlas_ne_packet_decode','invalid_response':'atlas_ne_packet_response_decode',
       'invalid_key':'atlas_ne_admin_key_decode','invalid_reply':'atlas_ne_admin_reply_decode'}
def sha(data):return hashlib.sha256(data).hexdigest()
def profile(cc,nm,objdump,qemu,src,work):
    exe=work/'wire-test'
    flags=['-std=c11','-O2','-Wall','-Wextra','-Werror','-fno-common',*ARM_FLAGS]
    subprocess.run([cc,*flags,'-I',str(ROOT/'Software/tools'),str(ROOT/'Tools/test_atlas_ne2000_codec_perf.c'),str(src),'-o',str(exe)],check=True)
    verify_arm_executable(exe)
    print(subprocess.check_output([qemu,'-cpu','cortex-a9',str(exe)],text=True),end='')
    symbols={}
    for line in subprocess.check_output([nm,'-S','--defined-only',str(exe)],text=True).splitlines():
        p=line.split()
        if len(p)==4:
            addr,size,typ,name=p
            if name in set(FUNCS.values())|{'atlas_perf_begin','atlas_perf_end','put_bits','get_bits'} or name.startswith(('put_bits.','get_bits.')):
                symbols[name]=(int(addr,16),int(size,16))
    assert set(FUNCS.values())|{'atlas_perf_begin','atlas_perf_end'}<=symbols.keys()
    disasm=subprocess.check_output([objdump,'-d',str(exe)],text=True)
    sections={};segments=[]
    for name in sorted(set(FUNCS.values())|{n for n in symbols if n.startswith(('get_bits','put_bits'))}):
        match=re.search(r'(?m)^([0-9a-f]+) <'+re.escape(name)+r'>:\n(.*?)(?=\n[0-9a-f]+ <|\Z)',disasm,re.S)
        assert match,name
        rows=[x for x in match.group(2).splitlines() if re.match(r'^\s*[0-9a-f]+:\s',x)]
        # Bytes from ELF symbol length, separate static count from traces.
        sections[name]=dict(symbol_bytes=symbols[name][1],disassembly_rows=len(rows))
        segments.append(f'{name} (ELF symbol bytes {symbols[name][1]}):\n'+"\n".join(rows))
    (work/'disassembly.txt').write_text(disasm)
    log=work/'trace.log'
    result=subprocess.check_output([qemu,'-cpu','cortex-a9','-one-insn-per-tb','-d','exec,nochain','-D',str(log),str(exe),'profile'],text=True)
    outputs=[x.split()[1:] for x in result.splitlines() if x.startswith('PROFILE ')]
    assert len(outputs)==25
    begin,bsize=symbols['atlas_perf_begin'];end,esize=symbols['atlas_perf_end']
    expr=re.compile(r'^Trace\s+\d+:\s+\S+\s+\[[0-9a-f]+/([0-9a-f]+)/[0-9a-f]+/[0-9a-f]+\]')
    active=None;traces=[]
    with log.open() as f:
        for line in f:
            m=expr.match(line)
            if not m:continue
            pc=int(m[1],16)
            if pc==begin:
                assert active is None
                active=[]
            elif pc==end:
                assert active is not None
                traces.append(active);active=None
            elif active is not None and not begin<=pc<begin+bsize:
                active.append(pc)
    assert active is None and len(traces)==len(outputs),(len(traces),len(outputs))
    rows=[]
    for (operation,value,status,result),pcs in zip(outputs,traces):
        target=FUNCS[operation];addr,size=symbols[target]
        assert pcs.count(addr)==1,(operation,pcs.count(addr))
        # Count entries across caller and every callee including libc
        # and helper functions, excluding begin/end marker instructions.
        in_codec=sum(addr<=pc<addr+size for pc in pcs)
        assert 0<in_codec<=len(pcs)
        rows.append(dict(operation=operation,input=int(value),status=int(status),result=result,
            traced_guest_instruction_units=len(pcs),public_symbol_units=in_codec))
    return dict(source_sha256=sha(src.read_bytes()),symbols=sections,rows=rows,disassembly='\n\n'.join(segments))

def prepare_bench(cc,qemu,prior,out):
    # Build two independent static binaries for a later explicitly chosen
    # offline physical timing run. Refuse an existing output directory.
    out.mkdir(parents=True,exist_ok=False)
    with tempfile.TemporaryDirectory() as td:
        old=Path(td)/'baseline.c';old.write_bytes(prior)
        digests=[]
        for name,src in (('baseline',old),('optimized',ROOT/PATH)):
            exe=out/('codec-'+name)
            subprocess.run([cc,'-std=c11','-O2','-Wall','-Wextra','-Werror','-fno-common',*ARM_FLAGS,
                '-I',str(ROOT/'Software/tools'),str(ROOT/'Tools/benchmark_atlas_ne2000_codec.c'),str(src),'-o',str(exe)],check=True)
            verify_arm_executable(exe)
            results=[]
            for operation in ('encode','request_decode','response_decode','key_decode','reply_decode'):
                line=subprocess.check_output([qemu,'-cpu','cortex-a9',str(exe),operation,'1024'],text=True).strip()
                print('QEMU smoke (elapsed time is not a physical measurement):',line)
                fields=dict(x.split('=',1) for x in line.split())
                assert fields['operation']==operation and fields['iterations']=='1024'
                results.append((operation,fields['digest']))
            digests.append(results)
        assert digests[0]==digests[1],digests
    (out/'SHA256SUMS.txt').write_text(''.join(f'{sha((out/n).read_bytes())}  {n}\n' for n in ('codec-baseline','codec-optimized')))
    (out/'README.txt').write_text(
        'CPU-only Cortex-A9 benchmark, no FPGA MMIO, network or disk mutation.\n'
        'Run each binary on the same board under the same conditions, e.g.\n'
        './codec-baseline encode 100000\n./codec-optimized encode 100000\n'
        'Repeat for request_decode, response_decode, key_decode, reply_decode.\n'
        'Digest must match within each pair. Elapsed ns includes loop overhead and scheduling.\n'
        'Optional perf stat -e cycles,instructions ./codec-baseline encode 100000\n'
        'requires a supported/permitted kernel PMU; use matching optimized run.\n'
        'Do not interpret QEMU timings or whole-process counters as physical codec-only cycles.\n')
    print('PASS static ARM benchmark pair, five exact smoke digests')

def check_budget(path,profile):
    budget=json.loads(path.read_text())
    assert budget['schema']=='atlas-ne2000-arm-codec-budget-v1'
    for k in ('measurement','compiler','qemu','flags'):
        assert budget[k]==profile[k],('incompatible profile budget',k)
    rows=budget['rows'];assert len(rows)==len(profile['rows'])
    for expected,pair in zip(rows,profile['rows']):
        row=pair['candidate']
        for k in ('operation','input','status','result'):assert row[k]==expected[k],('budget case drift',k)
        assert row['traced_guest_instruction_units']<=expected['max_traced_guest_instruction_units'],('pinned codec budget exceeded',row,expected)

def main(cc,nm,objdump,qemu,report=None,red=False,baseline_source=None,benchmark_output=None,budget=None,disassembly_report=None):
    if baseline_source:
        prior=baseline_source.read_bytes()
    else:
        prior=subprocess.check_output(['git','show',BASE_COMMIT+':'+PATH],cwd=ROOT)
    assert sha(prior)==BASE_SHA,'baseline source drift'
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);base=d/'baseline';cand=d/'candidate';base.mkdir();cand.mkdir()
        (base/'driver.c').write_bytes(prior)
        (cand/'driver.c').write_bytes(prior if red else (ROOT/PATH).read_bytes())
        a=profile(cc,nm,objdump,qemu,base/'driver.c',base)
        b=profile(cc,nm,objdump,qemu,cand/'driver.c',cand)
    result=[]
    for x,y in zip(a['rows'],b['rows']):
        assert all(x[k]==y[k] for k in ('operation','input','status','result')),(x,y)
        n=x['traced_guest_instruction_units'];m=y['traced_guest_instruction_units']
        print(x['operation'],x['input'],n,m)
        if x['status']==0:assert m*2<n,('target at least 50% reduction in traced units',x,y)
        else:assert m<=n+8,('invalid-path overhead',x,y)
        result.append(dict(baseline=x,candidate=y))
    profile_result=dict(schema='atlas-ne2000-arm-codec-profile-v1',
          measurement='Cortex-A9 ARMv7 EABI hard-float static binary; QEMU -one-insn-per-tb -d exec,nochain; marker-delimited traced guest instruction-unit entries, not physical cycles or measured bus timing',
          compiler=subprocess.check_output([cc,'--version'],text=True).splitlines()[0],
          qemu=subprocess.check_output([qemu,'--version'],text=True).splitlines()[0],
          flags=['-std=c11','-O2','-Wall','-Wextra','-Werror','-fno-common',*ARM_FLAGS],
          baseline_source_sha256=a['source_sha256'],candidate_source_sha256=b['source_sha256'],
          baseline_symbols=a['symbols'],candidate_symbols=b['symbols'],rows=result)
    if budget:check_budget(budget,profile_result)
    if disassembly_report:
        disassembly_report.write_text('Project codec symbol disassembly only; Cortex-A9 -O2 Thumb-2.\n'+profile_result['compiler']+'\n\nBASELINE SHA256 '+a['source_sha256']+'\n\n'+a['disassembly']+'\n\nOPTIMIZED SHA256 '+b['source_sha256']+'\n\n'+b['disassembly']+'\n')
    if report:report.write_text(json.dumps(profile_result,indent=2)+'\n')
    print('PASS 25 paired codec profiles, exact outputs, no physical timing claim')
    if benchmark_output:prepare_bench(cc,qemu,prior,benchmark_output)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--cc',required=True);p.add_argument('--nm',required=True);p.add_argument('--objdump',required=True);p.add_argument('--qemu-arm',required=True)
    p.add_argument('--report',type=Path);p.add_argument('--red',action='store_true');p.add_argument('--baseline-source',type=Path);p.add_argument('--benchmark-output',type=Path);p.add_argument('--budget',type=Path);p.add_argument('--disassembly-report',type=Path);a=p.parse_args()
    main(a.cc,a.nm,a.objdump,a.qemu_arm,a.report,a.red,a.baseline_source,a.benchmark_output,a.budget,a.disassembly_report)
