"""Actual RTL: shared native parser & protected internal read with IRQs."""
import argparse,struct,subprocess,tempfile,shutil
from pathlib import Path
from package_atlas_dir_glob import profile_source
from atlas_dos_snapshot_reader import build
from atlasfs import build_image,parse_image
from test_atlas_dos_snapshot import record
from test_atlas_dos_metadata import packed,header,req,result,OK,END,SCAN,BAD_HANDLE,NO_MOUNT,FULL,EXHAUSTED,BAD_REQUEST,CORRUPT
ROOT=Path(__file__).resolve().parents[1]
def hx(x):return ' '.join(f'{v:04x}' for v in x)+'\n'
def parser_vectors(f,rows):
    f.write(f'{len(rows)}\n')
    for disk,sel,mode in rows:
        es=parse_image(disk).entries;h=header(disk);f.write(f'{sel} {mode} {h[1]} {len(es)}\n')
        f.write(hx(h));f.write(hx(struct.unpack_from(f'<{h[1]*256}H',disk,512)))
        f.write(hx([w for i,e in enumerate(es) for w in record(e,i)]))
        e=es[-1] if es else None
        f.write(hx(packed(e.name) if e else [0]*9))
        f.write(hx([e.first_lba,e.sectors,e.size_bytes&65535,e.size_bytes>>16,e.checksum] if e else [0]*5))
def query_vectors(f,tiny,medium):
    rows=[]
    def case(disk=tiny,sel=1):
        cs=[];rows.append((disk,sel,cs));return cs
    def add(c,r,w,rd=0,kind=0,patch=0,pa=0,pv=0):c.append((kind,patch,pa,pv,rd,r,w))
    def action(c,k):add(c,req(),result(0),kind=k)
    es=parse_image(tiny).entries
    for sel in range(4):
        c=case(sel=sel)
        add(c,req(1,1,mask='*'),result(OK,1));add(c,req(1,2,mask='L*'),result(OK,2))
        add(c,req(2,2,1),result(BAD_HANDLE));add(c,req(2,1,1),result(OK,index=0,entry=es[0]),16)
        add(c,req(2,2,2),result(SCAN));add(c,req(2,2,2),result(OK,index=1,entry=es[1]),16)
        add(c,req(2,1,1),result(OK,index=1,entry=es[1]),16)
        add(c,req(2,1,1),result(OK,index=2,entry=es[2]),16);add(c,req(2,1,1),result(END))
        add(c,req(4,1),result(OK));add(c,req(2,1,1),result(BAD_HANDLE))
        add(c,req(3,2,2),result(OK));add(c,req(2,2,2),result(BAD_HANDLE))
        add(c,req(5,1),result(BAD_REQUEST));add(c,req(1,1,mask='*'),result(OK,3))
        action(c,2);add(c,req(2,1,3),result(NO_MOUNT));action(c,1)
        add(c,req(2,1,3),result(BAD_HANDLE));add(c,req(1,1,mask='*'),result(OK,4))
        action(c,3);add(c,req(2,1,4),result(NO_MOUNT));action(c,1);add(c,req(1,2,mask='*'),result(OK,5))
    # Exact complete record scans of medium/empty/full directory.
    for disk in (medium,build_image({}),build_image({f'Z{i:03}':bytes(i%4) for i in range(256)})):
        c=case(disk,sel=3);add(c,req(1,1,mask='*'),result(OK,1))
        for i,e in enumerate(parse_image(disk).entries):add(c,req(2,1,1),result(OK,index=i,entry=e),16)
        add(c,req(2,1,1),result(END))
    # Patches only at fixture quiescent boundaries or declared read/commit events.
    for patch,pa,pv,rd in ((1,3253,1,0),(1,49,1,0),(1,245,1,0),(2,13,1,16),
                          (1,6913,1,16),(3,5,0,16),(5,3392,65535,0),(6,3393,42,0),(4,0,0,16)):
        c=case();add(c,req(1,1,mask='*'),result(OK,1));add(c,req(1,2,mask='*'),result(OK,2))
        add(c,req(2,1,1),result(CORRUPT),rd,patch=patch,pa=pa,pv=pv)
        add(c,req(2,2,2),result(NO_MOUNT));action(c,1);add(c,req(1,1,mask='*'),result(OK,3))
    c=case()
    for i in range(1,5):add(c,req(1,i,mask='*'),result(OK,i))
    add(c,req(1,5,mask='*'),result(FULL));add(c,req(4,3),result(OK));add(c,req(1,5,mask='*'),result(OK,5))
    c=case();add(c,req(1,1,mask='*'),result(OK,65535),patch=5,pa=3340,pv=65534)
    add(c,req(3,1,65535),result(OK));add(c,req(1,1,mask='*'),result(EXHAUSTED));action(c,1);add(c,req(1,1,mask='*'),result(EXHAUSTED))
    c=case();add(c,req(1,1,mask='*'),result(OK,1));add(c,req(2,1,1),result(0),kind=4)
    f.write(f'{len(rows)}\n')
    for disk,sel,actions in rows:
        entries=parse_image(disk).entries;h=header(disk)
        f.write(f'{sel} {h[1]} {len(entries)} {len(actions)}\n')
        f.write(hx(h));f.write(hx(struct.unpack_from(f'<{h[1]*256}H',disk,512)))
        f.write(hx([w for i,e in enumerate(entries) for w in record(e,i)]))
        f.write(hx(packed(entries[0].name) if entries else [0]*9))
        for kind,patch,pa,pv,rd,r,w in actions:
            f.write(f'{kind} {patch} {pa} {pv} {rd}\n');f.write(hx(r));f.write(hx(w))
def main(font,tool):
    raw,_,l,_,_=build(profile_source(font,True))
    tiny=build_image({'AA':b'A','LARGE':bytes(65537),'ZZ':b''})
    medium=build_image({f'F{i:03}.BAS':bytes(i) for i in range(20)})
    rows=[(tiny,s,0) for s in range(4)]+[(medium,1,0),(build_image({}),3,0)]+[(tiny,1,i) for i in range(1,6)]
    if tool:
        lib=tool/'lib/x86_64-linux-gnu/ivl'
        cc=[str(tool/'bin/iverilog'),'-B',str(lib)];vm=[str(tool/'bin/vvp'),'-M',str(lib)]
    else:cc=[shutil.which('iverilog')];vm=[shutil.which('vvp')]
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);(d/'rom').write_text(''.join(f'{w:04x}\n' for w in struct.unpack(f'<{len(raw)//2}H',raw)))
        with (d/'vectors').open('w') as f:parser_vectors(f,rows)
        with (d/'reader').open('w') as f:query_vectors(f,tiny,medium)
        names=('hack_cpu.sv','atlas_instruction_overlay.sv','atlas_cpu_bank.sv','atlas_bank_window.sv','tb_atlas_dos_snapshot_integration.sv')
        subprocess.run(cc+['-g2012','-I',str(ROOT/'Hardware'),'-s','tb_atlas_dos_snapshot_integration','-Ptb_atlas_dos_snapshot_integration.READER=1','-o',str(d/'tb')]+[str(ROOT/'Hardware'/n) for n in names],check=True)
        args={'dir':'DIR_BEGIN','wait':'DIR_WAIT','lookup':'LOOKUP_BEGIN','header':'FS_HEADER_BEGIN','console':'CONSOLE_STEP','fail':'FAIL','fatal':'DOS1D_FATAL','trap':'DOS1D_TRAP','timer':'TIMER_ISR','cold_done':'DOS1D_COLD_DONE','qentry':'DOS1D_CALL_QUERY','qreturn':'DOS1D_AFTER_QUERY'}
        subprocess.run(vm+[str(d/'tb'),f'+rom={d/"rom"}',f'+fixture={d/"vectors"}',f'+reader={d/"reader"}']+[f'+{a}={l[b][1]}' for a,b in args.items()],check=True,timeout=420)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('font',type=Path);p.add_argument('--iverilog-root',type=Path);a=p.parse_args()
    main(a.font,a.iverilog_root.resolve() if a.iverilog_root else None)
