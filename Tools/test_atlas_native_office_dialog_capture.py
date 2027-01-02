"""Actual full ROM and native CPU capture into zeroed local RAM."""
import argparse,hashlib,struct,subprocess,tempfile
from pathlib import Path
from atlas_native_office_dialog_capture_link import build
from test_atlas_native_office_dialog_page import oracle
from test_atlas_native_office_intent_client import Notice
from test_atlas_file_rpc import Rcp
ROOT=Path(__file__).resolve().parents[1]
def main():
 p=argparse.ArgumentParser();p.add_argument('--font',required=True,type=Path);p.add_argument('--iverilog-root',required=True,type=Path);a=p.parse_args()
 _,n=build(a.font);raw=n[0];labels=n[2];rom=struct.unpack('<90112H',raw)
 params={k:labels['ADPC_'+l][1] for k,l in (('ENTRY','ENTRY'),('ZERO_PC','ZERO'),('INDEX_PC','INDEX'),('DATA_PC','DATA'),('STORE_PC','STORE'),('READBACK_PC','READBACK'),('ACK_PC','ACK'),('EXIT_PC','EXIT'),('STOP_PC','STOP'))}
 params['GUI_ENTRY']=labels['ADP_GUI_ENTRY'][1]
 receipt=Rcp();receipt.generation=7;receipt.sectors=72;receipt.digest[:]=bytes(range(32))
 vectors=[]
 for scenario,profile,save,first,rows in ((0,1,0,0,4),(0,2,1,252,4),(0,3,0,0,0),(0,3,1,0,1),(1,1,0,0,4),(2,1,0,0,4),(3,1,0,0,4),(4,1,0,0,4),(5,1,0,0,4)):
    notice=Notice(77,88,1,8,9,profile,2,1,save)
    ext='.ASH' if profile==1 else '.ADB'
    files={f'F{i:03}'+ext:b'a' for i in range(first+rows)}
    page=struct.unpack('<104H',oracle(receipt,notice,files,first))
    vectors.append(f'{scenario} {profile} {save} {first} {rows}\n'+' '.join(f'{w:04x}'for w in page)+'\n')
 iv=a.iverilog_root.resolve();libs=iv/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware';top='tb_atlas_native_office_dialog_capture'
 with tempfile.TemporaryDirectory() as td:
    d=Path(td);(d/'rom').write_text(''.join(f'{v:04x}\n'for v in rom));(d/'fixture').write_text(''.join(vectors))
    subprocess.run([str(iv/'bin/iverilog'),'-B',str(libs),'-g2012','-s',top,*[f'-P{top}.{k}={v}'for k,v in params.items()],'-o',str(d/'tb'),*[str(hw/x)for x in ('hack_cpu.sv','atlas_instruction_overlay.sv','atlas_office_dialog_page_stage.sv','atlas_office_dialog_page_cpu_window.sv',top+'.sv')]],check=True)
    subprocess.run([str(iv/'bin/vvp'),'-M',str(libs),str(d/'tb'),f'+rom={d/"rom"}',f'+fixture={d/"fixture"}'],check=True)
 print('ROM',hashlib.sha256(raw).hexdigest(),n[3])
if __name__=='__main__':main()
