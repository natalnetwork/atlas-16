"""Exact old binary independent Hack trace vs actual synchronous IR2 relocation."""
import argparse,hashlib,json,struct,subprocess,tempfile
from pathlib import Path
from hack_ref import Hack
ROOT=Path(__file__).resolve().parents[1]

def main(base,candidate,out):
    old=(base/'instruction_store.rom16le').read_bytes();new=(candidate/'instruction_store.rom16le').read_bytes()
    ol=json.loads((base/'labels.json').read_text());nl=json.loads((candidate/'labels.json').read_text());assert hashlib.sha256(old).hexdigest()=='0a2d36958d9f4fa05ca81c75d2ddaed6b5fdcddadd2a0af4b27fa20ac4a01715'
    # Independent old native execution (no use of relocated source or builder).
    c=Hack();c.pc=ol['GFX_DEMO_DRAW'][1];words=struct.unpack('<90112H',old);writes=[];wr=c.write
    def capture(a,v):
        if 4096<=a<6144:writes.append((a,v&65535))
        else:assert a==14097
        wr(a,v)
    c.write=capture;n=0
    while c.pc!=ol['GFX_RUN_NEXT'][1]:c.step(words[c.pc]);n+=1;assert n<20000
    assert len(writes)==2483 and [p for p,v in writes[:1340]]==list(range(4096,5436)) and all(v==0 for p,v in writes[:1340]);assert c.ram[14097]==4096
    rows=[(s,i,0) for s in range(4) for i in (0,1)]+[(0,0,k) for k in range(1,10)]+[(4,0,10),(0,0,11),(2,0,12)]
    tool=ROOT.parent/'toolchain/iverilog/usr';lib=tool/'lib/x86_64-linux-gnu/ivl';cc=[str(tool/'bin/iverilog'),'-B',str(lib)];vm=[str(tool/'bin/vvp'),'-M',str(lib)]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);(d/'rom').write_text(''.join(f'{w:04x}\n' for w in struct.unpack('<90112H',new)));(d/'trace').write_text(''.join(f'{a:04x}{v:04x}\n' for a,v in writes));(d/'cases').write_text(str(len(rows))+'\n'+'\n'.join(' '.join(map(str,row)) for row in rows)+'\n')
        subprocess.run(cc+['-g2012','-s','tb_atlas_desktop_scene_banked','-o',str(d/'tb')]+[str(ROOT/'Hardware'/f) for f in ('hack_cpu.sv','atlas_instruction_overlay.sv','tb_atlas_desktop_scene_banked.sv')],check=True)
        args={'entry':'GFX_DEMO_DRAW','target':'GFX_RUN_NEXT','deny':'SCENE_STAGE_DENIED','trap':'SCENE_STAGE_TRAP','timer':'TIMER_ISR','pageentry':'SCENE_STAGE_PAGE','returnwrite':'SCENE_STAGE_RETURN_WRITE','gate':'OVERLAY_GATE_SCENE_STAGE_PAGE'}
        r=subprocess.run(vm+[str(d/'tb'),f'+rom={d/"rom"}',f'+trace={d/"trace"}',f'+fixture={d/"cases"}']+[f'+{k}={nl[v][1]}' for k,v in args.items()],capture_output=True,text=True,timeout=240)
        print(r.stdout,end='');print(r.stderr,end='');r.check_returncode()
        found=[dict(zip(('row','selector','kind','retires','logical_clocks','stage_writes','selector_writes','irq_returns'),map(int,line.split()[1:]))) for line in r.stdout.splitlines() if line.startswith('SCENE_ROW ')]
        assert len(found)==len(rows);checks=int(next(line.split()[-2] for line in r.stdout.splitlines() if line.startswith('PASS scene RTL ')))
        result={'old_stage_retires':n,'old_stage_trace_sha256':hashlib.sha256(b''.join(struct.pack('<HH',a,v) for a,v in writes)).hexdigest(),'checks':checks,'rows':found}
        if out:out.write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('base',type=Path);p.add_argument('candidate',type=Path);p.add_argument('--out',type=Path);a=p.parse_args();main(a.base,a.candidate,a.out)
