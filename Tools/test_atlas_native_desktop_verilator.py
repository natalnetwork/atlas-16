#!/usr/bin/env python3
"""Independent randomized TWO-STATE RTL frame test, not the four-state gate.

Captures actual native raster output from the same existing DDR/HID testbench.
Never writes a production trust pin, accesses hardware, or authorizes release.
"""
import argparse,hashlib,os,re,struct,subprocess
from pathlib import Path
from atlas_45mhz_profile import ROM_SITES,HID_MARKER_SITE,retime_rom,physical_hid_rom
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

def make_input(case):
    source,labels=boot_words()
    if case=='baseline':
        raw=coldclear(physical_hid_rom(retime_rom(source)))
        assert sha(raw)==PIN
        _,ppm,_=expected()
    elif case=='menu':
        raw,l,_=candidate()
        assert all(l[name]==labels[name] for name in ('KERNEL_START','SHELL_BEEP','DESKTOP_AUTO_BOOT','GFX_DEMO_DRAW','DOS2T_SCENE_PAGE'))
        raw=menu_image(raw)
        img=render(scene(import_font(FONT),escape=True,launcher=True,direct_menu=True))
        ppm=b'P6\n1280 720\n255\n'+raster720(img).tobytes()
        assert sha(ppm)==MENU_PPM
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
         '-GDDR=1',f'-GCLI={4 if case=="menu" else 3}',f'-GFONT_FILE="{hw}/experimental/atlas_native12x21.hex"',
         '-I'+str(hw),'-y',str(hw),'-y',str(hw/'experimental'),'+libext+.sv',
         '-Wno-fatal','--x-initial','unique','--x-assign','unique','-j','4','--Mdir',str(out/'build')]
    cmd.extend(str(hw/x) for x in (top+'.sv','tb_ddr_peer_sparse_model.sv','atlas16_top.sv','atlas_file_guest_mmio.sv','hack_cpu.sv'))
    with (out/'build.log').open('x') as log:
        subprocess.run(cmd+[str(alias)],stdout=log,stderr=subprocess.STDOUT,env=env,check=True,timeout=240)
    return out/'build'/('V'+top)

def run(exe,out,case,seed):
    raw,ppm=make_input(case)
    data=out/f'{case}-{seed}.hex';data.write_text(''.join(f'{w:04x}\n' for w in struct.unpack('<90112H',raw)))
    frame=out/f'{case}-{seed}.ppm';logpath=out/f'{case}-{seed}.log'
    with logpath.open('x') as log:
        print(f'EXPERIMENTAL TWO-STATE {case} random-reset seed={seed} ROM={sha(raw)}',file=log,flush=True)
        subprocess.run([str(exe),f'+rom={data}',f'+frame={frame}','+verilator+rand+reset+2',f'+verilator+seed+{seed}'],stdout=log,stderr=subprocess.STDOUT,check=True,timeout=400)
    text=logpath.read_text()
    assert 'PASS native VERSION typed through real guest HAL' in text
    assert 'PASS native DESKTOP typed through guest HAL; actual acknowledged mode' in text
    assert 'NATIVE FRAME raster=1650x750 active=921600' in text and 'misses=0' in text
    assert re.search(r'^PASS exact ROM boot DDR=1 checks='+str(144 if case=='menu' else 119)+r' retired=',text,re.M) and frame.read_bytes()==ppm
    if case=='menu':assert 'PASS actual typed mouse/keyboard menu; Escape and old X ignored, drag cancelled, exactly one deliberate TEXT MMIO write' in text
    assert re.search(r'^PASS native full 1280x720 active frame capture, no missing pixels; RTL fixture only$',text,re.M)
    print(f'PASS TWO-STATE actual RTL frame {case} seed={seed} 921600 pixels SHA256={sha(ppm)}; no physical or four-state authorization',flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--verilator-root',required=True,type=Path);p.add_argument('--output',required=True,type=Path)
    p.add_argument('--case',choices=('baseline','menu'),required=True);p.add_argument('--seed',type=int,required=True)
    a=p.parse_args();assert 1<=a.seed<2**31
    out=a.output.resolve();assert not out.exists() and not out.is_symlink();out.mkdir()
    run(compile_fixture(a.verilator_root.resolve(),out,a.case),out,a.case,a.seed)
if __name__=='__main__':main()
