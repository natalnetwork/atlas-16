"""ADC1 v2 private office wire; actual native round-trip stream fixtures.
Independent provider is a synthetic witness, not real hardware authority.
"""
import argparse,ctypes as C,hashlib,struct,subprocess,tempfile,zlib,os
from pathlib import Path
from test_atlas_file_rpc import ROOT,Rcp,Ingress,rcp,GenerationStore,build_image,CODE
from test_atlas_office_projection_store import samples
P=C.c_void_p
PIN=bytes.fromhex('82a77352527d6a0c244c0c458668988bb2eb807c4caacc42bd39e7d50df54709')
class Observed(C.Structure):
    _fields_=[('ingress',Ingress),('receipt',Rcp),('rom',C.c_uint8*32),
              ('transport_epoch',C.c_uint32),('version',C.c_uint32),
              ('offset',C.c_uint32),('session',C.c_uint16),('freeze_epoch',C.c_uint16),
              ('total',C.c_uint16),('count',C.c_uint16),
              ('profile',C.c_uint8),('scope',C.c_uint8),('mode',C.c_uint8),('bank',C.c_uint8),
              ('marker',C.c_uint8),('frozen',C.c_uint8),('exclusive',C.c_uint8),('scrubbed',C.c_uint8)]
Observe=C.CFUNCTYPE(C.c_int,P,C.POINTER(Observed))
class Provider(C.Structure):_fields_=[('context',P),('observe',Observe)]
class Result(C.Structure):
    _fields_=[('version',C.c_uint32),('session',C.c_uint16),('freeze_epoch',C.c_uint16),
              ('kind',C.c_uint8),('length',C.c_uint8),('digest',C.c_uint8*32),('data',C.c_uint8*62)]
def frame(g,epoch,v,f,total,off,session,freeze,profile,payload=b'',op=1):
    assert len(payload)<=512
    hdr=struct.pack('<4sBBHQIHHIIHHB11s512s',b'ADC1',2,op,f,g.boot,epoch,g.owner,total,v,off,session,freeze,profile,bytes(11),payload)
    assert len(hdr)==560
    return hdr+struct.pack('<I',zlib.crc32(hdr))
def mutate(x,i,crc=True):
    a=bytearray(x);a[i]^=1
    if crc:a[560:]=struct.pack('<I',zlib.crc32(a[:560]))
    return bytes(a)
def reply(a,g,r,epoch,v,f,total,off,session,freeze,profile,phase,kind,length,digest,op):
    assert len(a)==124 and zlib.crc32(a[:120])==struct.unpack_from('<I',a,120)[0]
    got=struct.unpack('<4sBBHQIHBBIIIQI32sHHBBB33sI',a)
    assert got==(b'ADR1',2,op,0,g.boot,epoch,g.owner,phase,f,v,off,total,r.generation,r.sectors,digest,session,freeze,profile,kind,length,bytes(33),zlib.crc32(a[:120])),got
def build(lib,src):
    subprocess.run(['cc','-O2','-std=c11','-Wall','-Wextra','-Werror','-pedantic','-fPIC','-shared','-I',str(src),
        *(str(src/n) for n in ('atlas_document_capture.c','atlas_app_state_codec.c','atlas_app_state_capture.c','atlas_office_ingest.c')),
        os.environ.get('ATLAS_OFFICE_WIRE_SOURCE',str(src/'atlas_office_wire.c')),'-lcrypto','-o',str(lib)],check=True)
def bind(l):
    l.atlas_office_wire_open.argtypes=[C.POINTER(Ingress),C.POINTER(Rcp),C.c_uint32,C.c_uint8,C.POINTER(C.c_uint8),C.POINTER(Provider),C.POINTER(P)];l.atlas_office_wire_open.restype=C.c_uint16
    l.atlas_office_wire_exchange.argtypes=[P,P,C.c_size_t,P,C.c_size_t];l.atlas_office_wire_exchange.restype=C.c_int
    l.atlas_office_wire_take.argtypes=[P,C.POINTER(Result)];l.atlas_office_wire_take.restype=C.c_uint16
    l.atlas_office_wire_phase_get.argtypes=[P];l.atlas_office_wire_phase_get.restype=C.c_int
    l.atlas_office_wire_close.argtypes=[P];l.atlas_office_wire_close.restype=None
    return l
def main():
    p=argparse.ArgumentParser();p.add_argument('sheet',type=Path);p.add_argument('db',type=Path);p.add_argument('db2',type=Path);p.add_argument('--native-streams',nargs=3,type=Path,required=True);a=p.parse_args()
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);src=ROOT/'Software/tools';so=d/'wire.so';build(so,src);l=bind(C.CDLL(str(so)))
        g=Ingress(1,2,77);r=rcp(GenerationStore.initialize(d/'volume',build_image({'README.TXT':b'Atlas16'})).read().receipt)
        pin=(C.c_uint8*32).from_buffer_copy(PIN);epoch=3
        def check(c,w):assert c==CODE[w],(c,w)
        operations=0
        for profile,((_,image,state,payload,kind),path) in enumerate(zip(samples((a.sheet,a.db,a.db2)),a.native_streams),1):
            raw=path.read_bytes();assert raw==image+state;total=len(raw)
            o=Observed(g,r,pin,epoch,7,0,5,6,total,512,profile,1,2,1,1,1,1,0)
            calls=[0];fault=[None]
            def alter(v,key,value):
                if key=='rom':v.rom[0]^=1
                elif key=='owner':v.ingress.owner=value
                elif key=='boot':v.ingress.boot=value
                elif key=='lease':v.ingress.lease=value
                elif key=='receipt':v.receipt.digest[0]^=1
                elif key=='generation':v.receipt.generation=value
                else:setattr(v,key,value)
            @Observe
            def obs(ctx,out):
                calls[0]+=1;v=Observed.from_buffer_copy(bytes(o))
                if fault[0] is not None and calls[0]==fault[0][0]:alter(v,fault[0][1],fault[0][2])
                out[0]=v;return 0
            provider=Provider(None,obs)
            def openw():
                h=P();check(l.atlas_office_wire_open(C.byref(g),C.byref(r),epoch,profile,pin,C.byref(provider),C.byref(h)),'OK');return h
            def exchange(h,packet,ok=True):
                nonlocal operations
                out=C.create_string_buffer(b'X'*124,124);rc=l.atlas_office_wire_exchange(h,packet,len(packet),out,124);operations+=1
                if ok:assert rc==0,(rc,l.atlas_office_wire_phase_get(h))
                else:assert rc!=0 and out.raw==b'X'*124 and l.atlas_office_wire_phase_get(h)==4
                return out.raw
            def take(h,want):
                x=Result();C.memset(C.byref(x),0x5a,C.sizeof(x));before=bytes(x)
                check(l.atlas_office_wire_take(h,C.byref(x)),want)
                if want!='OK':assert bytes(x)==before
                return x
            def reset(v=7,sid=5,fr=6):
                o.version=v;o.session=sid;o.freeze_epoch=fr;o.offset=0;o.total=total;o.count=512;o.scope=1;o.marker=o.frozen=o.exclusive=1;o.scrubbed=0;o.profile=profile;o.mode=2;o.bank=1;o.ingress=g;o.receipt=r;o.rom[:]=pin;o.transport_epoch=epoch;fault[0]=None
            def request(off,body,op=1):
                return frame(g,epoch,o.version,6,total,off,o.session,o.freeze_epoch,profile,body,op)
            def through_release(h,v=7,sid=5,fr=6):
                reset(v,sid,fr);take(h,'INCOMPLETE')
                for off in range(0,total,512):
                    part=raw[off:off+512];o.offset=off;o.count=len(part)
                    done=off+len(part)==total
                    actual=exchange(h,request(off,part))
                    reply(actual,g,r,epoch,v,6,total,off+len(part),sid,fr,profile,2 if done else 1,kind if done else 0,len(payload) if done else 0,hashlib.sha256(payload).digest() if done else bytes(32),1)
                take(h,'INCOMPLETE')
                o.scope=2;o.frozen=o.marker=0;o.scrubbed=1;o.count=0;o.offset=total
                reply(exchange(h,request(total,b'',2)),g,r,epoch,v,6,total,total,sid,fr,profile,3,kind,len(payload),hashlib.sha256(payload).digest(),2)
            def sequence(h,v=7,sid=5,fr=6):
                through_release(h,v,sid,fr)
                take(h,'INCOMPLETE');o.scope=4;o.exclusive=0;take(h,'INCOMPLETE')
                o.scope=3
                got=take(h,'OK');assert got.version==v and got.session==sid and got.freeze_epoch==fr and got.kind==kind and got.length==len(payload)
                assert bytes(got.digest)==hashlib.sha256(payload).digest() and bytes(got.data)==payload.ljust(62,b'\0')
                take(h,'INCOMPLETE')
            reset();h=openw();sequence(h);sequence(h,8,6,7);reset(9,6,8);exchange(h,request(0,raw[:512]),False);take(h,'STALE_GRANT');l.atlas_office_wire_close(h)
            # Canonical request/frame identity defects revoke without a response.
            for pos,crc in [(0,True),(4,True),(5,True),(6,True),(8,True),(16,True),(20,True),(22,True),(24,True),(28,True),(32,True),(34,True),(36,True),(37,True),(560,False)]:
                reset();h=openw();exchange(h,mutate(request(0,raw[:512]),pos,crc),False);take(h,'STALE_GRANT');l.atlas_office_wire_close(h)
            # Independent live witness drift before OR after append.
            for field,value in [('version',8),('session',6),('freeze_epoch',7),('profile',0),('scope',2),('mode',1),('bank',0),('marker',0),('frozen',0),('exclusive',0),('scrubbed',1),('total',total+2),('count',510),('offset',512),('transport_epoch',4),('owner',78),('boot',2),('lease',3),('receipt',0),('generation',999),('rom',0)]:
                reset();h=openw();alter(o,field,value);exchange(h,frame(g,epoch,7,6,total,0,5,6,profile,raw[:512]),False);l.atlas_office_wire_close(h)
                reset();h=openw();fault[0]=(calls[0]+2,field,value);exchange(h,request(0,raw[:512]),False);l.atlas_office_wire_close(h)
            for field,value in [('scope',1),('frozen',1),('marker',1),('exclusive',1),('scrubbed',0),('offset',0),('count',2),('owner',78),('receipt',0),('rom',0),('version',8)]:
                reset();h=openw();through_release(h);o.scope=3;o.exclusive=0;alter(o,field,value)
                take(h,'STALE_GRANT');l.atlas_office_wire_close(h)
                reset();h=openw();through_release(h);o.scope=3;o.exclusive=0;fault[0]=(calls[0]+2,field,value)
                take(h,'STALE_GRANT');l.atlas_office_wire_close(h)
            reset();h=openw();old=bytearray(request(0,raw[:512]));old[4]=1;old[560:]=struct.pack('<I',zlib.crc32(old[:560]));exchange(h,bytes(old),False);l.atlas_office_wire_close(h)
            reset();h=openw();packet=request(0,raw[:512]);exchange(h,packet);exchange(h,packet,False);l.atlas_office_wire_close(h)
            reset();h=openw();exchange(h,request(0,raw[:512]));exchange(h,request(total,b'',2),False);l.atlas_office_wire_close(h)
            reset();h=openw()
            for off in range(0,total,512):
                part=raw[off:off+512];o.offset=off;o.count=len(part)
                if off+len(part)==total:
                    bad=part+bytes([1])+bytes(511-len(part));exchange(h,request(off,bad),False)
                else:exchange(h,request(off,part))
            l.atlas_office_wire_close(h)
            reset();h=openw()
            for off in range(0,total,512):
                part=raw[off:off+512];o.offset=off;o.count=len(part)
                if off==0:part=bytes([part[0]^1])+part[1:]
                exchange(h,request(off,part),off+len(part)!=total)
            l.atlas_office_wire_close(h)
        print('PASS',operations,'private ADC1-v2 exchanges on three actual RTL streams; exact typed output, sticky revoke and delivery checks')
if __name__=='__main__':main()
