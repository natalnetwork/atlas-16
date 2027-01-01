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

def terminal_input(direct=False):
    # The relocated GUI prototype shifts BEEP by two words. Derive and
    # compare all four exact instruction contexts at reviewed labels;
    # never reuse an old numeric site blindly or change authority pins.
    from test_atlas_protected_terminal_modal import FLAGS,expected_frame
    from package_atlas_dir_glob import profile_source
    from atlas_dos_native_check import build as build_rom
    raw,_,l,_,_=build_rom(profile_source(FONT,True),**FLAGS,protected_desktop_menu_font=FONT,protected_terminal_modal=True,protected_gui_banked=True,protected_direct_launch=direct,protected_app_errors=direct)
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
        from atlas_edit_app import editor_image
        from test_atx3_gui_render import raster
        f=import_font(FONT,size=14,codepoints=range(32,127))
        modal=b'P6\n1280 720\n255\n'+raster720(raster(AppMachine(editor_image(),GUI).frame,f)).tobytes()
    return raw,normal,modal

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
    elif case in ('terminal','editor'):
        raw,ppm,_=terminal_input(case=='editor')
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
         '-GDDR=1',f'-GCLI={6 if case=="editor" else 5 if case=="terminal" else 4 if case=="menu" else 3}',f'-GFONT_FILE="{hw}/experimental/atlas_native12x21.hex"',
         '-I'+str(hw),'-y',str(hw),'-y',str(hw/'experimental'),'+libext+.sv',
         '-Wno-fatal','--x-initial','unique','--x-assign','unique','-j','4','--Mdir',str(out/'build')]
    cmd.extend(str(hw/x) for x in (top+'.sv','tb_ddr_peer_sparse_model.sv','atlas16_top.sv','atlas_file_guest_mmio.sv','hack_cpu.sv'))
    with (out/'build.log').open('x') as log:
        subprocess.run(cmd+[str(alias)],stdout=log,stderr=subprocess.STDOUT,env=env,check=True,timeout=240)
    return out/'build'/('V'+top)

def run(exe,out,case,seed):
    raw,ppm,modal=terminal_input(case=='editor') if case in ('terminal','editor') else (*make_input(case),None)
    data=out/f'{case}-{seed}.hex';data.write_text(''.join(f'{w:04x}\n' for w in struct.unpack('<90112H',raw)))
    frame=out/f'{case}-{seed}.ppm';logpath=out/f'{case}-{seed}.log'
    with logpath.open('x') as log:
        print(f'EXPERIMENTAL TWO-STATE {case} random-reset seed={seed} ROM={sha(raw)}',file=log,flush=True)
        modal_path=out/f'{case}-{seed}-modal.ppm';restore_path=out/f'{case}-{seed}-restore.ppm'
        args=[str(exe),f'+rom={data}',f'+frame={frame}','+verilator+rand+reset+2',f'+verilator+seed+{seed}']
        if case in ('terminal','editor'):args += [f'+modal={modal_path}',f'+restore={restore_path}']
        if case=='editor':
            from atlasfs import build_image
            from atlas_edit_app import editor_image
            from atlas_atx3_gui_font import encode_font
            disk=build_image({'EDIT.ATX':editor_image(),'ATLAS.FNT':encode_font(import_font(FONT,size=14,codepoints=range(32,127)))})
            assert len(disk)==15*512
            diskpath=out/'disk.hex';diskpath.write_text(''.join(f'{w:04x}\n' for w in struct.unpack('<3840H',disk)));args += [f'+disk={diskpath}']
        subprocess.run(args,stdout=log,stderr=subprocess.STDOUT,check=True,timeout=1200 if case=='editor' else 900 if case=='terminal' else 400)
    text=logpath.read_text()
    assert 'PASS native VERSION typed through real guest HAL' in text
    assert 'PASS native DESKTOP typed through guest HAL; actual acknowledged mode' in text
    assert 'NATIVE FRAME raster=1650x750 active=921600' in text and 'misses=0' in text
    if case in ('terminal','editor'):
        if case=='terminal':assert 'PASS native Terminal modal opened, exact visual capture, closed by fresh typed Escape, normal graphics restored, zero TEXT mode writes' in text
        else:
            assert re.search(r'^PASS direct native Editor actual read-only HPS sector MMIO, exact graphical launch/close without TEXT, sectors=[0-9]+ words=[0-9]+$',text,re.M)
            seen=[int(n) for n in re.findall(r'^NATIVE SECTOR LBA=([0-9]+) words=[0-9]+$',text,re.M)]
            assert set(seen)==set(range(15))
        assert len(re.findall(r'^NATIVE FRAME raster=1650x750 active=921600 different=[0-9]+ misses=0$',text,re.M))==3
        assert modal_path.read_bytes()==modal and restore_path.read_bytes()==ppm
        assert re.search(r'^PASS exact ROM boot DDR=1 checks=[0-9]+ retired=',text,re.M)
    else:assert re.search(r'^PASS exact ROM boot DDR=1 checks='+str(144 if case=='menu' else 119)+r' retired=',text,re.M)
    assert frame.read_bytes()==ppm
    if case=='menu':assert 'PASS actual typed mouse/keyboard menu; Escape and old X ignored, drag cancelled, exactly one deliberate TEXT MMIO write' in text
    assert re.search(r'^PASS native full 1280x720 active frame capture, no missing pixels; RTL fixture only$',text,re.M)
    count=3*921600 if case in ('terminal','editor') else 921600
    print(f'PASS TWO-STATE actual RTL frame {case} seed={seed} {count} pixels normal SHA256={sha(ppm)}; no physical or four-state authorization',flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--verilator-root',required=True,type=Path);p.add_argument('--output',required=True,type=Path)
    p.add_argument('--case',choices=('baseline','menu','terminal','editor'),required=True);p.add_argument('--seed',type=int,required=True)
    a=p.parse_args();assert 1<=a.seed<2**31
    out=a.output.resolve();assert not out.exists() and not out.is_symlink();out.mkdir()
    run(compile_fixture(a.verilator_root.resolve(),out,a.case),out,a.case,a.seed)
if __name__=='__main__':main()
