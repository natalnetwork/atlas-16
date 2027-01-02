"""Actual checked overlay, CPU and keyboard scheduler -> typed intent."""
import argparse,hashlib,struct,subprocess,tempfile
from pathlib import Path
from atlas_native_office_intent_link import build
from atlas_native_office_identity import ROOT,expected_image
from test_atlas_native_office_link import gui_cpu
from atlas_graphics_font import import_font

def main():
    p=argparse.ArgumentParser();p.add_argument('--font',required=True,type=Path);p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--client',action='store_true');p.add_argument('--profile',type=int,choices=(1,2,3),default=1);a=p.parse_args()
    _,n=build(a.font);raw=n[0];l=n[2];rom=struct.unpack('<90112H',raw)
    assert hashlib.sha256(raw).hexdigest()=='5d4f43533571063baef3b45b6866a1e6665c46300f7a21be6f9314ae8ad6a09b'
    m,_=gui_cpu(expected_image(('sheet','db','db2')[a.profile-1]),raw,l,import_font(a.font,size=14,codepoints=range(32,127)),a.profile)
    base=l['KEY_POLL'][1]
    assert rom[base]==24576 and rom[base+14]==25 and rom[base+16]==24
    params={'P_POLL':base,'P_READ':base+1,'P_STORE':base+15,'P_SEQ':base+17}
    for k,v in {'P_KEY':'SHELL_APP_KEY','P_EVENT':'SHELL_APP_EVENT','P_TOGGLE':'SHELL_APP_TOGGLE','P_EXIT':'SHELL_APP_EXIT',**{f'P_{op}{pr}':f'OFFICE_INTENT_{op}_{pr}' for op in ('OPEN','SAVE') for pr in range(1,4)}}.items():
        assert l[v][0] is None;params[k]=l[v][1]
    iv=a.iverilog_root.resolve();libs=iv/'lib/x86_64-linux-gnu/ivl';h=ROOT/'Hardware';top='tb_native_office_intent_overlay'
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);(d/'rom').write_text(''.join(f'{w:04x}\n' for w in rom));(d/'fixture').write_text(f'{a.profile} {m.sel}\n'+' '.join(f'{w:04x}' for w in m.ram)+'\n')
        subprocess.run([str(iv/'bin/iverilog'),'-B',str(libs),'-g2012','-s',top,*(f'-P{top}.{k}={v}' for k,v in params.items()),'-o',str(d/'tb'),*(str(h/f) for f in ('hack_cpu.sv','atlas_instruction_overlay.sv','atlas_native_office_intent_scope.sv','atlas_native_office_intent_cdc.sv','atlas_native_office_intent_window.sv','atlas_ne2000_cdc_mailbox.sv',top+'.sv'))],check=True)
        cmd=[str(iv/'bin/vvp'),'-M',str(libs),str(d/'tb'),f'+rom={d/"rom"}',f'+fixture={d/"fixture"}']
        if a.client:
            from test_atlas_native_office_intent_overlay_client import exercise
            exercise(cmd+['+host_window'],d,a.profile)
        else:subprocess.run(cmd,check=True)
if __name__=='__main__':main()
