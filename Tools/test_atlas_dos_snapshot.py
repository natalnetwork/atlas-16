"""Independent protected bank metadata snapshot/lease lifecycle oracle."""
import struct,unittest
from dataclasses import dataclass
from test_atlas_dos_metadata import (ROOT,Guarded,header,req,result,packed,crc32_words,DISPATCH,REQ,OUT,CACHE,
    MOUNT,CALL,RESUME,UNMOUNT,OWNER_END,OK,END,SCAN,BAD_HANDLE,NO_MOUNT,BAD_REQUEST,CORRUPT)
from atlasfs import build_image,parse_image
from hack_ref import Hack

BANK=218;BANK_CTRL=0x6430;WINDOW=0x7000;WP=0x4000
LEASE=420;VALID=424;SAVED=425;BUSY=447;SAVED_SELECTOR=448;INIT_SEL=449
INIT=6
INITIAL_SELECTOR=0x4567
DEFAULT_LEASE=[0x1234,0x5678,0x9abc,0xdef0,1]
NEW_LEASE=[0x1234,0x5678,0x9abc,0xdef1,1]
def metadata(e):return [e.first_lba,e.sectors,e.size_bytes&65535,e.size_bytes>>16,e.checksum]
def record(e,index,lease=DEFAULT_LEASE):
    data=packed(e.name)+metadata(e)
    return data+crc32_words(struct.pack('<19H',*data,*lease[:4],index),full=True)

@dataclass
class Call:
    entry:int
    request:list
    want:list
    reads:int=0
    media:bytes|None=None
    lease:list|None=None
    pending_lease:list|None=None
    local_patch:tuple|None=None
    bank_patch:tuple|None=None
    bad_write:int=-1
    flip_read:int=-1

def fixtures():
    fs={f'F{i:03}.BAS':bytes([i])*i for i in range(20)}
    fs.update({'A':b'A','EMPTY':b'','LARGE':bytes(65537),'ZZ':b'Z'})
    im=build_image(fs);entries=parse_image(im).entries;rows=[]
    def case(image=im):
        s=[];rows.append((image,s));return s
    def add(s,entry,request,want,reads=0,**kw):s.append(Call(entry,request,want,reads,**kw))
    def hit(s,who,tok,i,es=entries):add(s,CALL,req(2,who,tok),result(OK,index=i,entry=es[i]))
    s=case();add(s,CALL,req(1,1,mask='*'),result(NO_MOUNT));add(s,MOUNT,req(),result(OK),2)
    add(s,CALL,req(1,1,mask='*'),result(OK,1));add(s,CALL,req(1,2,mask='*.BAS'),result(OK,2))
    add(s,CALL,req(2,2,1),result(BAD_HANDLE));hit(s,1,1,0)
    add(s,CALL,req(2,2,2),result(SCAN));hit(s,1,1,1);add(s,CALL,req(2,2,2),result(SCAN))
    for i in range(2,len(entries)):hit(s,1,1,i)
    add(s,CALL,req(2,1,1),result(END));add(s,CALL,req(2,1,1),result(END))
    add(s,OWNER_END,req(4,1),result(OK));add(s,CALL,req(2,1,1),result(BAD_HANDLE))
    hit(s,2,2,2);add(s,CALL,req(3,2,2),result(OK))
    add(s,CALL,req(5,1),result(BAD_REQUEST));add(s,CALL,req(1,1,mask='*'),result(OK,3))
    # Changed lease detected before access, no stale result even without IO.
    add(s,CALL,req(2,1,3),result(CORRUPT),lease=NEW_LEASE)
    add(s,CALL,req(2,1,3),result(NO_MOUNT));add(s,MOUNT,req(),result(OK),2)
    add(s,CALL,req(2,1,3),result(BAD_HANDLE));add(s,CALL,req(1,1,mask='*'),result(OK,4));hit(s,1,4,0)
    add(s,UNMOUNT,req(),result(OK));add(s,CALL,req(2,1,4),result(NO_MOUNT))
    # Revocation while sector request outstanding prevents snapshot publish.
    s=case();add(s,MOUNT,req(),result(CORRUPT),1,pending_lease=NEW_LEASE)
    add(s,CALL,req(1,1,mask='*'),result(NO_MOUNT));add(s,MOUNT,req(),result(OK),2)
    add(s,CALL,req(1,1,mask='*'),result(OK,1));hit(s,1,1,0)
    # Failed late remount, no stale record/handle exposure.
    bad=bytearray(im);bad[1024+30]=1
    add(s,MOUNT,req(),result(CORRUPT),2,media=bytes(bad))
    add(s,CALL,req(2,1,1),result(NO_MOUNT));add(s,MOUNT,req(),result(OK),2)
    add(s,CALL,req(2,1,1),result(BAD_HANDLE))
    # Exact name, CRC, and independently rechecked metadata extent.
    e=entries[0];bad_record=record(e,0);bad_record[9]=32767
    bad_record[14:16]=crc32_words(struct.pack('<19H',*bad_record[:14],*DEFAULT_LEASE[:4],0),full=True)
    for patch in ((0,1),(9,1),(14,1),tuple(enumerate(bad_record))):
        s=case();add(s,MOUNT,req(),result(OK),2)
        add(s,CALL,req(1,1,mask='*'),result(OK,1))
        add(s,CALL,req(1,2,mask='*'),result(OK,2))
        add(s,CALL,req(2,1,1),result(CORRUPT),bank_patch=patch)
        add(s,CALL,req(2,2,2),result(NO_MOUNT))
    # Invalid cache identity even if bank contents were never changed.
    s=case();add(s,MOUNT,req(),result(OK),2);add(s,CALL,req(1,2,mask='*'),result(OK,1))
    add(s,CALL,req(2,2,1),result(CORRUPT),local_patch=(CACHE+1,3))
    # Stale bank record from a previous lease (exact same filename and
    # size) fails lease-bound CRC, even with no directory read.
    s=case();add(s,MOUNT,req(),result(OK),2)
    add(s,UNMOUNT,req(),result(OK));add(s,MOUNT,req(),result(OK),2,lease=NEW_LEASE)
    add(s,CALL,req(1,1,mask='*'),result(OK,1))
    add(s,CALL,req(2,1,1),result(CORRUPT),bank_patch=tuple(enumerate(record(entries[0],0,DEFAULT_LEASE))))
    # Trusted lease can be lost while the bank read is in flight.
    s=case();add(s,MOUNT,req(),result(OK),2)
    add(s,CALL,req(1,1,mask='*'),result(OK,1))
    add(s,CALL,req(2,1,1),result(CORRUPT),flip_read=5)
    add(s,CALL,req(2,1,1),result(NO_MOUNT))
    # Owner teardown under a revoked lease still invalidates all owners.
    s=case();add(s,MOUNT,req(),result(OK),2)
    add(s,CALL,req(1,1,mask='*'),result(OK,1))
    add(s,CALL,req(1,2,mask='*'),result(OK,2))
    add(s,OWNER_END,req(4,1),result(CORRUPT),lease=NEW_LEASE)
    add(s,CALL,req(2,2,2),result(NO_MOUNT))
    # Corrupted external write is caught by actual protected readback.
    s=case();add(s,MOUNT,req(),result(CORRUPT),1,bad_write=8)
    add(s,CALL,req(1,1,mask='*'),result(NO_MOUNT))
    # Header corruption / unavailable lease before any sector access.
    s=case();add(s,MOUNT,req(),result(CORRUPT),0,lease=[0,0,0,0,0])
    add(s,MOUNT,req(),result(OK),2,lease=DEFAULT_LEASE)
    add(s,CALL,req(1,1,mask='*'),result(OK,1))
    add(s,CALL,req(2,1,1),result(CORRUPT),local_patch=(49,1))
    # Empty and complete 256-entry directory; every name/size checked
    # without any post-mount sector access.
    for fs2 in ({},{f'Z{i:03}':bytes(i%4) for i in range(256)}):
        disk=build_image(fs2);es=parse_image(disk).entries;s=case(disk)
        add(s,MOUNT,req(),result(OK),max(1,(len(es)+15)//16))
        add(s,CALL,req(1,7,mask='*'),result(OK,1))
        for i in range(len(es)):hit(s,7,1,i,es)
        add(s,CALL,req(2,7,1),result(END))
    return rows

class MappedRAM(list):
    """Fixture driver retains logical names; CPU accesses physical words."""
    def __init__(self,data,mapping):super().__init__(data);self.mapping=mapping
    def __getitem__(self,key):
        if isinstance(key,slice):return [super(MappedRAM,self).__getitem__(self.mapping.get(i,i)) for i in range(*key.indices(len(self)))]
        return super().__getitem__(self.mapping.get(key,key))
    def __setitem__(self,key,value):
        if isinstance(key,slice):
            indices=list(range(*key.indices(len(self))));values=list(value);assert len(indices)==len(values)
            for i,v in zip(indices,values):super().__setitem__(self.mapping.get(i,i),v)
        else:super().__setitem__(self.mapping.get(key,key),value)
class Model(Guarded):
    def __init__(self,relocated=False):
        super().__init__();self.relocated=relocated
        if relocated:
            from atlas_dos_snapshot import RELOCATION
            self.mapping=RELOCATION;self.ram=MappedRAM(self.ram,self.mapping)
        self.bank=0;self.external=[0xdead]*4096;self.reads=0;self.writes=0;self.bad_write=-1;self.flip_read=-1
    def read(self,a):
        if a==BANK_CTRL:return self.bank
        if WINDOW<=a<WINDOW+4096:
            assert self.bank==(WP|BANK),('unprotected/other read',self.bank,a)
            self.reads+=1
            if a-WINDOW==self.flip_read:
                self.flip_read=-1;self.ram[423]^=1
            return self.external[a-WINDOW]
        if self.relocated:
            assert a not in self.mapping,('CPU used old fixture address',self.pc,a)
            if 3200<=a<=3517:return Hack.read(self,a)
        if 420<=a<=468:return Hack.read(self,a)
        return super().read(a)
    def write(self,a,v):
        if a==BANK_CTRL:self.bank=v&0x7fff;return
        if WINDOW<=a<WINDOW+4096:
            assert self.bank==BANK and self.mounting,('foreign or protected write',self.bank,a)
            offset=a-WINDOW;self.external[offset]=v^(1 if offset==self.bad_write else 0);self.writes+=1;return
        if self.relocated:
            assert a not in self.mapping,('CPU wrote old fixture address',self.pc,a)
            if 3200<=a<=3517:return Hack.write(self,a,v)
        if 425<=a<=468:return Hack.write(self,a,v)
        return super().write(a,v)

def run_to_yield(m,rom,l,entry):
    m.ram[DISPATCH]=entry;m.pc=0
    for retires in range(2000000):
        if m.pc in (l['META_YIELD'],l['META_RETURN']):return retires
        m.step(rom[m.pc])
    raise AssertionError(('bound',entry,m.pc))
def initial(m,rom,l):
    m.ram[LEASE:VALID+1]=DEFAULT_LEASE;m.ram[INIT_SEL]=INITIAL_SELECTOR
    m.mounting=False;run_to_yield(m,rom,l,INIT)
    assert m.bank==INITIAL_SELECTOR and m.pc==l['META_RETURN']
def apply_bank_patch(bank,patch):
    if patch:
        if isinstance(patch[0],tuple):
            for i,v in patch:bank[i]=v
        else:bank[patch[0]]^=patch[1]
def drive(m,rom,l,im,call):
    if call.entry==MOUNT:m.ram[44]=2;m.ram[45:50]=header(im);m.ram[20]=2;m.ram[27]=0;m.ram[31]=2
    if call.lease is not None:m.ram[LEASE:VALID+1]=call.lease
    if call.local_patch:m.ram[call.local_patch[0]]^=call.local_patch[1]
    apply_bank_patch(m.external,call.bank_patch)
    m.bad_write=call.bad_write;m.flip_read=call.flip_read;m.ram[REQ:REQ+25]=call.request;m.mounting=call.entry==MOUNT
    old=m.external[:];cache=m.ram[CACHE:CACHE+2304];before=m.writes;step=call.entry;scans=0;retires=0
    while True:
        retires+=run_to_yield(m,rom,l,step)
        assert m.bank==INITIAL_SELECTOR and m.ram[BUSY]==0,('selector not restored',m.bank,m.ram[BUSY])
        if m.pc==l['META_RETURN']:break
        assert m.ram[OUT:OUT+17]==[0]*17,('premature result',m.ram[OUT:OUT+17])
        assert m.ram[27]==1 and m.ram[29]==0 and m.ram[30]==0
        scans+=1;assert m.ram[28]==scans<=16
        actual=im if call.media is None else call.media
        m.ram[27]=0
        if actual:m.ram[31]=2;m.ram[3840:4096]=struct.unpack_from('<256H',actual,scans*512)
        else:m.ram[31]=4
        if call.pending_lease:m.ram[LEASE:VALID+1]=call.pending_lease
        m.ram[REQ:REQ+25]=[0xdead]*25;step=RESUME
    assert scans==call.reads,(call,scans)
    assert m.ram[OUT:OUT+17]==call.want,(call.entry,call.request,m.ram[OUT:OUT+17],call.want)
    if call.want[0]==OK and call.want[3]:
        assert m.ram[44]==9 and m.ram[110:115]==call.want[12:17]
    else:assert m.ram[44]!=9 and m.ram[110:115]==[0]*5
    if call.entry!=MOUNT:assert m.external==old and m.writes==before and m.ram[CACHE:CACHE+2304]==cache
    if call.want[0]==CORRUPT:assert m.ram[245]==0 and all(m.ram[x]==0 for x in range(1200,1328,32))
    if call.entry==MOUNT and call.want[0]==OK:
        entries=parse_image(im if call.media is None else call.media).entries
        assert m.external[:16*len(entries)]==[w for i,e in enumerate(entries) for w in record(e,i,m.ram[LEASE:VALID+1])]
        assert m.writes-before==16*len(entries)
        assert m.ram[CACHE:CACHE+9*len(entries)]==[w for e in entries for w in packed(e.name)]
    return retires,scans
class TestSnapshot(unittest.TestCase):
    def test_same_listing_cost(self):
        from atlas_dos_metadata import assembled as prior_assembled
        from test_atlas_dos_metadata import drive as prior_drive
        from atlas_dos_snapshot import assembled
        im=fixtures()[0][0];entries=parse_image(im).entries
        oldrom,oldlabels=prior_assembled();m=Guarded()
        old_mount,_=prior_drive(m,oldrom,oldlabels,MOUNT,req(),im,result(OK),2)
        old_open,_=prior_drive(m,oldrom,oldlabels,CALL,req(1,1,mask='*'),im,result(OK,1),0)
        baseline=0
        for i,e in enumerate(entries):
            c,_=prior_drive(m,oldrom,oldlabels,CALL,req(2,1,1),im,result(OK,index=i,entry=e),2);baseline+=c
        rom,l=assembled(relocated=True);n=Model(True);initial(n,rom,l)
        new_mount,_=drive(n,rom,l,im,Call(MOUNT,req(),result(OK),2))
        new_open,_=drive(n,rom,l,im,Call(CALL,req(1,1,mask='*'),result(OK,1)))
        new=0
        for i,e in enumerate(entries):
            c,_=drive(n,rom,l,im,Call(CALL,req(2,1,1),result(OK,index=i,entry=e)));new+=c
        self.assertLess(new*8,baseline)
        self.assertLess(new_mount+new_open+new,old_mount+old_open+baseline)
        print(f'PASS identical {len(entries)}-entry listing: prior {baseline} vs snapshot {new} instructions; with mount/open {old_mount+old_open+baseline} vs {new_mount+new_open+new}; directory reads {2+2*len(entries)} vs 2')

    def test_integrity_gates(self):
        from atlas_dos_snapshot import source,lease_check
        from atlas_dos_metadata import branch_equal,LAYOUT
        from hackasm import first_pass,second_pass
        im=build_image({'AA':b'x'});e=parse_image(im).entries[0]
        base=source()
        bad_name=record(e,0);bad_name[:9]=packed('AB')
        bad_name[14:16]=crc32_words(struct.pack('<19H',*bad_name[:14],*DEFAULT_LEASE[:4],0),full=True)
        bad_lba=record(e,0);bad_lba[9]=32767
        bad_lba[14:16]=crc32_words(struct.pack('<19H',*bad_lba[:14],*DEFAULT_LEASE[:4],0),full=True)
        def mutated(old,new):
            assert base.count(old)==1,old
            return base.replace(old,new,1)
        name=''.join(branch_equal(a,b,'META_CORRUPT') for a,b in zip(range(430,439),range(LAYOUT['RESULT_NAME'],LAYOUT['RESULT_NAME']+9)))
        crc=branch_equal(281,444,'META_CORRUPT')+branch_equal(282,445,'META_CORRUPT')
        a=base.index('(SNAP_READ)\n');b=base.index('(SNAP_CRC)\n',a)
        part=base[a:b];assert part.count(lease_check())==3
        first=part.index(lease_check())+len(lease_check())
        without_late=base[:a]+part[:first]+part[first:].replace(lease_check(),'')+base[b:]
        start=base.index('@45\nD=M\n@439\nD=D-M\n@META_CORRUPT\nD;JLT\n')
        end=base.index('(SNAP_META_OK)\n',start)
        no_bounds=base[:start]+base[end:]
        checks=[
          ('exact name',mutated(name,''),Call(CALL,req(2,1,1),result(CORRUPT),bank_patch=tuple(enumerate(bad_name)))),
          ('CRC',mutated(crc,''),Call(CALL,req(2,1,1),result(CORRUPT),bank_patch=(13,1))),
          ('late lease',without_late,Call(CALL,req(2,1,1),result(CORRUPT),flip_read=5)),
          ('extent bound',no_bounds,Call(CALL,req(2,1,1),result(CORRUPT),bank_patch=tuple(enumerate(bad_lba)))),
          ('readback',mutated('@292\nA=M\nD=D-M\n@SNAP_RESTORE_CORRUPT\nD;JNE\n','@292\nA=M\nD=D-M\n'),Call(MOUNT,req(),result(CORRUPT),1,bad_write=8)),
        ]
        for name,code,c in checks:
            lines=code.splitlines();l=first_pass(lines);rom=[int(w,2) for w in second_pass(lines,l)]
            m=Model();initial(m,rom,l)
            if c.entry==CALL:
                drive(m,rom,l,im,Call(MOUNT,req(),result(OK),1));drive(m,rom,l,im,Call(CALL,req(1,1,mask='*'),result(OK,1)))
            with self.assertRaises(AssertionError,msg=name):drive(m,rom,l,im,c)
            self.assertEqual(m.ram[OUT],OK,name)
            print('Rejected mutant:',name)

    def run_vectors(self,relocated):
        from atlas_dos_snapshot import assembled
        rom,l=assembled(relocated=relocated);steps=sectors=calls=reads=writes=max_match=0
        for im,seq in fixtures():
            m=Model(relocated);initial(m,rom,l)
            for call in seq:
                s,r=drive(m,rom,l,im,call);steps+=s;sectors+=r;calls+=1
                if call.want[0]==OK and call.want[3]:max_match=max(max_match,s)
            reads+=m.reads;writes+=m.writes
        return calls,sectors,steps,reads,writes,max_match,len(rom)
    def test_native(self):
        old=self.run_vectors(False);new=self.run_vectors(True)
        self.assertEqual(old,new)
        calls,sectors,steps,reads,writes,max_match,size=new
        print(f'PASS both protected snapshot native layouts {calls} calls {sectors} directory sectors, {steps} instructions, {reads}/{writes} bank reads/writes; max match {max_match}; {size} words')
        self.assertLess(max_match,20000)
if __name__=='__main__':unittest.main()
