"""Compiling executable transport mutants, plus nonwrapping ID edge."""
import argparse,os,subprocess,sys,tempfile
from pathlib import Path
from test_atlas_file_transport import ROOT,RTL,IDLE,FILL,QUEUED,READY,FENCED,BOOT,LEASE
src=(ROOT/'Hardware/atlas_file_transport.sv').read_text()
mutants=[
 ('arm-recovery','&&trusted_recovered&&fresh','&&fresh'),
 ('stale-lease','host_boot==req_boot&&host_lease==req_lease&&host_id==req_id','host_boot==req_boot&&host_id==req_id'),
 ('partial-submit','state==FILL&&cpu_words==REQUEST_WORDS&&next_id!=0','state==FILL&&cpu_words!=0&&next_id!=0'),
 ('request-overrun','cpu_words<REQUEST_WORDS','cpu_words<=REQUEST_WORDS'),
 ('early-ack','state==READY&&cpu_words==RESPONSE_WORDS','state==READY'),
 ('claim-cancel','assign host_cmd_ready=!rst&&!trusted_revoke&&!cancel_active&&armed&&tag_match','assign host_cmd_ready=!rst&&!trusted_revoke&&armed&&tag_match'),
 ('partial-capture','host_cmd==3\'d2&&host_words==REQUEST_WORDS','host_cmd==3\'d2'),
 ('partial-reply','host_cmd==3\'d3&&host_words==RESPONSE_WORDS','host_cmd==3\'d3'),
 ('guest-read-leak','(state==READY&&!cpu_io_write&&cpu_words<RESPONSE_WORDS)','((state==READY&&!cpu_io_write&&cpu_words<RESPONSE_WORDS)||(state==QUEUED&&!cpu_io_write))'),
 ('postclaim-fence','if(state==CLAIMED||state==RESPONSE||state==READY)begin\n                    state<=FENCED;armed<=0;','if(state==CLAIMED||state==RESPONSE||state==READY)begin\n                    state<=IDLE;armed<=0;'),
 ('revoke-priority','if(trusted_revoke)begin','if(trusted_revoke&&!host_cmd_valid)begin'),
 ('ram-read-shift','ram_addr=cpu_fire?cpu_words:host_words;','ram_addr=cpu_fire?cpu_words:host_words+1\'b1;'),
 ('response-overrun','host_words<RESPONSE_WORDS','host_words<=RESPONSE_WORDS'),
 ('stale-rearm','&&trusted_recovered&&fresh','&&trusted_recovered')]
def main():
 p=argparse.ArgumentParser();p.add_argument('--iverilog',required=True);p.add_argument('--vvp',required=True);p.add_argument('--ivl',required=True);a=p.parse_args()
 common=['--iverilog',a.iverilog,'--vvp',a.vvp,'--ivl',a.ivl]
 with tempfile.TemporaryDirectory() as td:
    for label,old,new in mutants:
        assert src.count(old)==1,(label,src.count(old))
        f=Path(td)/f'{label}.sv';f.write_text(src.replace(old,new,1))
        env=dict(os.environ,ATLAS_TRANSPORT_SOURCE=str(f))
        r=subprocess.run([sys.executable,str(ROOT/'Tools/test_atlas_file_transport.py'),*common],env=env,text=True,capture_output=True,timeout=45)
        assert r.returncode!=0 and 'AssertionError' in r.stderr and 'CalledProcessError' not in r.stderr,(label,r.stdout,r.stderr)
        print('REJECT executable RTL mutant:',label)
    # Exact same implementation with initial counter injected at the
    # last value in a source-only test fixture; no hierarchy mutation.
    anchor="next_id<=32'd1;"
    assert src.count(anchor)==1
    f=Path(td)/'id_edge.sv';f.write_text(src.replace(anchor,"next_id<=32'hffffffff;",1))
    exe=Path(td)/'id_edge.vvp'
    subprocess.run([a.iverilog,'-B',a.ivl,'-g2012','-s','tb_atlas_file_transport_cosim','-o',str(exe),str(f),str(ROOT/'Hardware/tb_atlas_file_transport_cosim.sv')],check=True)
    t=RTL([a.vvp,'-M',a.ivl,str(exe)])
    try:
        assert t.arm(BOOT,LEASE)['armed']
        raw=bytes((i&255 for i in range(564)));r=t.fill(raw);assert r['id']==0xffffffff and t.capture(r)==raw
        response=bytes((i&255 for i in range(124)));assert t.publish(response)==response
        x=t.op(1,1);assert x['state']==FENCED and x['crej'] and not x['armed']
        assert not t.arm(BOOT,LEASE+1)['armed']
        print('PASS final 0xffffffff ID accepted once; exhaustion blocks rearm and reuse')
    finally:t.close()
 print(f'PASS {len(mutants)} compiling RTL mutants and ID-wrap edge')
if __name__=='__main__':main()
