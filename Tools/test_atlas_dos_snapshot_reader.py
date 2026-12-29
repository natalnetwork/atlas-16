"""DOS1d2 linked native SDK parser + internal snapshot query tests.

No public syscall, physical media, or actual protected lease provider.
The fixture calls the fixed common QUERY entry; returned metadata stays
in kernel-private words. No data sector or raw HAL status writes.
"""
import argparse,struct
from pathlib import Path
from atlasfs import build_image,parse_image
from test_atlas_dos_snapshot_integration import Guest,STATE,COUNT,GATE_BUSY,LEASE,BANK,INITIAL_DATA_SELECTOR
from test_atlas_dos_snapshot import DEFAULT_LEASE,NEW_LEASE,record
from test_atlas_dos_metadata import req,result,header,packed,OK,END,SCAN,BAD_MASK,BAD_HANDLE,NO_MOUNT,FULL,EXHAUSTED,BAD_REQUEST,CORRUPT
from atlas_dos_snapshot import CANDIDATE_LAYOUT as L,RELOCATION

OUT=RELOCATION[400];REQUEST=L['OP']
SLOTS=list(range(L['SLOTS'],L['SLOTS_END'],L['SLOT_SIZE']))
HW=L['HIGH_WATER']
class ReaderGuest(Guest):
    def __init__(self,rom,labels):
        super().__init__(rom,labels);self.query=False;self.want=None;self.commits=0;self.query_reads=0;self.flip_commit=False
    def read(self,a):
        if self.query and 28672<=a<32768:
            assert self.ram[STATE]==2 and self.bank==0x4000|BANK
            idx=self.ram[L['RESULT_INDEX']]
            assert 0<=idx<self.ram[COUNT] and (a-28672)//16==idx
            self.query_reads+=1
        if self.query and a<16384:
            assert (3200<=a<=3526 or 6912<=a<9216 or a in (20,45,46,47,48,49,245,9998)),('reader foreign read',self.pc,a)
        return super().read(a)
    def write(self,a,v):
        if self.query:
            if a<16384:
                assert 3200<=a<=3526 or a==9998,('reader foreign write',self.pc,a,v)
                assert not (LEASE<=a<LEASE+5 or REQUEST<=a<REQUEST+25),('reader overwrote trusted input/lease',a)
            if a==OUT and v:
                assert self.want is not None
                assert v==self.want[0] and self.ram[OUT+1:OUT+17]==self.want[1:],('partial or premature status',self.pc,v,self.ram[OUT:OUT+17],self.want)
                self.commits+=1
        if self.query and self.flip_commit and a==OUT+16 and self.ram[OUT+3]!=0:
            self.flip_commit=False;self.ram[LEASE+3]^=1
        return super().write(a,v)
    def call(self,request,want,reads=0,patch=None):
        self.ram[REQUEST:REQUEST+25]=request
        if patch:patch(self)
        before=self.ram[:3200],self.ram[3840:9216]
        w,r,q=self.writes,self.reads,self.query_reads;sel=self.sel;bank=self.bank;d=self.d;previous=self.commits
        self.want=want;self.query=True
        self.until('DOS1D_CALL_QUERY','DOS1D_AFTER_QUERY')
        self.query=False
        assert self.sel==sel and self.bank==bank and self.ram[GATE_BUSY]==0 and self.d==d
        assert self.ram[OUT:OUT+17]==want,(request,want,self.ram[OUT:OUT+17])
        assert self.commits==previous+1
        assert self.writes==w and self.reads-r==reads and self.query_reads-q==reads
        assert before==(self.ram[:3200],self.ram[3840:9216]),'reader modified legacy parser or cache'
        if want[0] in (CORRUPT,NO_MOUNT) and self.ram[STATE]==0:
            assert self.ram[L['MOUNTED']]==0 and self.ram[L['COUNT']]==0 and all(self.ram[s]==0 for s in SLOTS)

def main(font):
    from package_atlas_dir_glob import profile_source
    from atlas_dos_snapshot_integration import build as prior
    from atlas_dos_snapshot_reader import build
    from atlas_instruction_image import sha
    src=profile_source(font,True)
    p,_,_,_,_=prior(src);assert sha(p)=='8d6428ae7f3a23a86bbc743aac2519a1ac3d89bcf99a9ee785dbd6583a9ab880'
    rom,manifest,ll,report,_=build(src)
    assert manifest['published_pages']==4 and report['common_linked_words']<=24576
    im=build_image({'AA':b'a','LARGE':bytes(65537),'ZZ':b''})
    es=parse_image(im).entries
    calls=0;cases=0;sectors=0;ret=0;reads=0;writes=0
    def call(g,r,w,rd=0,patch=None):
        nonlocal calls
        g.call(r,w,rd,patch);calls+=1
    def mount(g,disk=im,sel=1,lease=DEFAULT_LEASE):
        nonlocal sectors
        g.load(disk,sel,lease);sectors+=g.scan(disk)
        assert g.ram[L['MOUNTED']]==1 and g.ram[L['COUNT']]==len(parse_image(disk).entries)
        assert g.ram[OUT:OUT+17]==[0]*17 and all(g.ram[s]==0 for s in SLOTS)
    def done(g):
        nonlocal cases,ret,reads,writes
        cases+=1;ret+=g.retires;reads+=g.query_reads;writes+=g.writes
    for sel in range(4):
        g=ReaderGuest(rom,ll);g.sel=sel;g.d=0x9abc
        call(g,req(1,1,mask='*'),result(NO_MOUNT));mount(g,sel=sel)
        call(g,req(1,1,mask='*'),result(OK,1));call(g,req(1,2,mask='L*'),result(OK,2))
        call(g,req(2,2,1),result(BAD_HANDLE));call(g,req(2,1,1),result(OK,index=0,entry=es[0]),16)
        call(g,req(2,2,2),result(SCAN));call(g,req(2,2,2),result(OK,index=1,entry=es[1]),16)
        call(g,req(2,1,1),result(OK,index=1,entry=es[1]),16);call(g,req(2,1,1),result(OK,index=2,entry=es[2]),16)
        for _ in range(2):call(g,req(2,1,1),result(END))
        call(g,req(4,1),result(OK));call(g,req(2,1,1),result(BAD_HANDLE))
        call(g,req(3,2,2),result(OK));call(g,req(2,2,2),result(BAD_HANDLE))
        for op in (0,5,6,65535):call(g,req(op,1),result(BAD_REQUEST))
        call(g,req(1,0,mask='*'),result(BAD_REQUEST));call(g,req(1,1,mask='A/B'),result(BAD_MASK))
        call(g,req(1,1,mask='*'),result(OK,3))
        # Legacy lookup (or remount) must immediately revoke previous handles.
        g.ram[93:102]=packed('AA');sectors+=g.scan(im,'LOOKUP_BEGIN',expect=9,expected_stage=0)
        assert g.ram[OUT:OUT+17]==[0]*17
        call(g,req(2,1,3),result(NO_MOUNT));mount(g,sel=sel)
        call(g,req(2,1,3),result(BAD_HANDLE));call(g,req(1,1,mask='*'),result(OK,4))
        g.ram[43]=1;g.d=1;g.until('FS_HEADER_BEGIN');assert g.ram[OUT:OUT+17]==[0]*17
        call(g,req(2,1,4),result(NO_MOUNT));mount(g,sel=sel)
        call(g,req(1,2,mask='*'),result(OK,5));done(g)
    # Query during a cooperative parser yield may not see uncommitted
    # staged metadata and cannot revoke the active staging operation.
    g=ReaderGuest(rom,ll);g.load(im,1,DEFAULT_LEASE);g.until('DIR_BEGIN')
    assert g.ram[STATE]==1
    call(g,req(1,1,mask='*'),result(NO_MOUNT));assert g.ram[STATE]==1
    g.ram[27]=0;g.ram[31]=2;g.ram[3840:4096]=struct.unpack_from('<256H',im,512);g.until('DIR_WAIT')
    assert g.ram[STATE]==2;call(g,req(1,1,mask='*'),result(OK,1));done(g)
    # Revocation/identity/extent and mutated private cursor/slot bounds.
    for kind in ('lease','header','count','crc','name','late','cursor','mask','extent','valid','commit'):
        g=ReaderGuest(rom,ll);mount(g);call(g,req(1,1,mask='*'),result(OK,1))
        call(g,req(1,2,mask='*'),result(OK,2))
        n=0
        if kind=='lease':g.ram[LEASE:LEASE+5]=NEW_LEASE
        elif kind=='header':g.ram[49]^=1
        elif kind=='count':g.ram[245]^=1
        elif kind=='crc':g.external[13]^=1;n=16
        elif kind=='name':
            g.ram[6913]=ord('B')|ord('A')<<8;n=16
        elif kind=='late':g.flip_read=5;n=16
        elif kind=='cursor':g.ram[SLOTS[0]+2]=65535
        elif kind=='mask':
            for j in range(21):g.ram[SLOTS[0]+3+j]=ord('*')
        elif kind=='extent':
            from test_atlas_dos_metadata import crc32_words
            altered=record(es[0],0);altered[9]=32767
            altered[14:16]=crc32_words(struct.pack('<19H',*altered[:14],*DEFAULT_LEASE[:4],0),full=True);g.external[:16]=altered;n=16
        elif kind=='valid':g.ram[LEASE+4]=0
        elif kind=='commit':g.flip_commit=True;n=16
        call(g,req(2,1,1),result(CORRUPT),n)
        assert g.ram[HW]==2
        call(g,req(2,2,2),result(NO_MOUNT));mount(g)
        call(g,req(1,1,mask='*'),result(OK,3));done(g)
    # Full and empty directory; exact record contents and no sector re-read.
    for count in (0,256):
        disk=build_image({f'Z{i:03}':bytes(i%4) for i in range(count)})
        g=ReaderGuest(rom,ll);mount(g,disk,sel=3)
        call(g,req(1,1,mask='*'),result(OK,1))
        for i,e in enumerate(parse_image(disk).entries):call(g,req(2,1,1),result(OK,index=i,entry=e),16)
        call(g,req(2,1,1),result(END));done(g)
    g=ReaderGuest(rom,ll);mount(g)
    for i in range(1,5):call(g,req(1,i,mask='*'),result(OK,i))
    call(g,req(1,5,mask='*'),result(FULL))
    call(g,req(4,3),result(OK));call(g,req(3,3,3),result(BAD_HANDLE))
    call(g,req(1,5,mask='*'),result(OK,5));done(g)
    # Token exhaustion: never wrap on closed or refreshed mount.
    g=ReaderGuest(rom,ll);g.ram[HW]=65534;mount(g)
    call(g,req(1,1,mask='*'),result(OK,65535));call(g,req(3,1,65535),result(OK))
    call(g,req(1,1,mask='*'),result(EXHAUSTED));mount(g)
    call(g,req(1,1,mask='*'),result(EXHAUSTED));done(g)
    # Same actual linked parser, same 24 names/metadata: legacy raw lookup
    # vs private ready snapshot and owner-bound iterator. Include query
    # OPEN/END in the new measurement; no physical latency claim.
    disk=build_image({f'F{i:03}.BAS':bytes(i) for i in range(24)})
    names=parse_image(disk).entries
    old=ReaderGuest(rom,ll);old.load(disk,1,[0,0,0,0,0])
    old_sectors=old.scan(disk,expected_stage=0);old_mount=old.retires
    for e in names:
        old.ram[93:102]=packed(e.name)
        old_sectors+=old.scan(disk,'LOOKUP_BEGIN',expect=9,expected_stage=0)
        assert old.ram[110:115]==[e.first_lba,e.sectors,e.size_bytes&65535,e.size_bytes>>16,e.checksum]
    new=ReaderGuest(rom,ll);new.load(disk,1,DEFAULT_LEASE)
    new_sectors=new.scan(disk);new_mount=new.retires
    new.call(req(1,1,mask='*'),result(OK,1))
    for i,e in enumerate(names):new.call(req(2,1,1),result(OK,index=i,entry=e),16)
    new.call(req(2,1,1),result(END))
    assert old_sectors==50 and new_sectors==2
    assert (old.retires-old_mount)>(new.retires-new_mount)
    print(f'PASS linked same 24 names, legacy lookup {old.retires-old_mount} versus owner snapshot OPEN/STEP/END {new.retires-new_mount} instructions; with mount {old.retires} vs {new.retires}, {old_sectors} vs {new_sectors} directory sectors')
    # Verify the test catches removal of each critical integrated gate.
    from atlas_dos_snapshot_reader import components,ready_check,clear_results,status
    from atlas_dos_snapshot_integration import relocate
    from atlas_dos_metadata import replace_once,branch_equal,move,jump,label
    from build_atlas_os_overlay_candidate import partition
    base,common,page=components(src)
    mutation_count=0
    for kind in ('name','crc','commit','cursor','mask','header','output','status'):
        h=base;p3=page
        if kind=='name':
            p3=replace_once(p3,relocate(branch_equal(431,L['RESULT_NAME']+1,'META_CORRUPT')),'')
        elif kind=='crc':
            p3=replace_once(p3,relocate(branch_equal(281,444,'META_CORRUPT')+branch_equal(282,445,'META_CORRUPT')),'')
        elif kind=='commit':
            payload=move([RELOCATION[a] for a in range(439,444)],range(OUT+12,OUT+17))
            p3=replace_once(p3,payload+ready_check()+status(1),payload+status(1))
        elif kind=='cursor':
            checked=f'@{L["INDEX"]}\nM=D\n@DOS_CORRUPT\nD;JLT\n@{L["COUNT"]}\nD=D-M\n@DOS_CORRUPT\nD;JGT\n@DOS_END\nD;JEQ\n'
            p3=replace_once(p3,checked,f'@{L["INDEX"]}\nM=D\n@{L["COUNT"]}\nD=D-M\n@DOS_END\nD;JGE\n')
        elif kind=='mask':
            p3=replace_once(p3,'@DOS_CHECK_MASK\nD;JGT\n'+jump('DOS_CORRUPT'),'@DOS_CHECK_MASK\nD;JGT\n'+jump('DOS_CHECK_MASK_ZERO'))
        elif kind=='header':
            h=replace_once(h,jump('DOS1D_CALL_HEADER'),'')
        elif kind=='output':
            p3=replace_once(p3,label('DOS1D_QUERY')+clear_results(),label('DOS1D_QUERY'))
        else:
            p3=replace_once(p3,label('DOS1D_MATCH_DONE')+ready_check(),label('DOS1D_MATCH_DONE')+status(1))
        wr,_,wl,_,_=partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=common,extra_page=p3)
        g=ReaderGuest(wr,wl);g.load(im,1,DEFAULT_LEASE);g.scan(im)
        g.call(req(1,1,mask='*'),result(OK,1))
        try:
            if kind=='header':
                g.ram[43]=1;g.d=1;g.until('FS_HEADER_BEGIN');assert g.ram[STATE]==0
            elif kind=='output':
                g.call(req(2,1,1),result(OK,index=0,entry=es[0]),16)
                g.call(req(2,2,1),result(BAD_HANDLE))
            else:
                if kind=='name':g.ram[6913]^=1
                elif kind=='crc':g.external[13]^=1
                elif kind=='commit':g.flip_commit=True
                elif kind=='cursor':g.ram[SLOTS[0]+2]=65535
                elif kind=='mask':
                    for j in range(21):g.ram[SLOTS[0]+3+j]=ord('*')
                want=result(OK,index=0,entry=es[0]) if kind=='status' else result(CORRUPT)
                g.call(req(2,1,1),want,0 if kind in ('cursor','mask') else 16)
        except (AssertionError,RuntimeError):mutation_count+=1
        else:raise AssertionError('mutant survived: '+kind)
    assert mutation_count==8
    print('PASS eight targeted integrated reader mutants rejected')
    print(f'PASS DOS1d2 internal linked reader: {cases} cases, {calls} queries, {sectors} mount/lookup sectors, {ret} native instructions, {writes} staged writes, {reads} query reads; common {report["common_linked_words"]}, page3 {report["page3_words"]}')
    return rom,ll,report
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('font',type=Path);main(p.parse_args().font)
