"""RTL projection -> actual x86/ARM C typed capture and durable file service.

The test-only P command is generated into a disposable stdio process
fixture. It requires the actual C durable capture-idle check and
current store receipt; it is NOT a production wire/API or permission.
Only temporary regular-file stores, no physical HPS IRQ/IO.
"""
import argparse,hashlib,os,struct,subprocess,tempfile
from pathlib import Path
from test_atlas_office_projection_store import samples
from test_atlas_file_store_arm import Native
from test_atlas_file_rpc import ROOT,GenerationStore,build_image,req,decode,CODE,BEGIN,CHUNK,COMMIT,RELEASE
from test_atlas_file_rpc_arm import ph

def fixture(stream=False):
    text=(ROOT/'Tools/atlas_file_store_process_fixture.c').read_text()
    text=text.replace('#include "atlas_file_store.h"','#include "atlas_file_store.h"\n#include "atlas_app_state_capture.h"')
    old="""        }else if(op=='J')ok=state(j);"""
    new="""        }else if(op=='P'){
            /* Test only: trusted fixture ingress, exact observed generation,
               no durable outstanding stage. Never takes a guest address. */
            atlas_fwr_receipt r={0};uint8_t sizes[4],img[4096],raw[512],buf[62]={0};
            atlas_app_capture_result a={0};
            if(!recv_ingress(&g)||!recv_receipt(&r)||!rd(sizes,4)){ok=0;break;}
            size_t ni=le16(sizes),ns=le16(sizes+2);
            if(ni>sizeof img||ns>sizeof raw||!rd(img,ni)||!rd(raw,ns)){ok=0;break;}
            if(!atlas_durable_capture_idle(d,&g))a.code=FWR_ACCESS;
            else {
                atlas_fwr_result observed={0};
                if(backend.inspect(backend.context,&observed)||observed.code!=FWR_OK)a.code=FWR_BACKEND_FAILURE;
                else if(observed.receipt.generation!=r.generation||observed.receipt.sectors!=r.sectors||
                    memcmp(observed.receipt.image_name,r.image_name,sizeof r.image_name)||
                    memcmp(observed.receipt.digest,r.digest,sizeof r.digest))a.code=FWR_STALE_GENERATION;
                else {
                    atlas_doc_capture *capture=NULL;
                    a.code=atlas_doc_capture_open(&g,&r,&capture);
                    if(a.code==FWR_OK){
                        a=atlas_app_state_capture_seal(capture,&g,&r,img,ni,raw,ns);
                        if(a.code==FWR_OK){
                            uint16_t c=atlas_durable_capture_idle(d,&g)?
                               atlas_doc_capture_read(capture,&g,&r,a.seal.snapshot,0,buf,a.seal.length):FWR_ACCESS;
                            if(c==FWR_OK)c=atlas_doc_capture_release(capture,&g,&r,a.seal.snapshot);
                            if(c!=FWR_OK){memset(&a,0,sizeof a);memset(buf,0,sizeof buf);a.code=c;}
                        }
                        atlas_doc_capture_close(capture);
                    }
                }
            }
            uint8_t len[4];wr32(len,a.seal.length);
            ok=byte('p')&&code(a.code)&&byte(a.codec_status)&&byte(a.kind)&&wr(len,4)&&wr(a.seal.digest,32)&&wr(buf,62)&&flush();
        }else if(op=='J')ok=state(j);"""
    assert text.count(old)==1
    text=text.replace(old,new)
    if stream:
        text=text.replace('#include "atlas_app_state_capture.h"','#include "atlas_app_state_capture.h"\n#include "atlas_office_ingest.h"')
        begin=text.index('                    atlas_doc_capture *capture=NULL;')
        end=text.index('                }\n            }',begin)
        text=text[:begin]+'''                    uint8_t profile=ns==260&&ni==4088?AOI_SHEET01:
                        ns==286&&ni==4088?AOI_DB01:ns==298&&ni==4096?AOI_DB02:0;
                    atlas_office_ingest *stream=NULL;
                    if(!profile){a.code=FWR_INVALID_REQUEST;a.codec_status=AASC_IMAGE;}
                    else a.code=atlas_office_ingest_open(&g,&r,profile,&stream);
                    if(a.code==FWR_OK){
                        /* Reproduce actual native 256-word sender boundaries,
                           including the code/state crossing inside chunk 8. */
                        size_t off=0;uint8_t chunk[512];
                        while(off<ni+ns&&a.code==FWR_OK){
                            size_t k=ni+ns-off<sizeof chunk?ni+ns-off:sizeof chunk;
                            for(size_t i=0;i<k;i++){
                                size_t j=off+i;chunk[i]=j<ni?img[j]:raw[j-ni];
                            }
                            a.code=atlas_office_ingest_append(stream,&g,&r,(uint32_t)off,chunk,k);off+=k;
                        }
                        memset(chunk,0,sizeof chunk);
                        if(a.code==FWR_OK)a=atlas_office_ingest_seal(stream,&g,&r);
                        if(a.code==FWR_OK){
                            uint16_t c=atlas_durable_capture_idle(d,&g)?
                               atlas_office_ingest_read(stream,&g,&r,a.seal.snapshot,0,buf,a.seal.length):FWR_ACCESS;
                            if(c==FWR_OK)c=atlas_office_ingest_release(stream,&g,&r,a.seal.snapshot);
                            if(c!=FWR_OK){memset(&a,0,sizeof a);memset(buf,0,sizeof buf);a.code=c;}
                        }
                        atlas_office_ingest_close(stream);
                    }
'''+text[end:]
    return text

def scenario(command,root,models):
    root.mkdir();(root/'journal').mkdir(mode=0o700)
    disk=GenerationStore.initialize(root/'store',build_image({'README.TXT':b'Atlas16'}))
    old=disk.read();receipt=old.receipt
    a=Native(command,root,True);a.owner=77;expected={'README.TXT':b'Atlas16'};trace=[]
    def capture(image,state,receipt,*,scope=None,want='OK',payload=None,kind=0):
        a.write(b'P'+(scope or a.ingress())+ph(receipt)+struct.pack('<HH',len(image),len(state))+image+state);a.tag(b'p')
        raw=a.read(102);status,codec,k,length=struct.unpack_from('<HBBI',raw)
        digest=raw[8:40];data=raw[40:]
        assert status==CODE[want],(status,want)
        if payload is None:
            assert k==length==0 and digest==bytes(32) and data==bytes(62)
            assert bool(codec)==(want=='INVALID_REQUEST')
        else:
            assert codec==0 and k==kind and length==len(payload)
            assert digest==hashlib.sha256(payload).digest() and data==payload.ljust(62,b'\0')
        trace.append(raw.hex())
        return digest,data[:length]
    def wire(op,expected_code='OK',**kw):
        x=a.raw(a.wire(op,**kw));r=decode(x)
        assert r['code']==expected_code,(r,expected_code)
        trace.append(x.hex());return r
    try:
        for lease,(name,image,state,payload,kind) in enumerate(models,1):
            capture(image,state,receipt,want='ACCESS')
            a.bind(receipt,lease=lease)
            capture(image,state,receipt,want='ACCESS',scope=a.ingress(owner=78))
            capture(image[:-1],state,receipt,want='INVALID_REQUEST')
            digest,sealed=capture(image,state,receipt,payload=payload,kind=kind)
            begin=wire(BEGIN,name=name.encode(),offset=len(sealed),payload=digest,flags=0);tx=begin['txid']
            capture(image,state,receipt,want='ACCESS')
            wire(CHUNK,txid=tx,offset=0,payload=sealed)
            result=wire(COMMIT,txid=tx);assert result['outcome']=='COMMITTED'
            assert wire(COMMIT,txid=tx)==result
            now=disk.read();expected[name]=payload
            assert now.image==build_image(expected) and disk.read_retained(old.receipt)==old
            capture(image,state,receipt,want='ACCESS')
            wire(RELEASE,txid=tx);a.finish()
            receipt=now.receipt
        assert disk.read().image==build_image(expected);a.stop()
        return trace,disk.read().receipt.sha256
    finally:a.abort()

def main():
    p=argparse.ArgumentParser();p.add_argument('sheet',type=Path);p.add_argument('db',type=Path);p.add_argument('db2',type=Path)
    p.add_argument('--stream',action='store_true');p.add_argument('--native-streams',nargs=3,type=Path);p.add_argument('--arm-root',type=Path,required=True);p.add_argument('--arm-crypto',type=Path,required=True);p.add_argument('--qemu',type=Path,required=True);a=p.parse_args()
    models=list(samples((a.sheet,a.db,a.db2)))
    if a.native_streams:
        assert a.stream
        actual=[]
        for (name,img,state,payload,kind),path in zip(models,a.native_streams):
            data=path.read_bytes()
            assert data==img+state and 8*512<len(data)<=9*512
            actual.append((name,data[:len(img)],data[len(img):],payload,kind))
        models=actual
    src=ROOT/'Software/tools';armroot=a.arm_root.resolve();crypto=a.arm_crypto.resolve();lib=crypto/'lib/arm-linux-gnueabihf'
    with tempfile.TemporaryDirectory() as td:
        d=Path(td);source=d/'fixture.c';source.write_text(fixture(a.stream))
        flags=['-std=c11','-O2','-Wall','-Wextra','-Werror','-pedantic','-pthread','-I'+str(src)]
        files=[str(source)]+[str(src/n) for n in ('atlas_file_store.c','atlas_file_durable.c','atlas_file_journal.c','atlas_file_rpc.c','atlas_document_capture.c','atlas_app_state_codec.c','atlas_app_state_capture.c')]
        if a.stream:files.append(str(src/'atlas_office_ingest.c'))
        host=d/'host';arm=d/'arm'
        subprocess.run(['cc',*flags,*files,'-lcrypto','-o',str(host)],check=True)
        env={**os.environ,'LD_LIBRARY_PATH':str(armroot/'lib/x86_64-linux-gnu')}
        subprocess.run([str(armroot/'bin/arm-linux-gnueabihf-gcc-14'),'--sysroot='+str(armroot.parent),'-mcpu=cortex-a9','-mfloat-abi=hard','-D_FILE_OFFSET_BITS=64','-D_TIME_BITS=64',
            *flags,'-I'+str(crypto/'include'),'-I'+str(crypto/'include/arm-linux-gnueabihf'),*files,'-L'+str(lib),'-Wl,-rpath-link,'+str(lib),'-lcrypto','-o',str(arm)],check=True,env=env)
        h=scenario([str(host)],d/'host-store',models)
        q=scenario([str(a.qemu.resolve()),'-cpu','cortex-a9','-L',str(armroot/'arm-linux-gnueabihf'),'-E','LD_LIBRARY_PATH='+str(lib),str(arm)],d/'arm-store',models)
        assert h==q,(h,q)
        print('PASS exact host/ARM typed '+('actual native-sender stream ingress' if a.native_streams else 'stream ingress' if a.stream else 'capture')+' and durable wire replies',len(h[0]),'frames, image SHA',h[1])
if __name__=='__main__':main()
