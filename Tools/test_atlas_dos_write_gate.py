"""DOS2k: one linked native banked owner/file gate, typed AFW1 construction."""
import argparse,hashlib,struct,subprocess,tempfile,json,zlib
from pathlib import Path
from package_atlas_dir_glob import profile_source
from atlas_dos_native_check import build
from test_atlas_file_guest_mmio import Peer,IDLE,FENCED
from test_atlas_file_store_arm import Native
from test_atlas_file_rpc import ROOT,GenerationStore,build_image,parse_image,req,md,decode,BEGIN,CHUNK,STATUS,COMMIT,ABORT,RELEASE
from test_atlas_dos_metadata import header
from test_atlas_dos_snapshot import record
from test_atlas_file_journal import OK,RESOLVED,PROPOSED,CLEAR,FENCE

# This layout is private to the candidate. Deliberately never preload
# the AFW1 frame or CRC; native code must generate them.
ARM,RESULT=3616,3617
BOOT=3618;EPOCH=3622;OP=3624;FLAGS=3625;LENGTH=3626;TX=3627;OFFSET=3629;NAME=3631
PAYLOAD=4736
class Linked(Peer):
    def op(self,op,a=0,b=0,c=0):
        self.p.stdin.write(f'{op:x} {a:x} {b:x} {c:x}\n');self.p.stdin.flush()
        line=self.p.stdout.readline()
        if not line.startswith('R '):
            raise AssertionError(('fixture response',op,a,b,c,line,self.p.poll()))
        from test_atlas_file_guest_mmio import FIELDS
        r=dict(zip(FIELDS,map(lambda x:int(x,16),line.split()[1:]),strict=True));self.ops+=1
        if not r['hvalid']:assert r['hdata']==0
        return r
    def ram(self,a,v):return self.op(14,a,v)
    def read(self,a):return self.op(10,a)['data']
    def mem(self,a,words):
        for i,v in enumerate(words):self.ram(a+i,v)
    def owner(self,snapshot,owner,mode=2,bank=1):
        es=parse_image(snapshot.image).entries
        self.op(15,len(es),owner,mode|(bank<<8))
        for i,w in enumerate(header(snapshot.image)):self.op(16,i,w)
        for i,e in enumerate(es):
            for j,w in enumerate(record(e,i)):self.op(17,i*16+j,w)
        self.op(18)
        r=self.op(19,10000000)
        assert r['data']==1 and self.read(3527)==owner and self.read(3521)==2 and self.read(3254)==1 and self.read(3526)==0,r
        return r
    def prepare(self,host,op,*,name=b'',payload=b'',offset=0,txid=0,flags=0,mutate=None):
        # Fill entire staging payload with nonzero poison; the native
        # serializer must mask odd tail and zero all unused wire bytes.
        def ws(v,n):return [(v>>(16*i))&65535 for i in range(n)]
        self.mem(BOOT,ws(host.boot,4)+ws(host.epoch,2))
        self.mem(OP,[op,flags,len(payload),*ws(txid,2),*ws(offset,2),*struct.unpack('<8H',name.ljust(16,b'\0'))])
        block=(payload+b'\xa7'*(512-len(payload)))
        self.mem(PAYLOAD,struct.unpack('<256H',block))
        # Nonzero previous reply and wire staging exercise scrub.
        self.ram(4096,0xface);self.ram(4377,0xbeef);self.ram(4380,0xaaaa);self.ram(4441,0xffff)
        if mutate:mutate(self)
        self.ram(ARM,1);self.op(3)
    def fill_typed(self,host,op,**kw):
        self.prepare(host,op,**kw)
        return self.op(1,1000000,3)
    def drain_linked(self,expected=1):
        r=self.op(1,1000000,2);assert r['result']==expected,r
        raw=struct.pack('<62H',*(self.read(4380+i) for i in range(62)))
        return r,raw
    def crc_counts(self):
        return tuple(self.op(k,0)['data']|(self.op(k,1)['data']<<16) for k in (24,25))
    def hardware_counts(self):
        names=('words','controls','status_reads','cap_reads','result_reads','sessions','busy_ticks','fallbacks','driver_retires','irq_busy','clean','last_cap','last_cap_alu')
        return {name:self.op(26,i,0)['data']|(self.op(26,i,1)['data']<<16) for i,name in enumerate(names)}
    def assert_clean(self):
        for a in (ARM,*range(BOOT,3640),4096,4097,4377,4500,4513,4736,4991,3523,3524,3525,3526):
            assert self.read(a)==0,(a,self.read(a))
        # neighbors are never overwritten.
        assert self.read(4095)==0x1234 and self.read(4992)==0xabcd
        assert self.op(21)['data']==1

def scenario(vvp,exe,rom,labels,host_exe,root,*,hardware_profile=None):
    root.mkdir();(root/'journal').mkdir(mode=0o700)
    store=GenerationStore.initialize(root/'store',build_image({'OLD.TXT':b'a'}));old=store.read()
    args=dict(entry='DOS1D_APP_BOUNDARY',return_='KEY_POLL',read='APP_READ',commit='APP_COMMIT',timer='TIMER_ISR',
              call='DOS2K_CALL',done='DOS2K_DONE',trap='DOS2K_TRAP',page='DOS2K_PAGE',ret='DOS2K_RETURN_WRITE',crc='DOS2K_REQUEST_CRC',txpc='DOS2K_TRANSPORT',replycrc='DOS2K_CRC_INIT',semantic='DOS2K_RESPONSE_SEMANTIC')
    if 'DOS2L_CRC_DRIVER' in labels:
        args.update(soft_req='DOS2L_REQUEST_SOFT',soft_reply='DOS2L_REPLY_SOFT',hw_start='DOS2L_CRC_DRIVER',hw_end='DOS2L_CRC_END')
        if hardware_profile in ('serial','parallel','bad_count','bad_reply_crc'):args['irqpc']='DOS2L_CRC_PUSHED'
    a=Linked([*vvp,str(exe),f'+rom={rom}']+[f'+{k.rstrip("_")}={labels[v][1]}' for k,v in args.items()])
    host=Native([str(host_exe)],root,True);host.owner=7
    trace=hashlib.sha256();frames=0;rows=[]
    try:
        # Same actual CPU executes native owner publication and then
        # common write gate and bank5 body; only the initial app/metadata
        # proof and typed command are trusted fixture inputs.
        print('starting native owner publication',flush=True)
        owner_result=a.owner(old,host.owner);print('actual owner published',owner_result,flush=True)
        host.bind(old.receipt,lease=1)
        assert a.arm(host.boot,host.lease,host.owner)['armed']
        a.ram(4095,0x1234);a.ram(4992,0xabcd)
        def exchange(op,*,corrupt=None,**kw):
            nonlocal frames
            base=a.op(10,RESULT);before_crc=a.crc_counts()
            print('request',op,kw.get('offset',0),flush=True);expected=host.wire(op,**kw);q=a.fill_typed(host,op,**kw);assert q['req'] and q['result']==0,q
            got=a.capture(q);assert got==expected,(op,got.hex(),expected.hex())
            r=host.raw(got,ingress=host.ingress(boot=q['boot'],lease=q['lease'],owner=q['owner']));trace.update(got+r);frames+=1
            if corrupt:r=corrupt(r)
            a.publish(r);rr,raw=a.drain_linked(3 if corrupt else 1);a.assert_clean()
            if corrupt:assert rr['fenced'] and raw==bytes(124)
            else:assert rr['state']==IDLE and raw==r
            after_crc=a.crc_counts()
            rows.append(dict(op=op,request_crc_retires=after_crc[0]-before_crc[0],reply_crc_retires=after_crc[1]-before_crc[1],build_submit_retires=q['retires']-base['retires'],verify_return_retires=rr['retires']-q['retires'],total_retires=rr['retires']-base['retires'],sim_clocks=rr['clocks']-base['clocks'],payload=len(kw.get('payload',b'')),corrupt=bool(corrupt)))
            return None if corrupt else decode(raw)
        # Malformed typed input: each must finish before transport and
        # leave all private staging zero. No backend invocation.
        invalid=[
            (7,{}),(0,{}),(BEGIN,dict(name=b'A',payload=b'')),
            (BEGIN,dict(name=b'A',payload=md(b''),flags=2)),
            (BEGIN,dict(name=b'A',payload=md(b''),txid=1)),
            (BEGIN,dict(name=b'A',payload=md(b''),offset=4*1024*1024+1)),
            (BEGIN,dict(name=b'A',payload=md(b''),mutate=lambda x:x.mem(BOOT,[0]*4))),
            (BEGIN,dict(name=b'A',payload=md(b''),mutate=lambda x:x.mem(EPOCH,[0]*2))),
            (CHUNK,dict(txid=1,payload=b'')),(CHUNK,dict(txid=0,payload=b'x')),
            (CHUNK,dict(txid=1,name=b'X',payload=b'x')),
            (CHUNK,dict(txid=1,flags=1,payload=b'x')),
            (CHUNK,dict(txid=1,offset=4*1024*1024-1,payload=b'xy')),
            (STATUS,dict(txid=1,payload=b'x')),(COMMIT,dict(txid=1,offset=1)),
            (CHUNK,dict(txid=1,payload=b'x',mutate=lambda x:x.ram(LENGTH,513))),
            (CHUNK,dict(txid=1,payload=b'x',mutate=lambda x:x.ram(LENGTH,65535)))]
        for op,kw in invalid:
            before=a.op(10,RESULT);x=a.fill_typed(host,op,**kw)
            assert x['result']==2 and not x['req'] and x['writes']==before['writes'] and x['cmds']==before['cmds'],x
            a.assert_clean()
        print('PASS',len(invalid),'malformed typed requests denied locally',flush=True)
        a.op(20)
        # Exact max file size with invalid name exercises a legitimate
        # 32-bit upper boundary and a verified C error.
        assert exchange(BEGIN,name=b'_BAD',offset=4*1024*1024,payload=md(b''))['code']=='BAD_NAME'
        assert a.op(23)['data']==1,(hardware_profile,a.hardware_counts())
        # The trusted broker's epoch is independent from the typed
        # descriptor. An old/forged epoch must receive STALE_GRANT,
        # not permission even though the native AFW1 CRC is correct.
        base=a.op(10,RESULT);before_crc=a.crc_counts()
        q=a.fill_typed(host,BEGIN,name=b'NO.TXT',offset=0,payload=md(b''),mutate=lambda x:x.ram(EPOCH,host.epoch+1))
        assert q['req'] and q['owner']==host.owner
        got=a.capture(q)
        assert got==host.wire(BEGIN,name=b'NO.TXT',offset=0,payload=md(b''),epoch=host.epoch+1)
        rejected=host.raw(got,ingress=host.ingress(boot=q['boot'],lease=q['lease'],owner=q['owner']))
        assert decode(rejected)['code']=='STALE_GRANT';a.publish(rejected);rr,check=a.drain_linked();a.assert_clean()
        assert check==rejected and store.read()==old
        frames+=1;trace.update(got+rejected)
        after_crc=a.crc_counts()
        rows.append(dict(op=BEGIN,request_crc_retires=after_crc[0]-before_crc[0],reply_crc_retires=after_crc[1]-before_crc[1],build_submit_retires=q['retires']-base['retires'],verify_return_retires=rr['retires']-q['retires'],total_retires=rr['retires']-base['retires'],sim_clocks=rr['clocks']-base['clocks'],payload=32,stale_epoch=True))
        data=bytes(range(256))*2+b'xyz'
        r=exchange(BEGIN,name=b'LINK.BIN',offset=len(data),payload=md(data));assert r['code']=='OK';t=r['txid']
        assert exchange(CHUNK,txid=t,offset=65535,payload=b'x')['code']=='BAD_OFFSET'
        for pos in range(0,len(data),512):
            chunk=data[pos:pos+512];r=exchange(CHUNK,txid=t,offset=pos,payload=chunk);assert r['got']==pos+len(chunk)
        assert exchange(STATUS,txid=t)['state']==1
        assert exchange(COMMIT,txid=t)['outcome']=='COMMITTED'
        assert exchange(COMMIT,txid=t)['outcome']=='COMMITTED'
        assert exchange(RELEASE,txid=t)['code']=='OK'
        assert host.state()['phase']==RESOLVED
        assert store.read_retained(old.receipt)==old
        first=store.read();assert {e.name:e.data for e in parse_image(first.image).entries}['LINK.BIN']==data
        a.op(8,0);host.finish();assert host.state()['phase']==CLEAR
        # Fresh owner publication on the new exact synthetic generation.
        a.owner(first,host.owner,bank=2);host.bind(first.receipt,lease=2)
        assert a.arm(host.boot,host.lease,host.owner)['armed']
        a.ram(4095,0x1234);a.ram(4992,0xabcd)
        r=exchange(BEGIN,name=b'LOST.TXT',offset=0,payload=md(b''));t=r['txid']
        # A CRC-valid but semantically impossible COMMITTED state (state0)
        # must be rejected before ACK, even after real persistent save.
        def impossible(raw):
            b=bytearray(raw);assert decode(b)['outcome']=='COMMITTED';b[23]=0;b[120:]=struct.pack('<I',zlib.crc32(b[:120]));return bytes(b)
        exchange(COMMIT,txid=t,corrupt=impossible)
        after=store.read();assert after.receipt.generation==2 and host.recover()==(OK,PROPOSED,after.receipt)
        a.op(8,0);host.finish()
        assert {e.name:e.data for e in parse_image(after.image).entries}=={'OLD.TXT':b'a','LINK.BIN':data,'LOST.TXT':b''}
        host.stop()
        last=a.op(10,RESULT);hw=a.hardware_counts() if hardware_profile is not None else {};a.close()
        result=dict(invalid_typed=len(invalid),stale_epoch_rejected=True,irq_count=1,actual_total_retires=last['retires'],actual_total_sim_clocks=last['clocks'],native_puts=last['writes'],native_fetches=last['fetches'],native_reads=last['reads'],frames=frames,wire_sha256=trace.hexdigest(),final_image_sha256=after.receipt.sha256,final_generation=2,owner_publication_retires=owner_result['retires'],rows=rows,physical=False)
        if hardware_profile is not None:
            result.update(hardware_counts=hw,software_fallbacks=hw['fallbacks'])
        return result
    finally:
        if a.p.poll() is None:a.p.kill()
        a.p.wait();host.abort()

def check_link_preservation(prior,new):
    old,_,oldlabels,oldbudget,_=prior;raw,_,labels,budget,_=new
    assert oldbudget['common_original_words']==23456
    a=struct.unpack('<90112H',old);b=struct.unpack('<90112H',raw)
    # Existing common and initialized pages are instruction-identical
    # after normalizing only linker-generated A-target relocations.
    gate_map={v[1]:labels[k][1] for k,v in oldlabels.items() if k.startswith('OVERLAY_GATE_')}
    assert len(gate_map)==oldbudget['gate_count']
    for k,v in oldlabels.items():
        if not k.startswith('OVERLAY_GATE_') and k!='IR2_RESERVED_5':assert labels[k]==v,(k,v,labels.get(k))
    sections=[('common',0,oldbudget['common_original_words'])]
    sections += [(f'page{i}',24576+i*8192,oldbudget[f'page{i}_words']) for i in (0,1,2,3,4,6,7)]
    changed={};total=0
    for name,start,n in sections:
        count=0
        for i in range(start,start+n):
            if a[i]!=b[i]:
                assert a[i]<32768 and a[i] in gate_map and b[i]==gate_map[a[i]],(name,i,a[i],b[i])
                count+=1
        changed[name]=count;total+=n
    return dict(compared_initialized_words=total,only_far_gate_relocation=changed,nonrelocation_changes=0)
def main():
    p=argparse.ArgumentParser();p.add_argument('font',type=Path);p.add_argument('--iverilog-root',required=True,type=Path);p.add_argument('--report',type=Path);a=p.parse_args()
    base=profile_source(a.font,True)
    opts=dict(profile=8,lookup_recheck=True,phase_isolation=True,owner_publish=True,cold_messages=True)
    prior=build(base,**opts);raw,manifest,labels,budget,gates=build(base,**opts,file_gate_candidate=True)
    assert 'DOS2K_CALL' in labels and labels['DOS2K_PAGE'][0]==5
    assert prior[0]!=raw and budget['common_linked_words']<=24576
    preservation=check_link_preservation(prior,(raw,manifest,labels,budget,gates))
    iv=a.iverilog_root.resolve();ivl=iv/'lib/x86_64-linux-gnu/ivl'
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);rom=d/'rom';exe=d/'rtl';host=d/'host'
        rom.write_text(''.join(f'{w:04x}\n' for w in struct.unpack('<90112H',raw)))
        files=('hack_cpu.sv','atlas_instruction_overlay.sv','atlas_cpu_bank.sv','atlas_bank_window.sv','atlas_file_transport.sv','atlas_file_guest_mmio.sv','tb_atlas_dos_write_gate.sv')
        subprocess.run([str(iv/'bin/iverilog'),'-B',str(ivl),'-g2012','-s','tb_atlas_dos_write_gate','-o',str(exe),*[str(ROOT/'Hardware'/n) for n in files]],check=True)
        src=[ROOT/'Tools/atlas_file_store_process_fixture.c',*[ROOT/'Software/tools'/n for n in ('atlas_file_store.c','atlas_file_durable.c','atlas_file_journal.c','atlas_file_rpc.c')]]
        subprocess.run(['cc','-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic','-pthread','-I'+str(ROOT/'Software/tools'),*map(str,src),'-lcrypto','-o',str(host)],check=True)
        r=scenario([str(iv/'bin/vvp'),'-M',str(ivl)],exe,rom,labels,host,d/'scenario')
        result=dict(r,budget=budget,link_preservation=preservation,rom_sha=hashlib.sha256(raw).hexdigest())
        print(json.dumps(result,indent=2))
        if a.report:a.report.write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()
