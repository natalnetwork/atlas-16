#!/usr/bin/env python3
"""Independent randomized TWO-STATE RTL frame test, not the four-state gate.

Captures actual native raster output from the same existing DDR/HID testbench.
Never writes a production trust pin, accesses hardware, or authorizes release.
"""
import argparse,hashlib,os,re,struct,subprocess
from pathlib import Path
from atlas_45mhz_profile import ROM_SITES,HID_MARKER_SITE,retime_rom
import atlas_45mhz_profile as profile
from atlas_hid_coldclear_experiment import CONTEXT,PIN,coldclear
from test_atlas_45mhz_profile import boot_words
from test_atlas_protected_desktop_menu import candidate,FONT
from test_atlas_hid_coldclear_scene_oracle import expected
from atlas_desktop_demo import scene,render,raster720
from atlas_graphics_font import import_font

ROOT=Path(__file__).resolve().parents[1]
MENU_SOURCE='2d8a2fa020f946ae0a5e46e5035e5d1c6a640357b0f27e258ae673a7ed253953'
MENU_45='509bb8ea6eb02903c7700e44416663bbfafbbf7af76ea2714ab836992dc9e73f'
MENU_PPM='49df8e989a84760eb3946a7e2a71c3d1309df9c162c82d76330c13dff97c307b'
TERMINAL_SOURCE='7448cdc39d974954eb702bc203f56a09518aaef5603af1a45326b5b19fb6c838'
TERMINAL_45='2f467f51871262982719a17804e30245952f9515744da46b2920400c78e63e43'
TERMINAL_PPM='8bd80c109b9f772219d8de0a0cedbea2beb39de43ddc1e443b4396196190ddb2'
DIRECT_SOURCE='d1f77b9b0105e1320947875d13d2dfe4bce39af182d27948eac9778df856ff9e'
DIRECT_45='47106483e61c383392fb6187692ad678d90a07353ead6f9d54f3bdc1bf0dbc9d'
DIRECT_CASES={'editor':(6,'EDIT.ATX','Editor'), 'writer':(7,'WRITER.ATX','Writer'), 'calc':(8,'CALC.ATX','Calc'), 'shared-editor':(9,'EDIT.ATX','Editor'), 'writer-key':(10,'WRITER.ATX','Writer'), 'writer-two-key':(11,'WRITER.ATX','Writer')}
SHARED_DISK_SHA='ebb108814826a43e98e0f4a53a97bc6eca4a485b0838c3bdabb761e42a9a1321'
def sha(b):return hashlib.sha256(b).hexdigest()

def menu_image(raw):
    assert len(raw)==180224 and sha(raw)==MENU_SOURCE,'not exact protected menu prototype'
    words=list(struct.unpack('<90112H',raw))
    for pos,(original,new,context) in ROM_SITES.items():
        assert tuple(words[pos:pos+len(context)])==context and words[pos]==original
        words[pos]=new
    assert tuple(words[HID_MARKER_SITE-1:HID_MARKER_SITE+9])==(14463,0xfc10,0xea88,23130,0xe4d0,1194,0xe305,25729,0xfc10,1)
    words[HID_MARKER_SITE]=0xea90
    assert tuple(words[:len(CONTEXT)])==CONTEXT
    words[9]=16384
    result=struct.pack('<90112H',*words)
    assert sha(result)==MENU_45,'experimental menu pin drift'
    return result

def terminal_input(direct=None):
    # The relocated GUI prototype shifts BEEP by two words. Derive and
    # compare all four exact instruction contexts at reviewed labels;
    # never reuse an old numeric site blindly or change authority pins.
    from test_atlas_protected_terminal_modal import FLAGS,expected_frame
    from package_atlas_dir_glob import profile_source
    from atlas_dos_native_check import build as build_rom
    raw,_,l,_,_=build_rom(profile_source(FONT,True),**FLAGS,protected_desktop_menu_font=FONT,protected_terminal_modal=True,protected_gui_banked=True,protected_direct_launch=bool(direct),protected_app_errors=bool(direct))
    assert len(raw)==180224 and sha(raw)==(DIRECT_SOURCE if direct else TERMINAL_SOURCE)
    words=list(struct.unpack('<90112H',raw))
    def loc(name):
        page,pc=l[name];return pc+(page or 0)*8192
    sites=((1170,'KERNEL_START',16),(6011,'SHELL_BEEP',50),(65877,'DOS2K_IRQ_OK',12),(68270,'DOS2O_IRQ_OK',12))
    for oldpos,name,delta in sites:
        original,new,context=ROM_SITES[oldpos];pos=loc(name)+delta
        assert tuple(words[pos:pos+len(context)])==context and words[pos]==original
        words[pos]=new
    p=loc('DESKTOP_AUTO_BOOT')+1
    assert tuple(words[p-1:p+9])==(14463,0xfc10,0xea88,23130,0xe4d0,l['KEY_POLL'][1],0xe305,25729,0xfc10,1)
    words[p]=0xea90;assert tuple(words[:len(CONTEXT)])==CONTEXT;words[9]=16384
    raw=struct.pack('<90112H',*words);assert sha(raw)==(DIRECT_45 if direct else TERMINAL_45)
    normal,modal=tuple(b'P6\n1280 720\n255\n'+raster720(p).tobytes() for p in expected_frame())
    assert sha(normal)==MENU_PPM and sha(modal)==TERMINAL_PPM
    if direct:
        from atlas_app import AppMachine,GUI
        from package_atlas_native_boot_disk import content
        from test_atx3_gui_render import raster
        f=import_font(FONT,size=14,codepoints=range(32,127))
        app=content(FONT)[DIRECT_CASES[direct][1]]
        writer=direct in ('writer','writer-key','writer-two-key')
        frame=AppMachine(app,GUI,editor_services=writer,editor_open=writer).frame
        modal=b'P6\n1280 720\n255\n'+raster720(raster(frame,f,view_pitch=14 if writer else 16)).tobytes()
    return raw,normal,modal

def writer_edited_frame(keys=(65,)):
    from atlas_app import AppMachine,GUI
    from package_atlas_native_boot_disk import content
    from test_atx3_gui_render import raster
    f=import_font(FONT,size=14,codepoints=range(32,127));app=AppMachine(content(FONT)['WRITER.ATX'],GUI,editor_services=True,editor_open=True)
    for key in keys:app.key(key)
    return b'P6\n1280 720\n255\n'+raster720(raster(app.frame,f,view_pitch=14)).tobytes()

def make_input(case):
    source,labels=boot_words()
    if case=='baseline':
        mark=getattr(profile,'physical_hid_marker_rom',profile.physical_hid_rom)(retime_rom(source))
        raw=coldclear(mark)
        assert sha(raw)==PIN
        _,ppm,_=expected()
    elif case=='menu':
        raw,l,_=candidate()
        assert all(l[name]==labels[name] for name in ('KERNEL_START','SHELL_BEEP','DESKTOP_AUTO_BOOT','GFX_DEMO_DRAW','DOS2T_SCENE_PAGE'))
        raw=menu_image(raw)
        img=render(scene(import_font(FONT),escape=True,launcher=True,direct_menu=True))
        ppm=b'P6\n1280 720\n255\n'+raster720(img).tobytes()
        assert sha(ppm)==MENU_PPM
    elif case=='terminal' or case in DIRECT_CASES:
        raw,ppm,_=terminal_input(case if case in DIRECT_CASES else None)
    else:raise ValueError(case)
    return raw,ppm

def compile_fixture(root,out,case):
    hw=ROOT/'Hardware'
    env=dict(os.environ,VERILATOR_ROOT=str(root/'share/verilator'),PATH=str(root/'bin')+':'+os.environ['PATH'])
    # Verilator reserves mailbox as a SystemVerilog keyword. Rename only
    # the instance identifier in an isolated compile copy; no simulation
    # semantics/data path changes. Icarus and production sources unchanged.
    alias=out/'atlas_native_doc_witness_cdc.sv'
    source=(hw/alias.name).read_text()
    assert source.count(')) mailbox(')==1
    alias.write_text(source.replace(')) mailbox(', ')) mailbox_inst('))
    top='tb_atlas_hid_pinned_boot'
    cmd=[str(root/'bin/verilator'),'--binary','--timing','--top-module',top,
         '-GDDR=1',f'-GCLI={DIRECT_CASES[case][0] if case in DIRECT_CASES else 5 if case=="terminal" else 4 if case=="menu" else 3}',f'-GFONT_FILE="{hw}/experimental/atlas_native12x21.hex"',
         '-I'+str(hw),'-y',str(hw),'-y',str(hw/'experimental'),'+libext+.sv',
         '-Wno-fatal','--x-initial','unique','--x-assign','unique','-j','4','--Mdir',str(out/'build')]
    cmd.extend(str(hw/x) for x in (top+'.sv','tb_ddr_peer_sparse_model.sv','atlas16_top.sv','atlas_file_guest_mmio.sv','hack_cpu.sv'))
    with (out/'build.log').open('x') as log:
        subprocess.run(cmd+[str(alias)],stdout=log,stderr=subprocess.STDOUT,env=env,check=True,timeout=240)
    return out/'build'/('V'+top)

def run(exe,out,case,seed,*,iverilog=None):
    with_modal=case=='terminal' or case in DIRECT_CASES
    raw,ppm,modal=terminal_input(case if case in DIRECT_CASES else None) if with_modal else (*make_input(case),None)
    mode='FOUR-STATE' if iverilog else 'TWO-STATE'
    data=out/f'{case}-{seed}.hex';data.write_text(''.join(f'{w:04x}\n' for w in struct.unpack('<90112H',raw)))
    frame=out/f'{case}-{seed}.ppm';logpath=out/f'{case}-{seed}.log'
    with logpath.open('x') as log:
        print(f'EXPERIMENTAL {mode} {case} {"ordinary HDL X initialization" if iverilog else f"random-reset seed={seed}"} ROM={sha(raw)}',file=log,flush=True)
        modal_path=out/f'{case}-{seed}-modal.ppm';restore_path=out/f'{case}-{seed}-restore.ppm'
        args=[*([str(iverilog/'bin/vvp'),'-M',str(iverilog/'lib/x86_64-linux-gnu/ivl')] if iverilog else []),str(exe),f'+rom={data}',f'+frame={frame}']
        if not iverilog:args+=['+verilator+rand+reset+2',f'+verilator+seed+{seed}']
        if with_modal:args += [f'+modal={modal_path}',f'+restore={restore_path}']
        edited_path=out/f'{case}-{seed}-edited.ppm'
        if case in ('writer-key','writer-two-key'):args += [f'+edited={edited_path}']
        edited2_path=out/f'{case}-{seed}-edited2.ppm'
        if case=='writer-two-key':args += [f'+edited2={edited2_path}']
        if case in DIRECT_CASES:
            from atlasfs import build_image,parse_image
            from package_atlas_native_boot_disk import content
            files=content(FONT)
            disk=build_image({k:files[k] for k in ('EDIT.ATX','ATLAS.FNT')} if case=='editor' else files)
            assert len(disk)==(15 if case=='editor' else 27)*512
            if case!='editor':assert sha(disk)==SHARED_DISK_SHA
            entries={e.name:e for e in parse_image(disk).entries}
            mandatory={0}
            for k in ('ATLAS.FNT',DIRECT_CASES[case][1]):
                e=entries[k];mandatory.update(range(e.first_lba,e.first_lba+e.sectors))
            diskpath=out/'disk.hex';diskpath.write_text(''.join(f'{w:04x}\n' for w in struct.unpack(f'<{len(disk)//2}H',disk)));args += [f'+disk={diskpath}']
        subprocess.run(args,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=7200 if iverilog else 1200 if case in DIRECT_CASES else 900 if case=='terminal' else 400)
    text=logpath.read_text()
    assert 'PASS native VERSION typed through real guest HAL' in text
    assert 'PASS native DESKTOP typed through guest HAL; actual acknowledged mode' in text
    assert 'NATIVE FRAME raster=1650x750 active=921600' in text and 'misses=0' in text
    if with_modal:
        if case=='terminal':assert 'PASS native Terminal modal opened, exact visual capture, closed by fresh typed Escape, normal graphics restored, zero TEXT mode writes' in text
        else:
            done=re.search(r'^PASS direct native '+DIRECT_CASES[case][2]+r' actual read-only HPS sector MMIO, exact graphical launch/close without TEXT, sectors=([0-9]+) words=([0-9]+)$',text,re.M)
            assert done
            seen=[int(n) for n in re.findall(r'^NATIVE SECTOR LBA=([0-9]+) words=[0-9]+$',text,re.M)]
            assert set(seen)==set(range(15)) if case=='editor' else mandatory<=set(seen)<=set(range(27))
            assert seen[0]==0 and int(done[1])==len(seen) and int(done[2])==256*len(seen)
            print(f'PASS exact required app/font LBAs {sorted(mandatory)} actual transfers {seen}',flush=True)
        assert len(re.findall(r'^NATIVE FRAME raster=1650x750 active=921600 different=[0-9]+ misses=0$',text,re.M))==(5 if case=='writer-two-key' else 4 if case=='writer-key' else 3)
        if case in ('writer-key','writer-two-key'):
            perf=re.search(r'^NATIVE WRITER KEY retired=([0-9]+) elapsed_ns=([0-9]+)$',text,re.M);assert perf and int(perf[1])>0 and int(perf[2])>0
            assert edited_path.read_bytes()==writer_edited_frame() and edited_path.read_bytes()!=modal
            print('PASS actual Writer key and full raster; retired='+perf[1]+' modeled elapsed_ns='+perf[2],flush=True)
            if case=='writer-two-key':
                warm=re.search(r'^NATIVE WRITER KEY2 retired=([0-9]+) elapsed_ns=([0-9]+)$',text,re.M);assert warm and int(warm[1])>0 and int(warm[2])>0
                assert edited2_path.read_bytes()==writer_edited_frame((65,84)) and edited2_path.read_bytes()!=edited_path.read_bytes()
                print('PASS actual warm Writer key and full raster; retired='+warm[1]+' modeled elapsed_ns='+warm[2],flush=True)
        assert modal_path.read_bytes()==modal and restore_path.read_bytes()==ppm
        assert re.search(r'^PASS exact ROM boot DDR=1 checks=[0-9]+ retired=',text,re.M)
    else:assert re.search(r'^PASS exact ROM boot DDR=1 checks='+str(144 if case=='menu' else 119)+r' retired=',text,re.M)
    assert frame.read_bytes()==ppm
    if case=='menu':assert 'PASS actual typed mouse/keyboard menu; Escape and old X ignored, drag cancelled, exactly one deliberate TEXT MMIO write' in text
    assert re.search(r'^PASS native full 1280x720 active frame capture, no missing pixels; RTL fixture only$',text,re.M)
    count=(5 if case=='writer-two-key' else 4 if case=='writer-key' else 3)*921600 if with_modal else 921600
    print(f'PASS {mode} actual RTL frame {case} {"X initialized" if iverilog else f"seed={seed}"} {count} pixels normal SHA256={sha(ppm)}; no physical or trust-pin authorization',flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--verilator-root',required=True,type=Path);p.add_argument('--output',required=True,type=Path)
    p.add_argument('--case',choices=('baseline','menu','terminal',*DIRECT_CASES),required=True);p.add_argument('--seed',type=int,required=True)
    a=p.parse_args();assert 1<=a.seed<2**31
    out=a.output.resolve();assert not out.exists() and not out.is_symlink();out.mkdir()
    run(compile_fixture(a.verilator_root.resolve(),out,a.case),out,a.case,a.seed)
if __name__=='__main__':main()
