"""Independent new scene-data oracle vs actual synchronous IR2 relocation."""
import argparse,hashlib,json,struct,subprocess,tempfile
from pathlib import Path
from atlas_graphics_font import import_font
from atlas_desktop_demo import scene,Rect,TextRun
ROOT=Path(__file__).resolve().parents[1]

def oracle(font):
    # Model record ABI independently of the actual ROM source generator.
    cmds=scene(import_font(font),escape=True,text_runs=True,launcher=True,direct_menu=True)
    end=4096+sum(6 if isinstance(c,Rect) else 5+len(c.glyphs) for c in cmds)
    stream=[];glyphs=[];addr={}
    for c in cmds:
        if isinstance(c,Rect):stream += [0,c.x,c.y,c.w,c.h,c.color]
        else:
            assert isinstance(c,TextRun);stream += [1,c.x,c.y,c.color,len(c.glyphs)]
            for g in c.glyphs:
                if g not in addr:addr[g]=end+len(glyphs);glyphs.extend(g)
                stream.append(addr[g])
    assert len(stream)==end-4096==570 and len(glyphs)==757
    data=stream+glyphs;limit=4096+len(data);assert limit==5423
    trace=[(a,0) for a in range(4096,limit)]
    groups={}
    for i,w in enumerate(data):
        if w&65535:groups.setdefault(w&65535,[]).append(4096+i)
    for v,indices in groups.items():trace.extend((a,v) for a in indices)
    assert len(trace)==2460
    return trace,end,limit

def main(candidate,font,out):
    new=(candidate/'instruction_store.rom16le').read_bytes();nl=json.loads((candidate/'labels.json').read_text());writes,end,limit=oracle(font)
    rows=[(s,i,0) for s in range(4) for i in (0,1)]+[(0,0,k) for k in range(1,10)]+[(4,0,10),(0,0,11),(2,0,12)]
    tool=ROOT.parent/'toolchain/iverilog/usr';lib=tool/'lib/x86_64-linux-gnu/ivl';cc=[str(tool/'bin/iverilog'),'-B',str(lib)];vm=[str(tool/'bin/vvp'),'-M',str(lib)]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);(d/'rom').write_text(''.join(f'{w:04x}\n' for w in struct.unpack('<90112H',new)));(d/'trace').write_text(''.join(f'{a:04x}{v:04x}\n' for a,v in writes));(d/'cases').write_text(str(len(rows))+'\n'+'\n'.join(' '.join(map(str,row)) for row in rows)+'\n')
        subprocess.run(cc+['-g2012','-s','tb_atlas_desktop_scene_banked','-Ptb_atlas_desktop_scene_banked.WRITES=2460','-o',str(d/'tb')]+[str(ROOT/'Hardware'/f) for f in ('hack_cpu.sv','atlas_instruction_overlay.sv','tb_atlas_desktop_scene_banked.sv')],check=True)
        args={'entry':'GFX_DEMO_DRAW','target':'GFX_RUN_NEXT','deny':'SCENE_STAGE_DENIED','trap':'SCENE_STAGE_TRAP','timer':'TIMER_ISR','pageentry':'SCENE_STAGE_PAGE','returnwrite':'SCENE_STAGE_RETURN_WRITE','gate':'OVERLAY_GATE_SCENE_STAGE_PAGE'}
        r=subprocess.run(vm+[str(d/'tb'),f'+rom={d/"rom"}',f'+trace={d/"trace"}',f'+fixture={d/"cases"}']+[f'+{k}={nl[v][1]}' for k,v in args.items()],capture_output=True,text=True,timeout=240)
        print(r.stdout,end='');print(r.stderr,end='');r.check_returncode()
        found=[dict(zip(('row','selector','kind','retires','logical_clocks','stage_writes','selector_writes','irq_returns'),map(int,line.split()[1:]))) for line in r.stdout.splitlines() if line.startswith('SCENE_ROW ')]
        assert len(found)==len(rows);checks=int(next(line.split()[-2] for line in r.stdout.splitlines() if line.startswith('PASS scene RTL ')))
        result={'record_end':end,'data_end':limit,'stage_trace_sha256':hashlib.sha256(b''.join(struct.pack('<HH',a,v) for a,v in writes)).hexdigest(),'checks':checks,'rows':found}
        if out:out.write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('candidate',type=Path);p.add_argument('font',type=Path);p.add_argument('--out',type=Path);a=p.parse_args();main(a.candidate,a.font,a.out)
