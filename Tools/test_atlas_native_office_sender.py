"""Test-only real synchronous CPU fixture, fixed private stream sequence.
No guest API, no production freeze/transport, no physical access.
"""
import argparse,struct,subprocess,tempfile
from pathlib import Path
from atlas_atx3_banked import ROOT,load_source,first_pass,second_pass
from atlas_native_office_identity import PROFILES,expected_image
def main():
    p=argparse.ArgumentParser();p.add_argument('--profile',choices=tuple(PROFILES),required=True);p.add_argument('--dump',type=Path,required=True);p.add_argument('--iverilog-root',type=Path,required=True);p.add_argument('--mutation',choices=('drop-owner','drop-epoch','drop-post','drop-ack-offset'));p.add_argument('--stream-out',type=Path);a=p.parse_args()
    from atlas_native_office_sender import source
    raw=expected_image(a.profile);n=len(raw)//2
    state=tuple(int(v,16) for v in a.dump.read_text().splitlines()[-1].split())
    size=64+struct.unpack_from('<H',raw,16)[0];assert len(state)==512 and not any(state[:70]+state[size:])
    code=struct.unpack('<'+'H'*n,raw);stream=code+state[:size];total=len(stream)
    # Status: OK(0), rejected(1), busy(2), complete(3), revoked(4).
    # Phase: idle(0), active(1), complete(2), revoked(3).
    ctx=(1,10,77,4,2,0) # freeze flag, monotonic epoch, owner, version, mode, bank
    z=(0,)*256;events=[]
    def add(op,sid,ack,ackn,result,phase,cursor,ready=0,buf=z,readat=0,readn=0,c=ctx,drift=0):
        events.append(((op,sid,ack,ackn,*c,drift,result,phase,cursor,ready,readat,readn),tuple(buf)))
    add(2,1,0,0,1,0,0)
    add(1,0,0,0,1,0,0)
    add(1,32768,0,0,1,0,0)
    add(1,1,0,0,1,0,0,c=(0,*ctx[1:]))
    add(1,1,0,0,0,1,0)
    add(1,2,0,0,2,1,0)
    add(2,2,0,0,1,1,0)
    add(3,1,0,0,1,1,0)
    for off in range(0,total,256):
        data=stream[off:off+256];chunk=data+(0,)*(256-len(data))
        add(2,1,0,0,0,1,off,len(data),chunk,off,len(data))
        add(2,1,0,0,2,1,off,len(data),chunk)
        add(3,2,off,len(data),1,1,off,len(data),chunk)
        add(3,1,off+1,len(data),1,1,off,len(data),chunk)
        add(3,1,off,len(data)-1,1,1,off,len(data),chunk)
        end=off+len(data);terminal=end==total
        add(3,1,off,len(data),3 if terminal else 0,2 if terminal else 1,end)
        add(3,1,off,len(data),3 if terminal else 1,2 if terminal else 1,end)
    add(2,1,0,0,3,2,total)
    add(1,1,0,0,1,2,total)
    add(1,2,0,0,1,2,total) # same freeze epoch cannot be re-used
    c2=(1,11,77,4,2,0)
    add(1,2,0,0,0,1,0,c=c2)
    add(2,2,0,0,4,3,0,readat=0,readn=256,c=c2,drift=1)
    add(2,2,0,0,4,3,0,c=c2)
    add(1,2,0,0,1,3,0,c=c2)
    add(1,3,0,0,1,3,0,c=c2)
    c3=(1,12,77,5,2,1);data=stream[:256]
    add(1,3,0,0,0,1,0,c=c3)
    add(2,3,0,0,0,1,0,256,data,0,256,c=c3)
    add(99,99,0,0,4,3,0,c=(1,12,78,5,2,1)) # even malformed request revokes stale
    add(2,3,0,0,4,3,0,c=c3)
    c4=(1,13,77,6,1,0)
    add(1,4,0,0,0,1,0,c=c4)
    add(2,4,0,0,0,1,0,256,data,0,256,c=c4)
    add(4,4,0,0,4,3,0,c=c4)
    add(2,4,0,0,4,3,0,c=c4)
    # A changed epoch, bank, version, mode or loader-valid must independently revoke.
    for sid,field,new in ((5,1,99),(6,3,9),(7,4,2),(8,5,1),(9,0,0)):
        c=(1,20+sid,77,7,1,0)
        add(1,sid,0,0,0,1,0,c=c)
        add(2,sid,0,0,0,1,0,256,data,0,256,c=c)
        bad=list(c);bad[field]=new
        add(3,sid,0,256,4,3,0,c=tuple(bad))
        add(2,sid,0,0,4,3,0,c=c)
    asm=['@143','A=M','0;JMP']+load_source().splitlines()+source(a.profile,a.mutation).splitlines()+['(SEND_DONE)','@SEND_DONE','0;JMP']
    labels=first_pass(asm);sym=labels.copy();rom=[int(v,2) for v in second_pass(asm,sym)];assert sym==labels
    with tempfile.TemporaryDirectory() as d:
        t=Path(d);(t/'rom').write_text(''.join(f'{v:04x}\n' for v in rom+[0]*(32768-len(rom))))
        def hw(v):return ' '.join(f'{w:04x}' for w in v)+'\n'
        with (t/'vec').open('w') as f:
            f.write(f'{n} {size} {len(events)}\n'+hw(code)+hw(state))
            for hdr,buf in events:f.write(' '.join(map(str,hdr))+'\n'+hw(buf))
        tool=a.iverilog_root.resolve();libs=tool/'lib/x86_64-linux-gnu/ivl';h=ROOT/'Hardware'
        subprocess.run([str(tool/'bin/iverilog'),'-B',str(libs),'-g2005-sv','-s','tb_native_office_sender','-o',str(t/'tb'),str(h/'hack_cpu.sv'),str(h/'tb_native_office_sender.sv')],check=True)
        args=[str(tool/'bin/vvp'),'-M',str(libs),str(t/'tb'),f'+rom={t/"rom"}',f'+fixture={t/"vec"}',f'+load_pc={labels["ATX3_LOAD"]}',f'+send_pc={labels["OFFICE_SEND"]}',f'+copy_pc={labels["SLICE_WRITE"]}',f'+done={labels["SEND_DONE"]}',f'+stream={t/"stream"}']
        q=subprocess.run(args,capture_output=True,text=True,timeout=120);print(q.stdout,q.stderr);assert q.returncode==0
        actual=[]
        for line in (t/'stream').read_text().splitlines():
            off,count,*words=map(lambda v:int(v,16),line.split())
            assert off==len(actual) and count==len(words)==min(256,total-off)
            actual.extend(words)
        assert len(actual)==total and tuple(actual)==stream
        if a.stream_out:
            with a.stream_out.open('xb') as out:out.write(struct.pack('<'+'H'*total,*actual))
    print('PASS',a.profile,len(events),'native sender operations, nine actual staged chunks recovered;',labels['SEND_DONE']-labels['OFFICE_SEND'],'sender+slice ROM words')
if __name__=='__main__':main()
