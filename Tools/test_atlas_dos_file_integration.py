"""Actual linked SDK32/0.39 parser, snapshot gate, file and native HAL oracle."""
import argparse,struct
from pathlib import Path
from atlasfs import build_image,parse_image
from test_atlas_dos_snapshot_integration import Guest,STATE as MSTATE,COUNT,GATE_BUSY,LEASE,BANK,INITIAL_DATA_SELECTOR
from test_atlas_dos_snapshot import DEFAULT_LEASE
from test_atlas_dos_metadata import req,result,header,packed,OK,END,SCAN,BAD_HANDLE,NO_MOUNT,CORRUPT
from test_atlas_dos_snapshot_reader import OUT as QOUT
from atlas_dos_snapshot import CANDIDATE_LAYOUT as L
from atlas_dos_file_integration import build,TOWNER,TTOKEN,TINDEX,TVALID,TICKET,components
import atlas_dos_file_data as F
from test_atlas_dos_file_data import Guest as FileGuest,packed_words

class Linked(Guest):
    def __init__(self,rom,labels,disk):
        super().__init__(rom,labels);self.image=disk;self.data_bank=[0xbeef]*4096
        self.mode='';self.lba=0;self.idx=0;self.dev=1;self.delay=0;self.hal_words=0;self.requests=[]
        self.file_active=False;self.query_active=False;self.hal_active=False
        self.data_writes=0;self.data_reads=0;self.flip_data=-1;self.flip_commit=False;self.fault_write=-1
        self.want=None;self.fault_metadata=False
    def read(self,a):
        if 0x6480<=a<=0x6486:return FileGuest.read(self,a)
        if F.WINDOW<=a<F.WINDOW+4096 and self.bank==F.WP:
            assert self.file_active and a<F.WINDOW+2048
            if self.ram[F.STATE]==2:assert a-F.WINDOW==self.ram[F.INDEX]
            else:assert (a-F.WINDOW)//256==self.ram[F.SECTORS]-self.ram[F.LEFT]
            self.data_reads+=1
            if a-F.WINDOW==self.flip_data:self.flip_data=-1;self.ram[LEASE+3]^=1
            return self.data_bank[a-F.WINDOW]
        if self.file_active and a<16384:
            assert 3200<=a<=3577 or a in (20,27,28,29,30,31,33,43,45,46,47,48,49,245,9998) or 3840<=a<4096,('foreign read',a,self.pc)
        return super().read(a)
    def write(self,a,v):
        if 0x6480<=a<=0x6486:
            assert self.hal_active
            return FileGuest.write(self,a,v)
        if F.WINDOW<=a<F.WINDOW+4096 and self.bank==F.BANK:
            assert self.file_active and self.ram[F.STATE]==1 and a<F.WINDOW+2048
            assert (a-F.WINDOW)//256==self.ram[F.SECTORS]-self.ram[F.LEFT]
            self.data_writes+=1;self.data_bank[a-F.WINDOW]=v^(a-F.WINDOW==self.fault_write);return
        if self.file_active and a<16384:
            assert 3200<=a<=3577 or a in (27,28,29,30,9998),('foreign file write',a,self.pc)
            assert not (LEASE<=a<LEASE+5 or F.OP<=a<=F.INDEX),('untrusted request/lease write',a)
            if a==F.OUT and v:
                assert self.ram[F.STATE]!=1 and self.bank==INITIAL_DATA_SELECTOR
                if self.want is not None:assert [v,*self.ram[F.OUT+1:F.OUT+5]]==self.want,('status not last',v,self.ram[F.OUT+1:F.OUT+5],self.want)
            if a==F.OUT+2 and v and self.flip_commit:self.flip_commit=False;self.ram[LEASE+3]^=1
        return super().write(a,v)
    def mount(self,sel=1,lease=DEFAULT_LEASE):
        self.load(self.image,sel,lease)
        self.scan(self.image)
    def query(self,r,w):
        self.ram[L['OP']:L['OP']+25]=r
        self.query_active=True;sel=self.sel;bank=self.bank;d=self.d
        self.until('DOS1D_CALL_QUERY','DOS1D_AFTER_QUERY')
        self.query_active=False
        assert self.sel==sel and self.bank==bank and self.d==d and self.ram[GATE_BUSY]==0
        assert self.ram[QOUT:QOUT+17]==w,(r,self.ram[QOUT:QOUT+17],w)
    def match(self,entry,idx=0,owner=7,token=1,mask='*'):
        self.query(req(1,owner,mask=mask),result(OK,token))
        for i in range(idx):self.query(req(2,owner,token),result(SCAN))
        self.query(req(2,owner,token),result(OK,index=idx,entry=entry))
        assert self.ram[TOWNER:TVALID+1]==[owner,token,idx,1]
    def file(self,op,owner=7,token=1,index=0,w=None):
        self.ram[F.OP:F.INDEX+1]=[op,owner,token,index]
        # Never a raw metadata contract. Deliberately poison internal
        # input fields before idle OPEN to prove they are replaced.
        if op==1 and self.ram[F.STATE]==0:self.ram[F.LB:F.ARM+1]=[0xffff]*6
        sel=self.sel;bank=self.bank;d=self.d
        before=self.ram[44:45],self.ram[110:115],self.ram[131],self.ram[4096:6144]
        self.want=w;self.file_active=True
        self.until('DOS1D_CALL_FILE','DOS1D_AFTER_FILE')
        self.file_active=False
        assert self.sel==sel and self.bank==bank and self.d==d and self.ram[GATE_BUSY]==0
        assert before==(self.ram[44:45],self.ram[110:115],self.ram[131],self.ram[4096:6144])
        if w is not None:assert self.ram[F.OUT:F.OUT+5]==w,(op,self.ram[F.OUT:F.OUT+5],w)
    def drain(self):
        for i in range(1000):
            if self.ram[27]==0 and self.ram[33]==0 and self.ram[31]!=1:return
            self.hal_active=True;self.until('SECTOR_STEP','CONSOLE_STEP');self.hal_active=False
            if self.mode=='timeout' and self.dev==3:self.ram[21]=(self.ram[35]+1000)&65535
        raise AssertionError('HAL timeout')
    def complete(self,action=None):
        count=0
        while self.ram[F.STATE]==1:
            assert count<8 and self.ram[F.OUT:F.OUT+5]==[0]*5
            self.drain()
            if action:action(self,count)
            self.file(2,owner=999,token=65535,index=65535)
            count+=1
        return count
def main(font):
    from package_atlas_dir_glob import profile_source
    from atlas_dos_snapshot_reader import build as prior
    from atlas_instruction_image import sha
    src=profile_source(font,True)
    p,_,_,_,_=prior(src);assert sha(p)=='bef3c7c2d58c91a097eeac286161dc7a3dc0a506d7d521ef84102547b51032cf'
    rom,_,ll,report,_=build(src)
    cases=0;ret=0;sec=0;wr=0;rd=0
    def done(g):
        nonlocal cases,ret,sec,wr,rd
        cases+=1;ret+=g.retires;sec+=len(g.requests);wr+=g.data_writes;rd+=g.data_reads
    for size in (0,1,511,512,513,1025,4095,4096,4097,65536):
        disk=build_image({'AA':bytes((x*13)&255 for x in range(size))})
        e=parse_image(disk).entries[0];g=Linked(rom,ll,disk);g.mount(size%4);g.match(e)
        if size>4096:
            g.file(1,w=[F.LARGE,0,0,0,0]);assert not g.requests and not g.data_writes
        else:
            g.file(1,w=[F.OK,1,0,0,0] if not size else [0]*5)
            if size:
                g.query(req(2,7,1),result(F.BUSY));g.file(3,w=[0]*5)
                g.file(2,w=[0]*5) # actual HAL command not yet consumed
                g.complete()
                assert g.ram[F.OUT:F.OUT+5]==[F.OK,1,size,0,0]
            assert g.requests==list(range(e.first_lba,e.first_lba+e.sectors))
            assert g.data_bank[:e.sectors*256]==packed_words(e.data.ljust(e.sectors*512,b'\0'))
            assert g.data_bank[e.sectors*256:]==[0xbeef]*(4096-e.sectors*256)
            assert g.ram[TVALID]==0
            for index in sorted({0,max(0,(size+1)//2-1),256,2047}):
                if index*2<size:
                    word=int.from_bytes(e.data[index*2:index*2+2],'little')
                    g.file(3,index=index,w=[F.OK,1,size,word,min(2,size-2*index)])
                else:g.file(3,index=index,w=[F.BAD_REQUEST,0,0,0,0])
            g.file(3,owner=8,w=[F.BAD_HANDLE,0,0,0,0])
            g.file(3,token=2,w=[F.BAD_HANDLE,0,0,0,0])
            g.query(req(4,8),result(OK));assert g.ram[F.STATE]==2
            g.query(req(4,7),result(OK));assert g.ram[F.STATE]==0
            g.file(3,w=[F.BAD_HANDLE,0,0,0,0])
        done(g)
    disk=build_image({'AA':b'x','BB':bytes(513),'ZZ':b''});es=parse_image(disk).entries
    for mode in ('no_ticket','owner','token','reuse','query','record','name','header','lease','late','checksum','writeback','device','timeout','legacy_pending','legacy_header','cold','late_commit'):
        g=Linked(rom,ll,disk);g.mount(3)
        if mode=='no_ticket':g.file(1,w=[F.BAD_HANDLE,0,0,0,0]);assert not g.requests;done(g);continue
        g.match(es[1],idx=1,mask='BB')
        if mode=='owner':g.file(1,owner=8,w=[F.BAD_HANDLE,0,0,0,0])
        elif mode=='token':g.file(1,token=2,w=[F.BAD_HANDLE,0,0,0,0])
        elif mode=='query':g.query(req(2,7,1),result(SCAN));g.file(1,w=[F.BAD_HANDLE,0,0,0,0])
        elif mode in ('record','name','header','lease'):
            if mode=='record':g.external[16+13]^=1
            elif mode=='name':g.ram[QOUT+4]^=1
            elif mode=='header':g.ram[49]^=1
            else:g.ram[LEASE+3]^=1
            g.file(1,w=[F.BAD_HANDLE if mode=='name' else F.CORRUPT,0,0,0,0])
        else:
            g.file(1,w=[0]*5)
            if mode=='late':g.flip_data=4
            if mode=='writeback':g.fault_write=4
            if mode in ('device','timeout'):g.mode=mode
            if mode=='checksum':
                bad=bytearray(disk);bad[es[1].first_lba*512]^=1;g.image=bytes(bad)
            if mode=='legacy_pending':
                g.ram[43]=3
                g.until('FS_STEP','CONSOLE_STEP')
                assert g.ram[43]==3 and g.ram[F.STATE]==1 # scheduler blocked
            if mode=='late_commit':g.flip_commit=True
            g.complete()
            expected=F.OK if mode in ('reuse','legacy_header','cold') else F.IO if mode in ('device','timeout') else F.CORRUPT
            assert g.ram[F.OUT]==expected,(mode,g.ram[F.OUT:F.OUT+5])
            if mode=='reuse':
                g.file(4,w=[F.OK,0,0,0,0]);g.file(1,w=[F.BAD_HANDLE,0,0,0,0])
                assert len(g.requests)==2
            elif mode=='legacy_header':
                g.ram[43]=1;g.d=1;g.until('FS_HEADER_BEGIN');assert g.ram[F.STATE]==0 and g.ram[TVALID]==0
            elif mode=='cold':
                g.l['FIXTURE_COLD_PC']=[None,0];g.until('FIXTURE_COLD_PC','DOS1D_COLD_DONE');assert g.ram[F.STATE]==0 and g.ram[F.HW]==0 and g.ram[F.ARM]==0 and g.ram[TVALID]==0
            else:
                assert g.ram[F.OUT+1:F.OUT+5]==[0]*4 and g.ram[F.STATE]==0
        if mode in ('owner','token','query','record','name','header','lease'):assert not g.requests and not g.data_writes and g.ram[TVALID]==0
        done(g)
    # Ticket cannot survive any query, including rejected requests.
    g=Linked(rom,ll,disk);g.mount();g.match(es[1],idx=1,mask='BB')
    g.query(req(2,8,1),result(BAD_HANDLE));g.file(1,w=[F.BAD_HANDLE,0,0,0,0])
    assert not g.requests;done(g)
    g=Linked(rom,ll,disk);g.mount();g.match(es[1],idx=1,mask='BB')
    g.ram[QOUT+12]^=1;g.file(1,w=[F.CORRUPT,0,0,0,0]);assert not g.requests;done(g)
    # Re-open another exact match after close; previous file token is stale.
    g=Linked(rom,ll,disk);g.mount();g.match(es[0]);g.file(1);g.complete()
    g.file(4,w=[F.OK,0,0,0,0])
    g.match(es[1],idx=1,mask='BB',token=2);g.file(1,token=2);g.complete()
    assert g.ram[F.OUT:F.OUT+5]==[1,2,513,0,0]
    g.file(3,token=1,w=[F.BAD_HANDLE,0,0,0,0]);g.file(3,token=2,index=256,w=[1,2,513,0,1]);done(g)
    # A direct forced parser entry during owned file scan is fail-stop,
    # never silently discards a pending HAL command. Normal FS_STEP defers.
    g=Linked(rom,ll,disk);g.mount();g.match(es[1],idx=1,mask='BB');g.file(1,w=[0]*5)
    assert g.ram[27]==1
    try:g.until('FS_HEADER_BEGIN')
    except RuntimeError:pass
    else:raise AssertionError('unsafe header during file scan')
    assert g.ram[27]==1 and g.ram[F.OUT]==0;done(g)
    g=Linked(rom,ll,disk);g.mount();g.match(es[0]);g.ram[F.BANK_BUSY]=1
    try:g.file(1)
    except RuntimeError:pass
    else:raise AssertionError('stale bank busy not fail-stop')
    assert not g.requests and not g.data_writes;done(g)
    # Mutations of integrated authorization and publication edges.
    from atlas_dos_metadata import replace_once,branch_equal,label,clear,jump
    from atlas_dos_file_integration import clear_file
    from build_atlas_os_overlay_candidate import partition
    parts=components(src);h,c,page=parts[:3];monitor=parts[3] if len(parts)==4 else None;rejected=0
    for kind in ('owner','token','ticket','record','metadata','scheduler','teardown'):
        hp=h;pp=page
        if kind in ('owner','token'):
            addr=TOWNER if kind=='owner' else TTOKEN
            other=F.OWNER if kind=='owner' else F.TOKEN
            pp=pp.replace(branch_equal(addr,other,'FILE_BAD_TICKET'),'')
        elif kind=='ticket':
            from atlas_dos_metadata import check_ne
            # Preserve ticket owner/index fields when validity was revoked
            # by a second request; direct private validity loss alone must
            # still reject OPEN.
            pp=replace_once(pp,check_ne(TVALID,1,'FILE_BAD_TICKET'),'')
        elif kind=='record':
            # Skip protected re-read on file OPEN, retain prior checked
            # snapshot words. Mutated bank must no longer go undetected.
            a=pp.index(label('DOS1D_FILE'));b=pp.index(label('FILE_MATCH_DONE'))
            pp=pp[:a]+replace_once(pp[a:b],jump('SNAP_READ'),jump('FILE_MATCH_DONE'))+pp[b:]
        elif kind=='metadata':
            from atlas_dos_file_integration import META
            pp=replace_once(pp,branch_equal(META[0],QOUT+12,'META_CORRUPT'),'')
        elif kind=='scheduler':
            hp=replace_once(hp,label('FS_STEP')+f'@{F.STATE}\nD=M-1\n@CONSOLE_STEP\nD;JEQ\n',label('FS_STEP'))
        elif kind=='teardown':
            pp=replace_once(pp,branch_equal(F.OWN,L['OWNER'],'FILE_QUERY_STATUS')+clear_file(),branch_equal(F.OWN,L['OWNER'],'FILE_QUERY_STATUS'))
        raw,_,labels,_,_=partition(hp,extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=pp,extra_monitor=monitor)
        g=Linked(raw,labels,disk);g.mount();g.match(es[1],idx=1,mask='BB')
        try:
            if kind=='owner':g.file(1,owner=8,w=[F.BAD_HANDLE,0,0,0,0])
            elif kind=='token':g.file(1,token=2,w=[F.BAD_HANDLE,0,0,0,0])
            elif kind=='ticket':g.ram[TVALID]=0;g.file(1,w=[F.BAD_HANDLE,0,0,0,0])
            elif kind=='record':g.external[16+13]^=1;g.file(1,w=[F.CORRUPT,0,0,0,0])
            elif kind=='metadata':g.ram[QOUT+12]^=1;g.file(1,w=[F.CORRUPT,0,0,0,0])
            elif kind=='scheduler':
                g.file(1,w=[0]*5);g.ram[43]=3;g.until('FS_STEP','CONSOLE_STEP');assert g.ram[43]==3
            elif kind=='teardown':
                g.file(1);g.complete();g.query(req(4,7),result(OK));assert g.ram[F.STATE]==0
        except (AssertionError,RuntimeError):rejected+=1
        else:raise AssertionError('integrated file mutant survived: '+kind)
    assert rejected==7
    print('PASS 7 targeted integrated authorization mutations rejected')
    print(f'PASS linked DOS1d3b {cases} cases, {sec} file READ sectors, {ret} native instructions, {wr} file staged writes, {rd} WP reads; common {report["common_linked_words"]}, page3 {report["page3_words"]}, SHA {sha(rom)}')
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('font',type=Path);main(p.parse_args().font)
