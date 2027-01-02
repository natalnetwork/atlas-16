"""Full synchronous protected overlay running the native dialog-page validator."""
import argparse,hashlib,struct,subprocess,tempfile
from pathlib import Path
from atlas_native_office_dialog_link import build
from atlas_native_office_identity import ROOT
from test_atlas_native_office_dialog_page import oracle
from test_atlas_native_office_intent_client import Notice,BOOT,GEN
from test_atlas_file_rpc import Rcp
def main():
    p=argparse.ArgumentParser();p.add_argument('--font',required=True,type=Path);p.add_argument('--iverilog-root',required=True,type=Path);a=p.parse_args()
    _,n=build(a.font);raw=n[0];labels=n[2];rom=struct.unpack('<90112H',raw)
    receipt=Rcp();receipt.generation=123;receipt.sectors=32767;receipt.digest[:]=bytes(range(32))
    vectors=[]
    def record(page,notice,first,want,profile=None):
        header=(want,notice.owner,profile if profile is not None else notice.profile,notice.mode,notice.bank,146+notice.save,notice.key_sequence,notice.serial&65535,notice.serial>>16,first)
        vectors.append(' '.join(map(str,header))+'\n'+' '.join(f'{v:04x}'for v in page)+'\n')
    for pr in (1,2,3):
        for mode in (1,2):
            n=Notice(BOOT,GEN,0xdecaf001,77,9,pr,mode,1,1)
            ext='.ASH' if pr==1 else '.ADB';files={f'F{i:03}'+ext:b'x' for i in range(256)}
            for first in (0,252):
                page=list(struct.unpack('<104H',oracle(receipt,n,files,first)));record(page,n,first,1)
                page[36]^=1;record(page,n,first,0)
                page[35]=0;page[36]=47;page[35]=(-sum(page))&65535;record(page,n,first,0)
    iv=a.iverilog_root.resolve();libs=iv/'lib/x86_64-linux-gnu/ivl';hw=ROOT/'Hardware';top='tb_atlas_native_office_dialog_page'
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);(d/'rom').write_text(''.join(f'{v:04x}\n'for v in rom));(d/'fixture').write_text(''.join(vectors))
        subprocess.run([str(iv/'bin/iverilog'),'-B',str(libs),'-g2012','-s',top,f'-P{top}.ENTRY={labels["ADP_VALIDATE"][1]}',f'-P{top}.RETURN_PC={labels["ADP_GUI_VALIDATED"][1]}','-o',str(d/'tb'),*[str(hw/x)for x in ('hack_cpu.sv','atlas_instruction_overlay.sv',top+'.sv')]],check=True)
        subprocess.run([str(iv/'bin/vvp'),'-M',str(libs),str(d/'tb'),f'+rom={d/"rom"}',f'+fixture={d/"fixture"}'],check=True)
    print('ROM',hashlib.sha256(raw).hexdigest())
if __name__=='__main__':main()
