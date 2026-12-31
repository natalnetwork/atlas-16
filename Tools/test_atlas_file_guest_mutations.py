"""Compiling DOS2e RTL and DOS2f trusted reference mutation acceptance."""
import argparse,os,subprocess,tempfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def main(iv):
    sources=[
        ('no retire on writes','access_ok&&cpu_retire&&cpu_write_intent','access_ok&&cpu_write_intent'),
        ('RMW as write','cpu_write_intent&&!cpu_read_intent','cpu_write_intent'),
        ('IRQ access','service_active&&!irq_context&&cpu_select','service_active&&cpu_select'),
        ('untrusted service entry','hack_plus&&service_active&&!irq_context','hack_plus&&!irq_context'),
        ('classic access','hack_plus&&service_active','service_active'),
        ('owner loss not revoked','(armed&&!match_live)','1\'b0'),
        ('ACK ignores unread latch','(cpu_wdata!=3||(!latch_valid&&!fetch_pending))','1\'b1'),
        ('fetch over unread latch','!latch_valid&&!fetch_pending;','!fetch_pending;'),
        ('peek consumes before retirement','access_ok&&cpu_retire&&cpu_read_intent&&!cpu_write_intent','access_ok&&cpu_read_intent&&!cpu_write_intent'),
        ('retain data after consume','if(take_word)begin latch_valid<=0;held_word<=0;end','if(take_word)begin latch_valid<=1;end'),
        ('CPU reset does not revoke','cpu_rst||trusted_revoke','trusted_revoke'),
    ]
    text=(ROOT/'Hardware/atlas_file_guest_mmio.sv').read_text()
    with tempfile.TemporaryDirectory() as td:
        d=Path(td)
        for i,(name,old,new) in enumerate(sources):
            assert text.count(old)==1,(name,text.count(old))
            p=d/f'm{i}.sv';p.write_text(text.replace(old,new,1))
            env=dict(os.environ,ATLAS_GUEST_MMIO_SOURCE=str(p))
            r=subprocess.run(['python',str(ROOT/'Tools/test_atlas_file_guest_mmio.py'),'--iverilog-root',str(iv)],env=env,capture_output=True,text=True,timeout=120)
            assert r.returncode!=0 and 'AssertionError' in r.stderr and 'CalledProcessError' not in r.stderr,(name,r.stdout,r.stderr)
            print('PASS rejected RTL mutant:',name,flush=True)
        s=(ROOT/'Software/simulator/atlas_write_admission.js').read_text()
        js=[
            ('owner identity','this.#deps.owner()!==grant','this.#deps.owner()?.owner!==grant.owner'),
            ('recovery identity','this.#deps.recovery()!==recoveryProof','false'),
            ('generation receipt','!same(r,observed)','false'),
            ('post-bind observation','!same(s.ticket.receipt,exactReceipt(this.#deps.observe()))','false'),
            ('mount identity','m===s.mount&&',''),
            ('ongoing owner identity','this.#deps.owner()===s.owner','this.#deps.owner()?.owner===s.owner.owner'),
            ('spent owner','this.#usedOwner.has(grant)||',''),
            ('reject generation zero','if(n<0n||n>MAX)','if(n<=0n||n>MAX)'),
            ('sector bounds','r.sectors<2||r.sectors>32767','r.sectors<1||r.sectors>0xffffffff'),
            ('spent recovery','this.#usedRecovery.has(recoveryProof)','false'),
            ('lease exhaustion','this.#high===MAX','false'),
            ('revocation identity','this.#deps.revocation()!==proof','false'),
            ('bad bind epoch','!uint32(epoch)||',''),
            ('pending activation uses equal copy','s.ticket!==ticket||s.phase!=="PENDING"','s.ticket.owner!==ticket?.owner||s.phase!=="PENDING"'),
        ]
        for i,(name,old,new) in enumerate(js):
            assert s.count(old)==1,(name,s.count(old))
            p=d/f'm{i}.js';p.write_text(s.replace(old,new,1))
            subprocess.run(['node','--check',str(p)],check=True)
            r=subprocess.run(['node',str(ROOT/'Software/simulator/test_atlas_write_admission.cjs')],env=dict(os.environ,ATLAS_WRITE_ADMISSION_SOURCE=str(p)),capture_output=True,text=True)
            assert r.returncode!=0 and 'AssertionError' in r.stderr,(name,r.stdout,r.stderr)
            print('PASS rejected trusted JS mutant:',name,flush=True)
    print('PASS',len(sources),'RTL and',len(js),'JS compiling mutants')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--iverilog-root',required=True,type=Path);a=p.parse_args();main(a.iverilog_root.resolve())
