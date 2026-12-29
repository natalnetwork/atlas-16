"""DOS1d1: exact SDK32/0.39 common parser + guarded fourth-page capture.

Run the linked native Hack instructions, not a replacement parser. The host
fixture supplies the existing read-only HAL response and a candidate lease.
No bootable artifact, application ABI, physical device, or real lease claim.
"""
import argparse,struct
from pathlib import Path
from hack_ref import Hack
from atlasfs import build_image,parse_image
from test_atlas_dos_snapshot import record,DEFAULT_LEASE,NEW_LEASE
from test_atlas_dos_metadata import header,packed
from atlas_dos_snapshot import RELOCATION

SELECTOR=25760
BANK_CTRL=0x6430
WINDOW=0x7000
BANK=218
STATE=3521
COUNT=3522
GATE_BUSY=3526
LEASE=RELOCATION[420]
INITIAL_DATA_SELECTOR=0x4567

class Guest(Hack):
    def __init__(self,rom,labels):
        super().__init__()
        self.rom=struct.unpack('<'+'H'*(len(rom)//2),rom);self.l=labels
        self.sel=0;self.bank=INITIAL_DATA_SELECTOR;self.external=[0xdead]*4096
        self.reads=0;self.writes=0;self.retires=0;self.bad_write=-1
        self.flip_read=-1;self.bad_selector=False;self.nr=0;self.ports=[]
    def read(self,a):
        if a==SELECTOR:return self.sel
        if a==BANK_CTRL:return self.bank
        if WINDOW<=a<WINDOW+4096:
            assert self.bank==(0x4000|BANK),('unprotected read',self.bank,a)
            self.reads+=1
            if a-WINDOW==self.flip_read:
                self.flip_read=-1;self.ram[LEASE+3]^=1
            return self.external[a-WINDOW]
        return super().read(a)
    def write(self,a,v):
        if a==SELECTOR:
            self.ports.append(('rom',v))
            if not self.bad_selector:self.sel=v
            return
        if a==BANK_CTRL:self.ports.append(('data',v));self.bank=v;return
        if WINDOW<=a<WINDOW+4096:
            assert self.bank==BANK and self.ram[STATE]==1,('write without stage',self.bank,a)
            assert self.ram[245]-1==(a-WINDOW)//16
            self.external[a-WINDOW]=v^(1 if a-WINDOW==self.bad_write else 0)
            self.writes+=1;return
        if a==STATE and v==2:assert self.ram[COUNT]==self.ram[245]==self.ram[47],('early commit',self.pc)
        super().write(a,v)
    def until(self,entry,stop='CONSOLE_STEP',budget=4000000):
        self.pc=self.l[entry][1];n=0
        while self.pc!=self.l[stop][1]:
            if self.pc==self.l['DOS1D_FATAL'][1] or self.pc==self.l['FAIL'][1]:raise RuntimeError('gate fail-stop')
            assert n<budget,(entry,self.pc,n)
            self.step(self.rom[self.pc+(8192*self.sel if self.pc>=24576 else 0)])
            n+=1
        self.retires+=n
    def load(self,image,selector,lease):
        self.sel=selector;self.ram[LEASE:LEASE+5]=lease
        self.ram[44]=2;self.ram[45:50]=header(image);self.ram[20]=2;self.ram[27]=0;self.ram[31]=2
    def scan(self,image,entry='DIR_BEGIN',pending=None,expect=8,expected_stage=2):
        sel=self.sel;bank=self.bank;writes=self.writes;n=0
        self.until(entry)
        while self.ram[44]==7:
            assert self.bank==bank and self.sel==sel and self.ram[GATE_BUSY]==0
            assert self.ram[STATE]!=2,('ready before directory verify',n)
            assert self.ram[27]==1 and self.ram[29:31]==[0,0]
            lba=self.ram[28];n+=1
            assert lba==n
            self.ram[27]=0;self.ram[31]=2
            self.ram[3840:4096]=struct.unpack_from('<256H',image,lba*512)
            if pending is not None and n==1:self.ram[LEASE:LEASE+5]=pending
            self.until('DIR_WAIT')
        assert self.sel==sel and self.bank==bank and self.ram[GATE_BUSY]==0
        assert self.ram[44]==expect,(expect,self.ram[44])
        assert self.ram[STATE]==expected_stage,(expected_stage,self.ram[STATE])
        if expected_stage==2:
            es=parse_image(image).entries
            assert self.ram[COUNT]==len(es)
            assert self.external[:16*len(es)]==[w for i,e in enumerate(es) for w in record(e,i,self.ram[LEASE:LEASE+5])]
            assert self.writes-writes==16*len(es)
            assert self.ram[6912:6912+9*len(es)]==[w for e in es for w in packed(e.name)]
        elif expected_stage==0:assert self.ram[COUNT]==0
        return n

def main(font):
    from package_atlas_dir_glob import profile_source
    from atlas_dos_snapshot_integration import build
    from build_atlas_os_overlay_candidate import partition
    from atlas_instruction_image import sha
    source=profile_source(font,True)
    baseline,_,_,report,_=partition(source,extended=True,monitor_page=True,basic_expr_common=True)
    assert sha(baseline)=='199b24b7ade1f44eb4beabe2a0817a2d80d8035b4e2f489602babbd1ad4df5d0'
    image,manifest,labels,report,_=build(source)
    assert manifest['published_pages']==4 and report['common_linked_words']<=24576
    im=build_image({'AA':b'x','LARGE':bytes(65537),'ZZ':b''})
    cases=0;checks=0;scans=0;ret=0;reads=0;writes=0
    def done(g):
        nonlocal cases,ret,reads,writes
        cases+=1;ret+=g.retires;reads+=g.reads;writes+=g.writes
    # Gate must restore each possible existing instruction page, including 3.
    for sel in range(4):
        g=Guest(image,labels);g.load(im,sel,DEFAULT_LEASE)
        scans+=g.scan(im)
        # Lookup rebuilds normal name cache, but must revoke candidate BEFORE
        # any new sector fetch and never stage it as a new immutable mount.
        e=parse_image(im).entries[1];g.ram[93:102]=packed(e.name)
        prev=g.writes;scans+=g.scan(im,'LOOKUP_BEGIN',expect=9,expected_stage=0)
        assert g.ram[110:115]==[e.first_lba,e.sectors,e.size_bytes&65535,e.size_bytes>>16,e.checksum]
        assert g.writes==prev
        g.load(im,sel,DEFAULT_LEASE);scans+=g.scan(im)
        g.ram[43]=1;g.d=1;g.until('FS_HEADER_BEGIN')
        assert g.ram[STATE]==0 and g.ram[COUNT]==0 and g.ram[44]==1 and g.sel==sel
        done(g)
    # Error while staging and after staging, ordinary parser semantics.
    for mode in ('badmedia','wrongcrc','zero','absent','changed','readback','late'):
        g=Guest(image,labels);g.load(im,1,DEFAULT_LEASE);disk=im
        expected=8
        pending=None
        if mode=='badmedia':
            x=bytearray(im);x[512+31]=1;disk=bytes(x);expected=4
        if mode=='wrongcrc':g.ram[49]^=1;expected=4
        if mode=='zero':g.ram[LEASE:LEASE+5]=[0,0,0,0,1]
        if mode=='absent':g.ram[LEASE+4]=0
        if mode=='changed':pending=NEW_LEASE
        if mode=='readback':g.bad_write=8
        if mode=='late':g.flip_read=5
        scans+=g.scan(disk,pending=pending,expect=expected,expected_stage=0)
        if mode in ('zero','absent','changed'):assert g.writes==0
        if mode in ('readback','late'):assert g.writes==16
        if expected==4:assert g.ram[245]==0 and g.ram[45:50]==[0]*5
        done(g)
    # Full capacity, every record verified by independent CRC/name oracle.
    for count in (0,256):
        disk=build_image({f'Z{i:03}':bytes(i%4) for i in range(count)})
        g=Guest(image,labels);g.load(disk,2,DEFAULT_LEASE)
        scans+=g.scan(disk);done(g)
    # Invalid or busy gate never enters page3; common fatal stop.
    for kind in ('busy','selector','writeback'):
        g=Guest(image,labels);g.load(im,0,DEFAULT_LEASE)
        if kind=='busy':g.ram[GATE_BUSY]=1
        if kind=='selector':g.sel=4
        if kind=='writeback':g.bad_selector=True
        try:g.until('DIR_BEGIN')
        except RuntimeError:pass
        else:raise AssertionError('unsafe gate: '+kind)
        assert g.writes==0 and g.ram[STATE]!=2
    # Explicit mutation checks: prove that missing stage ordering, lease,
    # and return gates are caught by this integrated parser oracle.
    from atlas_dos_snapshot_integration import hooked,gate_source,page_source,relocate,SAVE_PAGE
    from atlas_dos_snapshot import lease_check
    from atlas_dos_metadata import replace_once
    common=gate_source();page=page_source();base=hooked(source)
    def mutant(src=base,gates=common,p3=page):
        rom,_,ll,_,_=partition(src,extended=True,monitor_page=True,basic_expr_common=True,extra_common=gates,extra_page=p3)
        return Guest(rom,ll)
    good=Guest(image,labels);good.load(im,1,DEFAULT_LEASE);good.scan(im)
    good.ram[93:102]=packed('AA');good.until('LOOKUP_BEGIN','DOS1D_CALL_INIT')
    assert good.ram[STATE]==0
    good=Guest(image,labels);good.load(im,1,DEFAULT_LEASE);good.until('DIR_BEGIN')
    good.ram[27]=0;good.ram[31]=2;good.ram[3840:4096]=struct.unpack_from('<256H',im,512)
    good.until('DIR_WAIT','DOS1D_CALL_VERIFY');good.ram[LEASE+3]^=1
    good.until('DOS1D_CALL_VERIFY');assert good.ram[STATE]==0 and good.ram[44]==8
    rejected=0
    for kind in ('header_revoke','lookup_revoke','missing_entry','no_late_lease','no_restore'):
        src=base;gates=common;p3=page
        if kind=='header_revoke':
            src=replace_once(src,'@DOS1D_CALL_HEADER\n0;JMP\n','')
        elif kind=='lookup_revoke':
            src=replace_once(src,'@DOS1D_CALL_LOOKUP\n0;JMP\n','')
        elif kind=='missing_entry':
            src=replace_once(src,'@DOS1D_CALL_ENTRY\n0;JMP\n','')
        elif kind=='no_late_lease':
            pos=p3.index('(DOS1D_VERIFY)\n')
            prefix=p3[:pos];tail=p3[pos:]
            # Only the last verification gate is removed. Stage succeeds
            # then a lease changes after all entry readbacks.
            tail=tail.replace(relocate(lease_check()),'',1)
            p3=prefix+tail
        else:
            old=f'@{SAVE_PAGE}\nD=M\n@{SELECTOR}\n(DOS1D_RETURN_WRITE)\nM=D\nD=M\n@{SAVE_PAGE}\nD=D-M\n@DOS1D_FATAL\nD;JNE\n'
            gates=replace_once(gates,old,'')
        g=mutant(src,gates,p3);g.load(im,1,DEFAULT_LEASE)
        try:
            if kind=='no_late_lease':
                # Run through the actual capture gates until the final
                # VERIFY hook. Change the trusted lease only at that edge.
                g.until('DIR_BEGIN');g.ram[27]=0;g.ram[31]=2
                g.ram[3840:4096]=struct.unpack_from('<256H',im,512)
                g.until('DIR_WAIT','DOS1D_CALL_VERIFY')
                g.ram[LEASE+3]^=1
                g.until('DOS1D_CALL_VERIFY')
                assert g.ram[STATE]==0
            else:
                g.scan(im)
                if kind=='header_revoke':
                    g.ram[43]=1;g.d=1;g.until('FS_HEADER_BEGIN')
                    assert g.ram[STATE]==0
                elif kind=='lookup_revoke':
                    g.ram[93:102]=packed('AA');g.until('LOOKUP_BEGIN','DOS1D_CALL_INIT');assert g.ram[STATE]==0
        except (AssertionError,RuntimeError):rejected+=1
        else:raise AssertionError('mutant survived: '+kind)
    assert rejected==5
    print('PASS five targeted integrated lifecycle/selector mutants rejected')
    print(f'PASS DOS1d1 actual linked parser: {cases} scenarios, {scans} sectors, {ret} native instructions, {writes} bank writes, {reads} readbacks; three fail-stop probes; common {report["common_linked_words"]}, fourth page {report["page3_words"]}')
    return image,labels,report
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('font',type=Path);main(p.parse_args().font)
