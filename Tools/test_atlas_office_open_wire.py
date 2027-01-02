"""Private inverse Office wire: canonical on-disk state in bounded chunks.
Native observations are modeled, not evidence of physical board authority.
"""
import argparse, ctypes as C, os, struct, subprocess, tempfile, zlib
from pathlib import Path
from test_atlas_file_rpc import ROOT, Rcp, Ingress, rcp, GenerationStore, build_image, CODE
from test_atlas_office_projection_store import samples
from test_atlas_office_wire import mutate
P=C.c_void_p
PIN=bytes.fromhex('abb0e864761b57bd3c5ab82f65b7416ada54a15fe7b7846153810e1a31f206e3')
class Observed(C.Structure):
    _fields_=[('ingress',Ingress),('receipt',Rcp),('rom',C.c_uint8*32),
        ('transport_epoch',C.c_uint32),('version',C.c_uint32),('offset',C.c_uint32),('candidate_crc',C.c_uint32),
        ('session',C.c_uint16),('freeze_epoch',C.c_uint16),('total',C.c_uint16),('count',C.c_uint16),
        *((k,C.c_uint8) for k in ('profile','scope','mode','old_bank','current_bank','exclusive','receiving','scrubbed','crc_verified'))]
Observe=C.CFUNCTYPE(C.c_int,P,C.POINTER(Observed))
class Provider(C.Structure): _fields_=[('context',P),('observe',Observe)]
class Result(C.Structure):
    _fields_=[('version',C.c_uint32),('candidate_crc',C.c_uint32),('session',C.c_uint16),
              ('freeze_epoch',C.c_uint16),('length',C.c_uint16),('kind',C.c_uint8),
              ('old_bank',C.c_uint8),('current_bank',C.c_uint8)]
def request(g,e,p,v,s,f,n,off,flags,op=1,crc=0):
    raw=struct.pack('<4sBBHQIHHIIHHB3xI516x',b'ADC1',3,op,flags,g.boot,e,g.owner,n,v,off,s,f,p,crc)
    assert len(raw)==560
    return raw+struct.pack('<I',zlib.crc32(raw))
def build(path):
    src=ROOT/'Software/tools'
    subprocess.run(['cc','-O2','-std=c11','-Wall','-Wextra','-Werror','-pedantic','-fPIC','-shared','-I',str(src),
        *(str(src/n) for n in ('atlas_document_capture.c','atlas_app_state_codec.c')),
        os.environ.get('ATLAS_OFFICE_OPEN_WIRE_SOURCE',str(src/'atlas_office_open_wire.c')),'-lcrypto','-o',str(path)],check=True)
def bind(l):
    for name,types,ret in [('prepare',[C.POINTER(Ingress),C.POINTER(Rcp),C.c_uint32,C.c_uint8,P,P,C.c_size_t,P,C.c_size_t,C.POINTER(Provider),C.POINTER(P)],C.c_uint16),
        ('exchange',[P,P,C.c_size_t,P,C.c_size_t],C.c_int),('take',[P,C.POINTER(Result)],C.c_uint16),
        ('phase_get',[P],C.c_int),('close',[P],None)]:
        fn=getattr(l,'atlas_office_open_wire_'+name);fn.argtypes=types;fn.restype=ret
    return l
def main():
    ap=argparse.ArgumentParser();ap.add_argument('sheet',type=Path);ap.add_argument('db',type=Path);ap.add_argument('db2',type=Path);a=ap.parse_args()
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);build(d/'lib.so');l=bind(C.CDLL(str(d/'lib.so')))
        g=Ingress(1,2,77);r=rcp(GenerationStore.initialize(d/'store',build_image({'README.TXT':b'Atlas16'})).read().receipt)
        pin=(C.c_uint8*32).from_buffer_copy(PIN);epoch=3
        exchanges=0;faults=0
        def code(rc,w):assert rc==CODE[w],(rc,w)
        for p,(_,image,state,payload,kind) in enumerate(samples((a.sheet,a.db,a.db2)),1):
            total=len(state);checksum=zlib.crc32(state)
            o=Observed();fault=None;calls=0
            def reset():
                nonlocal fault
                fault=None;o.ingress=g;o.receipt=r;o.rom[:]=pin;o.transport_epoch=epoch;o.version=7;o.offset=0;o.candidate_crc=0
                o.session=5;o.freeze_epoch=6;o.total=total;o.count=60;o.profile=p;o.scope=1;o.mode=2;o.old_bank=o.current_bank=1
                o.exclusive=o.receiving=1;o.scrubbed=o.crc_verified=0
            def alter(x,key,value):
                if key=='rom':x.rom[0]^=1
                elif key=='receipt':x.receipt.digest[0]^=1
                elif key in ('boot','lease','owner'):setattr(x.ingress,key,value)
                else:setattr(x,key,value)
            @Observe
            def observe(ctx,out):
                nonlocal calls
                calls+=1;x=Observed.from_buffer_copy(bytes(o))
                if fault and fault[0]==calls:alter(x,*fault[1:])
                out[0]=x;return 0
            provider=Provider(None,observe)
            def prepare(im=image,pl=payload,expected='OK',profile=p):
                h=P();code(l.atlas_office_open_wire_prepare(C.byref(g),C.byref(r),epoch,profile,pin,im,len(im),pl,len(pl),C.byref(provider),C.byref(h)),expected)
                assert bool(h)==(expected=='OK');return h
            def packet(off,op=1,crc=0):return request(g,epoch,p,7,5,6,total,off,6,op,crc)
            def exchange(h,req,ok=True,phase=4):
                nonlocal exchanges,faults
                out=C.create_string_buffer(b'X'*124,124);rc=l.atlas_office_open_wire_exchange(h,req,len(req),out,124);exchanges+=1
                if ok:assert rc==0,(rc,l.atlas_office_open_wire_phase_get(h))
                else:
                    assert rc!=0 and out.raw==b'X'*124 and l.atlas_office_open_wire_phase_get(h)==phase
                    faults+=1
                return out.raw
            def response(raw,op,off,n,phase):
                head=struct.unpack('<4sBBHQIHBBIIIQIHHBB2xI',raw[:60])
                assert head==(b'ADR1',3,op,0,g.boot,epoch,g.owner,phase,6,7,off+n,total,r.generation,r.sectors,5,6,p,n,checksum),head
                assert raw[60:120]==state[off:off+n].ljust(60,b'\0'),(off,n)
                assert struct.unpack_from('<I',raw,120)[0]==zlib.crc32(raw[:120])
            def take(h,w):
                x=Result();C.memset(C.byref(x),0x5a,C.sizeof(x));before=bytes(x)
                code(l.atlas_office_open_wire_take(h,C.byref(x)),w)
                if w!='OK':assert bytes(x)==before
                return x
            def chunks(h):
                for off in range(0,total,60):
                    n=min(60,total-off);o.offset=off;o.count=n
                    response(exchange(h,packet(off)),1,off,n,2 if off+n==total else 1)
                o.scope=2;o.offset=total;o.count=0;o.crc_verified=1;o.candidate_crc=checksum
            def commit(h):
                chunks(h);response(exchange(h,packet(total,2,checksum)),2,total,0,3)
            def delivered():
                o.scope=3;o.current_bank=0;o.exclusive=o.receiving=0;o.scrubbed=1
            reset();h=prepare();take(h,'INCOMPLETE');commit(h);take(h,'INCOMPLETE')
            o.scope=4;take(h,'INCOMPLETE');delivered()
            got=take(h,'OK');assert (got.version,got.candidate_crc,got.session,got.freeze_epoch,got.length,got.kind,got.old_bank,got.current_bank)==(7,checksum,5,6,total,kind,1,0)
            take(h,'INCOMPLETE');reset();exchange(h,packet(0),False,5);l.atlas_office_open_wire_close(h)
            # Every transport field, reserved region and checksum is bound.
            for i in (0,4,5,6,8,16,20,22,24,28,32,34,36,37,40,44,559,560):
                reset();h=prepare();exchange(h,mutate(packet(0),i,i!=560),False);take(h,'STALE_GRANT');l.atlas_office_open_wire_close(h)
            for key,val in [('version',8),('session',6),('freeze_epoch',7),('profile',0),('scope',2),('mode',1),('old_bank',0),('current_bank',0),('exclusive',0),('receiving',0),('scrubbed',1),('crc_verified',1),('candidate_crc',1),('total',total+2),('count',59),('offset',2),('transport_epoch',4),('owner',78),('boot',2),('lease',3),('receipt',0),('rom',0)]:
                for when in (1,2):
                    reset();h=prepare();fault=(calls+when,key,val);exchange(h,packet(0),False);l.atlas_office_open_wire_close(h)
            for key,val in [('scope',1),('current_bank',1),('exclusive',1),('receiving',1),('scrubbed',0),('crc_verified',0),('candidate_crc',0),('offset',0),('count',1),('version',8),('receipt',0),('rom',0)]:
                for when in (1,2):
                    reset();h=prepare();commit(h);delivered();fault=(calls+when,key,val);take(h,'STALE_GRANT');l.atlas_office_open_wire_close(h)
            reset();h=prepare();chunks(h);exchange(h,packet(total,2,checksum^1),False);l.atlas_office_open_wire_close(h)
            reset();h=prepare();exchange(h,packet(0));exchange(h,packet(0),False);l.atlas_office_open_wire_close(h)
            reset();h=prepare();exchange(h,packet(total,2,checksum),False);l.atlas_office_open_wire_close(h)
            prepare(image[:-1]+bytes([image[-1]^1]),expected='INVALID_REQUEST')
            prepare(pl=payload[:-1],expected='INVALID_REQUEST')
            prepare(profile=0,expected='INVALID_REQUEST')
        print(f'PASS {exchanges} private ADC1-v3 exchanges, {faults} rejected frames; three exact canonical state projections; terminal restore witnesses modeled')
if __name__=='__main__':main()
