"""Independent native AtlasDOS metadata/iterator lifecycle acceptance vectors."""
import struct, unittest
from pathlib import Path
from test_atlas_dos_find import packed, ROOT
from atlasfs import build_image, parse_image, sum16
from hack_ref import Hack

# Test-only dispatcher, input and response layout. The application cannot
# access these private records or raw extent fields in a future linked ABI.
DISPATCH=249
REQ=1000
OUT=400
CACHE=6912
MOUNT,CALL,RESUME,UNMOUNT,OWNER_END=range(1,6)
OK,END,SCAN,BAD_MASK,BAD_HANDLE,NO_MOUNT,FULL,EXHAUSTED,BAD_REQUEST,CORRUPT=range(1,11)

def result(status,token=0,index=0,entry=None):
    return [status,token,index,*(packed(entry.name) if entry else [0]*9),
            *([entry.first_lba,entry.sectors,entry.size_bytes&65535,entry.size_bytes>>16,entry.checksum] if entry else [0]*5)]

def req(op=0,owner=0,token=0,mask=''):
    return [op,owner,token,0,len(mask),*map(ord,mask),*([0]*(20-len(mask)))]

def fixtures():
    files={f'F{i:03}.BAS':bytes([i])*i for i in range(20)}
    files.update({'A':b'A','EMPTY':b'','LARGE':bytes(65537),'ZZ':b'Z'})
    image=build_image(files);v=parse_image(image);entries=v.entries
    e=lambda name:next((i,n) for i,n in enumerate(entries) if n.name==name)
    rows=[]
    def case(im=image):
        calls=[];rows.append((im,calls));return calls
    def add(c,entry,request,want,reads=0,media=None,header_patch=None):
        c.append((entry,request,want,reads,media,header_patch))
    def hit(c,owner,token,name):
        i,n=e(name);add(c,CALL,req(2,owner,token),result(OK,index=i,entry=n),2)
    s=case()
    add(s,CALL,req(1,9,mask='*'),result(NO_MOUNT))
    add(s,MOUNT,req(),result(OK),2)
    add(s,CALL,req(1,9,mask='*'),result(OK,1))
    add(s,CALL,req(1,8,mask='EMPTY'),result(OK,2))
    add(s,CALL,req(2,8,1),result(BAD_HANDLE))
    hit(s,9,1,'A')
    add(s,CALL,req(2,8,2),result(SCAN))
    hit(s,8,2,'EMPTY')
    hit(s,9,1,'EMPTY')
    for n in entries[2:]:hit(s,9,1,n.name)
    add(s,CALL,req(2,9,1),result(END))
    add(s,OWNER_END,req(4,9),result(OK))
    add(s,CALL,req(2,9,1),result(BAD_HANDLE))
    add(s,CALL,req(2,8,2),result(SCAN))
    add(s,CALL,req(3,8,2),result(OK))
    add(s,CALL,req(5,9),result(BAD_REQUEST))
    add(s,CALL,req(4,8),result(BAD_REQUEST))
    add(s,CALL,req(6,9),result(BAD_REQUEST))
    add(s,CALL,req(1,9,mask='*'),result(OK,3))
    add(s,UNMOUNT,req(),result(OK))
    add(s,CALL,req(2,9,3),result(NO_MOUNT))
    add(s,MOUNT,req(),result(OK),2)
    add(s,CALL,req(2,9,3),result(BAD_HANDLE))
    add(s,CALL,req(1,9,mask='*'),result(OK,4))
    hit(s,9,4,'A')
    # Raw lookup status is never retained after a status-only result.
    add(s,OWNER_END,req(4,9),result(OK))
    add(s,CALL,req(1,9,mask='*'),result(OK,5))
    hit(s,9,5,'A')
    add(s,RESUME,req(),result(BAD_REQUEST))
    add(s,CALL,req(2,9,5),result(OK,index=e('EMPTY')[0],entry=e('EMPTY')[1]),2)
    add(s,UNMOUNT,req(),result(OK))
    # First entry may already be found, but late malformed sector must
    # zero public results and revoke every owner and every outstanding token.
    bad=bytearray(image);bad[1024+30]=1
    # Legal name changes with a deliberately identical AtlasFS sum.
    rename=bytearray(image)
    # last two names LARGE and ZZ: alter one packed name byte +1 and
    # another -1, keeping sorted names and same total sum.
    j,k=e('LARGE')[0],e('ZZ')[0]
    rename[512+j*32+4]+=1;rename[512+k*32+4]-=1
    assert sum16(rename[512:1536])==sum16(image[512:1536])
    assert parse_image(rename).entries[-1].name=='YZ'
    # Metadata-only mutation with same names, canonical extent count
    # and identical additive sum; no file-data claim is made by this probe.
    meta=bytearray(image)
    pos=512+k*32
    # ZZ actual file length 1; extending to 2 with zero pad is still valid;
    # adjust a separate nonempty entry's expected checksum to cancel.
    struct.pack_into('<H',meta,pos+24,2)
    z=512+j*32+28
    struct.pack_into('<H',meta,z,(struct.unpack_from('<H',meta,z)[0]-1)&65535)
    assert sum16(meta[512:1536])==sum16(image[512:1536])
    for damaged in (bytes(bad),bytes(rename),bytes(meta)):
        s=case()
        add(s,MOUNT,req(),result(OK),2)
        add(s,CALL,req(1,1,mask='*'),result(OK,1))
        add(s,CALL,req(1,2,mask='*'),result(OK,2))
        add(s,CALL,req(2,1,1),result(CORRUPT),2,damaged)
        add(s,CALL,req(2,2,2),result(NO_MOUNT))
        add(s,MOUNT,req(),result(OK),2)
        add(s,CALL,req(2,1,1),result(BAD_HANDLE))
        add(s,CALL,req(1,1,mask='*'),result(OK,3))
        hit(s,1,3,'A')
    # A failed remount invalidates earlier owner tokens before cache reuse.
    s=case();add(s,MOUNT,req(),result(OK),2)
    add(s,CALL,req(1,1,mask='*'),result(OK,1))
    add(s,MOUNT,req(),result(CORRUPT),2,bytes(bad))
    add(s,CALL,req(2,1,1),result(NO_MOUNT))
    add(s,MOUNT,req(),result(OK),2)
    add(s,CALL,req(2,1,1),result(BAD_HANDLE))
    add(s,RESUME,req(),result(BAD_REQUEST))
    add(s,MOUNT,req(),result(CORRUPT),0,header_patch=(46,16))
    # A corrupt cached name is caught independently of matching sector CRCs.
    s=case();add(s,MOUNT,req(),result(OK),2)
    add(s,CALL,req(1,1,mask='*'),result(OK,1))
    add(s,CALL,req(2,1,1),result(CORRUPT),1,header_patch=(CACHE+1,3))
    add(s,CALL,req(2,1,1),result(NO_MOUNT))
    # Header snapshot mismatch fails before selecting any LBA.
    s=case();add(s,MOUNT,req(),result(OK),2)
    add(s,CALL,req(1,9,mask='*'),result(OK,1))
    add(s,CALL,req(2,9,1),result(CORRUPT),0,header_patch=(49,1))
    add(s,CALL,req(2,9,1),result(NO_MOUNT))
    # A stale header must revoke even when the next call would be a
    # nonmatching SCAN or OPEN without a metadata read.
    s=case();add(s,MOUNT,req(),result(OK),2)
    add(s,CALL,req(1,9,mask='ZZ'),result(OK,1))
    add(s,CALL,req(2,9,1),result(CORRUPT),0,header_patch=(49,1))
    add(s,CALL,req(2,9,1),result(NO_MOUNT))
    # Failed controller read (media None represented by empty bytes).
    s=case();add(s,MOUNT,req(),result(OK),2)
    add(s,CALL,req(1,1,mask='*'),result(OK,1))
    add(s,CALL,req(2,1,1),result(CORRUPT),1,b'')
    # Empty and maximum directory shapes.
    for fs in ({},{f'Z{i:03}':b'' for i in range(256)}):
        im=build_image(fs);vol=parse_image(im);sc=max(1,(len(fs)+15)//16)
        s=case(im);add(s,MOUNT,req(),result(OK),sc)
        add(s,CALL,req(1,7,mask='Z255' if fs else '*'),result(OK,1))
        if fs:
            for _ in range(255):add(s,CALL,req(2,7,1),result(SCAN))
            add(s,CALL,req(2,7,1),result(OK,index=255,entry=vol.entries[-1]),sc)
        add(s,CALL,req(2,7,1),result(END))
    return rows

class Guarded(Hack):
    def read(self,a):
        assert 20<=a<=245 or 249<=a<=416 or 1000<=a<1090 or 1200<=a<1328 or 3840<=a<4096 or CACHE<=a<CACHE+2304,(self.pc,'read',a)
        return super().read(a)
    def write(self,a,v):
        assert 20<=a<=245 or 250<=a<=416 or 1000<=a<1090 or 1200<=a<1328 or CACHE<=a<CACHE+2304,(self.pc,'write',a)
        if CACHE<=a<CACHE+2304:assert self.mounting,(self.pc,'cache write during probe')
        return super().write(a,v)

def header(im):
    h=struct.unpack_from('<256H',im)
    return [h[4],h[6],h[7],h[8],h[9]]

def drive(m,rom,labels,entry,request,im,want,reads,media=None,header_patch=None):
    if entry==MOUNT:m.ram[44]=2;m.ram[45:50]=header(im);m.ram[20]=2;m.ram[27]=0;m.ram[31]=2
    if header_patch:m.ram[header_patch[0]]^=header_patch[1]
    m.ram[REQ:REQ+25]=request
    m.mounting=entry==MOUNT
    old=m.ram[CACHE:CACHE+2304]
    step=entry;scans=0;retires=0
    while True:
        m.ram[DISPATCH]=step;m.pc=0
        for _ in range(2000000):
            if m.pc in (labels['META_YIELD'],labels['META_RETURN']):break
            m.step(rom[m.pc]);retires+=1
        else:raise AssertionError(('bound',entry,scans,m.pc))
        if m.pc==labels['META_RETURN']:break
        assert m.ram[OUT:OUT+17]==[0]*17,('premature result',m.ram[OUT:OUT+17])
        assert m.ram[27]==1 and m.ram[29]==0 and m.ram[30]==0
        lba=m.ram[28];scans+=1;assert lba==scans<=16
        actual=im if media is None else media
        m.ram[27]=0
        if actual:
            m.ram[31]=2
            m.ram[3840:4096]=struct.unpack_from('<256H',actual,lba*512)
        else:m.ram[31]=4
        # Untrusted request data cannot retarget the asynchronous scan.
        m.ram[REQ:REQ+25]=[0xdead]*25
        step=RESUME
    assert scans==reads,(entry,request,scans,reads)
    assert m.ram[OUT:OUT+17]==want,(entry,request,m.ram[OUT:OUT+17],want)
    if want[0]==OK and want[3]:
        assert m.ram[44]==9 and m.ram[110:115]==want[12:17]
    else:
        assert m.ram[44]!=9 and m.ram[110:115]==[0]*5,('stale raw result',entry,want,m.ram[44])
    if entry!=MOUNT:assert m.ram[CACHE:CACHE+2304]==old
    if want[0]==CORRUPT:assert m.ram[245]==0 and all(m.ram[x]==0 for x in range(1200,1328,32))
    return retires,scans

def crc32_words(data,full=False):
    if not full:data=b''.join(data[i+20:i+30] for i in range(0,len(data),32))
    crc=0xffffffff
    for (word,) in struct.iter_unpack('<H',data):
        crc^=word<<16
        for _ in range(16):
            crc=((crc<<1)&0xffffffff)^(0x04c11db7 if crc&0x80000000 else 0)
    return [crc>>16,crc&0xffff]

class TestMeta(unittest.TestCase):
    def test_pending_call_is_not_reentrant(self):
        from atlas_dos_metadata import assembled
        im=build_image({'AA':b'x'})
        rom,l=assembled();m=Guarded();m.mounting=True
        m.ram[44]=2;m.ram[45:50]=header(im);m.ram[20]=2;m.ram[31]=2
        def enter(which):
            m.pc=0;m.ram[DISPATCH]=which
            for _ in range(500000):
                if m.pc in (l['META_YIELD'],l['META_RETURN']):return
                m.step(rom[m.pc])
            self.fail('yield timeout')
        enter(MOUNT)
        self.assertEqual(m.pc,l['META_YIELD'])
        snapshot=m.ram[:]
        enter(CALL)
        self.assertEqual(m.pc,l['META_YIELD'])
        self.assertEqual(m.ram[:DISPATCH]+m.ram[DISPATCH+1:],snapshot[:DISPATCH]+snapshot[DISPATCH+1:])
        m.ram[27]=0;m.ram[31]=2;m.ram[3840:4096]=struct.unpack_from('<256H',im,512)
        enter(RESUME)
        self.assertEqual(m.pc,l['META_RETURN'])
        self.assertEqual(m.ram[OUT:OUT+17],result(OK))

    def test_exact_name_cache_check(self):
        from atlas_dos_metadata import assembled
        im=build_image({'AA':b'x','BB':b'y'})
        rom,l=assembled();m=Guarded()
        drive(m,rom,l,MOUNT,req(),im,result(OK),1)
        drive(m,rom,l,CALL,req(1,1,mask='*'),im,result(OK,1),0)
        # Native CRC for the source directory remains unchanged. Only
        # cached identity changed: exact name comparison independently fails.
        m.ram[CACHE:CACHE+9]=packed('AB')
        drive(m,rom,l,CALL,req(2,1,1),im,result(CORRUPT),1)
        drive(m,rom,l,CALL,req(2,1,1),im,result(NO_MOUNT),0)


    def test_independent_integrity_gates_reject_mutations(self):
        from atlas_dos_metadata import source
        from hackasm import first_pass,second_pass
        base=source()
        cases=[(im,c) for im,c in fixtures() if len(c)>=4 and c[3][4] not in (None,b'')]
        # first case is malformed reserved word, next rename, next
        # metadata-only same additive sum. Bypass exactly one new gate.
        for (im,c),start,end in [(cases[1],'(META_CACHE_COMPARE)','@58\nM=M+1'),
                                  (cases[2],'(META_CRC_COMPARE)','(META_CRC_DONE)')]:
            i=base.index(start);j=base.index(end,i)
            block=base[i:j]
            if start=='(META_CACHE_COMPARE)':
                self.assertIn('@DIR_INVALID\nD;JNE\n',block)
                mutated=base[:i]+block.replace('@DIR_INVALID\nD;JNE\n','')+base[j:]
            else:
                self.assertEqual(block.count('@META_CORRUPT\nD;JNE\n'),2)
                mutated=base[:i]+start+'\n@META_CRC_DONE\n0;JMP\n'+base[j:]
            lines=mutated.splitlines();l=first_pass(lines);rom=[int(w,2) for w in second_pass(lines,l)]
            m=Guarded()
            for item in c[:3]:drive(m,rom,l,item[0],item[1],im,*item[2:])
            with self.assertRaises(AssertionError):
                item=c[3];drive(m,rom,l,item[0],item[1],im,*item[2:])

    def run_vectors(self,full):
        from atlas_dos_metadata import assembled
        rom,l=assembled(full_fingerprint=full);steps=sectors=calls=0
        for im,seq in fixtures():
            m=Guarded()
            for entry,request,want,reads,media,patch in seq:
                s,r=drive(m,rom,l,entry,request,im,want,reads,media,patch)
                steps+=s;sectors+=r;calls+=1
                if entry==MOUNT and want[0]==OK:
                    for i in range(reads):
                        self.assertEqual(m.ram[320+2*i:322+2*i],crc32_words(im[(i+1)*512:(i+2)*512],full))
        return calls,sectors,steps,len(rom)
    def test_native(self):
        calls,sectors,steps,size=self.run_vectors(False)
        bc,bs,baseline,base_size=self.run_vectors(True)
        self.assertEqual((calls,sectors),(bc,bs))
        self.assertLess(steps*2,baseline)
        print(f'PASS AtlasDOS native oracle: {calls} calls, {sectors} directory sectors, {steps} vs {baseline} instructions, {size} vs {base_size} words')
if __name__=='__main__':unittest.main()
