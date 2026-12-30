"""Explicit eight-page cold static shell-message source/RTL regression."""
import argparse,hashlib,json,struct,subprocess,tempfile
from pathlib import Path
from package_atlas_dir_glob import profile_source
from atlas_dos_native_check import build

ROOT=Path(__file__).resolve().parents[1]
PIN='04faf6f5f847426dd36f07a4f3f72a4b9db03a5cc916d7db2b990645d3a2da32'
# Independently specified visible cold shell paths; normal prompt and
# the frequent TYPE/DIR completion paths must not acquire the new gate.
MESSAGES=('VERSION','MON_USAGE','MON_MONITOR','MON_SYMFULL','STORAGE_UNAVAILABLE',
'BASIC_MODE','MON_UNRESOLVED','FONT_REQUIRED','FILE_TOO_LARGE','RUN_BAD_GRAPHICS',
'SETUP_ERROR','MOUNT_FIRST','INVALID_NAME','DIR_MASK_ERROR','NOT_FOUND','READ_ERROR',
'BAD_VOLUME','RUN_BAD_STACK','RUN_BAD_PC','RUN_BAD_BUDGET','RUN_BAD_OUTPUT',
'RUN_USAGE_TEXT','RUNGUI_USAGE','BEEP_BUSY','BEEP_TIMEOUT','MON_FULL','MON_RANGE',
'MON_FORWARD','MON_DUPLICATE')
def source_build(font):
    src=profile_source(font,True)
    opts=dict(profile=8,lookup_recheck=True,phase_isolation=True,owner_publish=True)
    old=build(src,**opts)
    assert hashlib.sha256(old[0]).hexdigest()==PIN
    # Until the explicitly selected profile exists this is the red gate.
    new=build(src,**opts,cold_messages=True)
    assert new[3]['common_linked_words']<=old[3]['common_linked_words']-250,('insufficient common margin',new[3])
    assert new[3]['page4_words']<8192 and new[3]['gate_count']==old[3]['gate_count']+1
    for name in MESSAGES:
        assert old[2]['SHELL_'+name][0] is None and new[2]['SHELL_'+name][0] is None
        assert new[2]['COLD_MESSAGE_'+name][0]==4
    for name in ('SHELL_TYPE_DONE','SHELL_DIR_END','SHELL_EMPTY'):
        assert 'COLD_MESSAGE_'+name[6:] not in new[2]
    for page in range(8):
        if page!=4:assert new[3]['page%d_words'%page]==old[3]['page%d_words'%page]
    for opts2 in (dict(profile=4),dict(profile=8,lookup_recheck=True,phase_isolation=True),dict(profile=8,lookup_recheck=True,phase_isolation=True,owner_publish=True,cold_messages=1)):
        try:build(src,**({**opts2,'cold_messages':opts2.get('cold_messages',True)}))
        except ValueError:pass
        else:raise AssertionError(('unexplicit cold profile accepted',opts2))
    from atlas_cold_messages import static_body
    for bad in (['@188','M=D','@SHELL_PACKED_NEXT','0;JMP'],['@3525','M=1','D=1','@SHELL_PACKED_NEXT','0;JMP'],['@188','D=M','@SHELL_PACKED_NEXT','0;JMP'],['@188','D=A','@FAIL','0;JMP']):
        try:static_body(bad)
        except ValueError:pass
        else:raise AssertionError(('accepted nonstatic prefix',bad))
    print('PASS exact b2b baseline and explicit cold relocation capacity',new[3],flush=True)
    return old,new

def simulate(image,labels,tool,candidate,rows,*,missing=False,want_failure=None):
    lib=tool/'lib/x86_64-linux-gnu/ivl';cc=[str(tool/'bin/iverilog'),'-B',str(lib)];vm=[str(tool/'bin/vvp'),'-M',str(lib)]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td)
        (d/'rom').write_text(''.join(f'{w:04x}\n' for w in struct.unpack('<90112H',image)))
        data=[]
        for n,sel,irq,kind in rows:
            entry='SHELL_'+MESSAGES[n]
            target='SHELL_SHARED_PROMPT' if n==0 else 'SHELL_PACKED_NEXT'
            if kind:target='COLD_TRAP'
            if missing:target='FAIL'
            data.append(f'{n} {sel} {irq} {kind} {labels[entry][1]} {labels[target][1]}')
        (d/'cases').write_text(str(len(rows))+'\n'+'\n'.join(data)+'\n')
        args={'timer':'TIMER_ISR','pageentry':'COLD_PAGE_ENTRY' if candidate else 'FAIL','returnwrite':'COLD_RETURN_WRITE' if candidate else 'FAIL',
              'gate':'OVERLAY_GATE_COLD_PAGE_ENTRY' if candidate else 'FAIL'}
        subprocess.run(cc+['-g2012','-s','tb_atlas_cold_messages','-o',str(d/'tb')]+[str(ROOT/'Hardware'/n) for n in ('hack_cpu.sv','atlas_instruction_overlay.sv','tb_atlas_cold_messages.sv')],check=True)
        run=subprocess.run(vm+[str(d/'tb'),f'+rom={d/"rom"}',f'+fixture={d/"cases"}',f'+candidate={int(candidate)}',f'+missing={int(missing)}']+[f'+{k}={labels[v][1]}' for k,v in args.items()],capture_output=True,text=True,timeout=180)
        print('\n'.join(x for x in run.stdout.splitlines() if not x.startswith('COLD ')));print(run.stderr,end='')
        if want_failure:
            assert run.returncode!=0 and want_failure in run.stdout+run.stderr,(want_failure,run.returncode,run.stdout[-500:]);return []
        run.check_returncode()
        return [x.split()[1:] for x in run.stdout.splitlines() if x.startswith('COLD ')]

def main(font,tool,report):
    old,new=source_build(font)
    # All four caller pages, two interrupt conditions, all 29 prefixes.
    rows=[(n,s,irq,0) for n in range(len(MESSAGES)) for s in range(4) for irq in (0,1)]
    denied=[(0,0,0,k) for k in (1,2,3,4,5,6)]+[(0,4,0,7),(0,0,0,8)]
    a=simulate(old[0],old[2],tool,False,rows)
    b=simulate(new[0],new[2],tool,True,rows+denied)
    assert len(a)==len(rows) and len(b)==len(rows)+len(denied)
    pairs=[]
    for row,x,y in zip(rows,a,b):
        # Exact terminal D and all visible RAM/output stores, separately
        # track extra private scratch and selector read/write intents.
        assert x[0]==y[0] and x[4:6]==y[4:6] and x[8:]==y[8:],(row,x,y)
        assert x[3]=='0' and y[3]=='2' and int(y[2])-int(x[2])<=200,(row,x,y)
        def counters(v):return dict(case=int(v[0]),clocks=int(v[1]),retires=int(v[2]),selectorWrites=int(v[3]),irqReturns=int(v[4]),D=int(v[5],16),readIntents=int(v[6]),writeIntents=int(v[7]),busStallClocks=0)
        pairs.append(dict(message=MESSAGES[row[0]],selector=row[1],irq=row[2],baseline=counters(x),candidate=counters(y),state=x[8],stores=x[9]))
    assert all(x[0]=='DENIED' for x in b[len(rows):])
    missing=simulate(new[0],new[2],tool,True,[(0,0,0,0)],missing=True)
    assert missing[0][:2]==['DENIED','9']
    out=dict(schema='atlas-cold-shell-messages-v1',measurement='synchronous logical RTL; not physical timing',old=old[3],new=new[3],rows=pairs,denied=b[len(rows):]+missing)
    if report:report.write_text(json.dumps(out,indent=2)+'\n')
    else:assert out==json.loads((ROOT/'Spec/atlas_cold_messages_rtl_cycles_v1.json').read_text())
    print('PASS paired cold message RTL state/cycles; fault cases',len(denied)+len(missing))
def mutations(font,tool):
    old,new=source_build(font);raw,_,l,_,_=new;words=list(struct.unpack('<90112H',raw))
    off=lambda n:l[n][1]+(l[n][0] or 0)*8192
    def changed(p,w):
        data=words[:];data[p]=w;return struct.pack('<90112H',*data)
    p=off('SHELL_VERSION')+5;assert words[p]==58117
    simulate(changed(p,58114),l,tool,True,[(0,0,0,1)],want_failure='active scratch untouched')
    # In page4 catch invalid negative ordinal before dispatch, once the
    # expected range guard is removed, the subsequent return is too late.
    start=off('COLD_PAGE_ENTRY');end=off('COLD_MESSAGE_VERSION')
    found=[i for i in range(start,end) if words[i:i+4]==[3525,64528,l['COLD_TRAP'][1],58118]]
    assert len(found)==1,found
    simulate(changed(found[0]+3,58128),l,tool,True,[(0,0,0,5)],want_failure='denied before message stores')
    p=off('COLD_RETURN_WRITE');assert words[p]==58120
    simulate(changed(p,58128),l,tool,True,[(0,0,0,0)],want_failure='bounded target')
    # Literal mutation compiles and returns; only independent baseline
    # store/state comparison detects its changed visible meaning.
    p=off('COLD_MESSAGE_VERSION');assert words[p]==2
    a=simulate(old[0],old[2],tool,False,[(0,0,0,0)])
    b=simulate(changed(p,3),l,tool,True,[(0,0,0,0)])
    assert a[0][8:]!=b[0][8:]
    print('PASS four machine-code mutants rejected (scratch, ordinal, selector, visible status)')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('font',type=Path);p.add_argument('--iverilog-root',type=Path);p.add_argument('--report',type=Path);p.add_argument('--mutations',action='store_true');a=p.parse_args()
    if a.mutations:mutations(a.font,a.iverilog_root.resolve())
    elif a.iverilog_root:main(a.font,a.iverilog_root.resolve(),a.report)
    else:source_build(a.font)
