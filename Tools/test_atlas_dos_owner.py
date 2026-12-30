"""Actual linked owner lifecycle and stamped private requests, test-first."""
import argparse
from pathlib import Path
from package_atlas_dir_glob import profile_source
from atlasfs import build_image,parse_image
from test_atlas_dos_file_integration import Linked
from test_atlas_dos_metadata import req,result,OK
from atlas_dos_snapshot import CANDIDATE_LAYOUT as L
from atlas_dos_file_integration import F,TOWNER,TVALID
from atlas_dos_snapshot_reader import OUT as QOUT
from atlas_instruction_image import sha

def main(font,compact=False):
    from atlas_dos_owner import build,ACTIVE,HIGH,RET,SAVE_D,BUSY,LAUNCH_ARM
    # Actual linked prior and new ROM, no trust in fixture-provided owner.
    from atlas_writer_reuse import build as prior
    src=profile_source(font,True)
    base,_,_,_,_=prior(src);assert sha(base)=='86b653c9e521ce57d7b8749a3d9ae10d5b425094eba364ca586390394e31fb3e'
    if compact:from atlas_dos_revoke_compact import build
    rom,_,ll,r,_=build(src)
    disk=build_image({'AA':b'abcdE'});entry=parse_image(disk).entries[0]
    # The existing native bus oracle permits only precise owner request
    # writes and trusted owner/scheduler reads in this profile.
    class OwnerGuest(Linked):
        def read(self,a):
            if self.file_active and a in (ACTIVE,HIGH,LAUNCH_ARM,155,2785,2805):return self.ram[a]
            return super().read(a)
        def write(self,a,v):
            if a==F.OWNER and self.file_active:
                assert v==self.ram[ACTIVE];return super(Linked,self).write(a,v)
            return super().write(a,v)
        def issue(self,expected):
            self.ram[2785]=1;self.ram[9664]=3;self.ram[3000]=1
            self.until('SHELL_APP_LOADED','DOS_OWNER_ISSUE_DONE')
            assert self.ram[ACTIVE]==expected
            self.ram[155]=14;self.ram[2805]=2 # trusted fixture app event phase
        def retire_owner(self):
            self.until('SHELL_APP_RESTORE','DOS_OWNER_AFTER_RESTORE')
            assert self.ram[ACTIVE]==0 and self.ram[F.STATE]==0 and not self.ram[TVALID]
    for sel in range(4):
        g=OwnerGuest(rom,ll,disk);g.mount(sel)
        g.query(req(1,7,mask='*'),result(F.BAD_HANDLE))
        g.file(1,owner=7,w=[F.BAD_HANDLE,0,0,0,0])
        assert not g.requests and not g.ram[L['HIGH_WATER']] and g.ram[F.ARM]==0
        g.issue(1);assert g.ram[HIGH]==1
        g.ram[155]=13;g.query(req(1,65535,mask='*'),result(F.BAD_HANDLE));g.file(1,w=[F.BAD_HANDLE,0,0,0,0]);g.ram[155]=14
        g.ram[2805]=0;g.query(req(1,65535,mask='*'),result(F.BAD_HANDLE));g.ram[2805]=2
        g.ram[2785]=0;g.file(1,w=[F.BAD_HANDLE,0,0,0,0]);g.ram[2785]=1
        assert g.ram[L['HIGH_WATER']]==g.ram[F.HW]==0 and not g.requests
        g.query(req(1,65535,mask='*'),result(OK,1));assert g.ram[L['OWNER']]==1
        g.query(req(2,7,1),result(OK,index=0,entry=entry))
        assert g.ram[TOWNER]==1 and g.ram[TVALID]==1
        g.file(1,owner=0,w=[0]*5);g.complete()
        assert g.ram[F.OUT:F.OUT+5]==[1,1,5,0,0] and g.ram[F.OWN]==1
        g.file(3,owner=555,index=2,w=[1,1,5,69,1])
        g.query(req(4,1),result(F.BAD_REQUEST));assert g.ram[F.STATE]==2
        g.retire_owner();assert g.ram[HIGH]==1 and g.ram[L['MOUNTED']]==1
        g.issue(2);g.file(3,owner=1,w=[F.BAD_HANDLE,0,0,0,0]);assert g.ram[HIGH]==2
        g.query(req(1,1,mask='*'),result(OK,2));g.query(req(2,999,1),result(F.BAD_HANDLE));g.retire_owner()
        # Exhaustion closes authority without wrapping or blocking legacy
        # apps; the cold lifetime is the only reset and disarms lease.
        g.ram[HIGH]=65534;g.issue(65535)
        g.query(req(1,0,mask='*'),result(OK,3))
        g.query(req(2,0,3),result(OK,index=0,entry=entry))
        assert g.ram[TOWNER]==65535 and g.ram[TVALID]==1
        g.retire_owner();g.issue(0)
        g.query(req(1,65535,mask='*'),result(F.BAD_HANDLE))
        assert g.ram[HIGH]==65535 and g.ram[ACTIVE]==0
        g.l['FIXTURE_COLD_PC']=[None,0];g.until('FIXTURE_COLD_PC','DOS1D_COLD_DONE')
        assert g.ram[ACTIVE:LAUNCH_ARM+1]==[0]*6 and not g.ram[3254] and not g.ram[F.HW] and not g.ram[L['HIGH_WATER']]
    # Lifecycle cannot silently drop a pending data-stage request.
    g=OwnerGuest(rom,ll,disk);g.mount(0);g.issue(1)
    g.query(req(1,0,mask='*'),result(OK,1));g.query(req(2,0,1),result(OK,index=0,entry=entry));g.file(1,w=[0]*5)
    assert g.ram[F.STATE]==1 and g.ram[27]==1
    g.until('SHELL_APP_RESTORE','DOS_OWNER_TRAP')
    assert g.ram[ACTIVE]==0 and g.ram[F.STATE]==1 and g.ram[27]==1
    # Gate cannot mint another owner by jumping directly to the
    # post-load continuation without a one-use loader receipt.
    g=OwnerGuest(rom,ll,disk);g.ram[2785]=1;g.ram[2802]=2
    g.until('SHELL_APP_START_MODE','DOS_OWNER_STOP')
    assert g.ram[HIGH]==0 and g.ram[ACTIVE]==0
    # Active owner disappears during protected record fetch: no status
    # may publish. Existing read-only bank access completes then traps.
    class Withdraw(OwnerGuest):
        def read(self,a):
            v=super().read(a)
            if getattr(self,'withdraw',False) and a>=28672 and self.query_active:
                self.withdraw=False;self.ram[ACTIVE]=0
            return v
    x=Withdraw(rom,ll,disk);x.mount(0);x.issue(1)
    x.query(req(1,0,mask='*'),result(OK,1));x.ram[L['OP']:L['OP']+25]=req(2,7,1)
    x.withdraw=True;x.query_active=True;x.until('DOS1D_CALL_QUERY','DOS_OWNER_STOP')
    assert x.ram[QOUT]==0 and x.ram[TVALID]==0 and x.ram[ACTIVE]==0
    # Mutations in the actual lifecycle/owner gate must be observable.
    from atlas_dos_owner import components,after_check,TRAP
    from atlas_dos_metadata import check_ne,clear,move,replace_once,label
    from build_atlas_os_overlay_candidate import partition
    try:components(src+'\n@3610\nM=0\n@FAIL\n0;JMP\n')
    except ValueError as e:assert 'owner scratch collision' in str(e)
    else:raise AssertionError('owner scratch collision accepted')
    h,c,page,m=components(src)
    mutants=(
        ('unarmed issue','h',check_ne(LAUNCH_ARM,1,TRAP),''),
        ('wrap generation','h','@DOS_OWNER_ISSUE_DONE\nD;JEQ\n',''),
        ('query owner from arguments','p',move([ACTIVE],[L['OWNER']]),''),
        ('scheduler phase bypass','p',check_ne(155,14,'OWNER_QUERY_DENY'),''),
        ('withdrawn owner recheck','p',after_check(L['OWNER'],'OWNER_MATCH_RECHECK'),''),
        ('abandon pending HAL','c',label('DOS_OWNER_REVOKE')+check_ne(BUSY,0,TRAP)+f'@{BUSY}\nM=1\n'+clear(ACTIVE,LAUNCH_ARM)+f'@{F.STATE}\nD=M-1\n@{TRAP}\nD;JEQ\n',label('DOS_OWNER_REVOKE')+check_ne(BUSY,0,TRAP)+f'@{BUSY}\nM=1\n'+clear(ACTIVE,LAUNCH_ARM)),
    )
    for kind,where,a,b in mutants:
        parts={'h':h,'c':c,'p':page};parts[where]=replace_once(parts[where],a,b)
        img,_,llm,_,_=partition(parts['h'],extended=True,monitor_page=True,basic_expr_common=True,extra_common=parts['c'],extra_page=parts['p'],extra_monitor=m)
        mm=Withdraw(img,llm,disk)
        if kind=='unarmed issue':
            mm.ram[2785]=1;mm.ram[2802]=2;mm.until('SHELL_APP_START_MODE','DOS_OWNER_ISSUE_DONE');assert mm.ram[ACTIVE]==1
        elif kind=='wrap generation':
            mm.ram[HIGH]=65535;mm.issue(0);assert mm.ram[HIGH]==0
        else:
            mm.mount(0);mm.issue(1)
            if kind=='query owner from arguments':
                mm.ram[L['OP']:L['OP']+25]=req(1,7,mask='*');mm.until('DOS1D_CALL_QUERY','DOS_OWNER_STOP');assert mm.ram[L['OWNER']]==7 and mm.ram[QOUT]==0
            elif kind=='scheduler phase bypass':
                mm.ram[155]=13;mm.ram[L['OP']:L['OP']+25]=req(1,0,mask='*');mm.until('DOS1D_CALL_QUERY','DOS_OWNER_STOP');assert mm.ram[QOUT]==0
            else:
                mm.query(req(1,0,mask='*'),result(OK,1))
                if kind=='withdrawn owner recheck':
                    mm.withdraw=True;mm.query(req(2,0,1),result(OK,index=0,entry=entry))
                    assert mm.ram[ACTIVE]==0 and mm.ram[TVALID]==1
                else:
                    mm.query(req(2,0,1),result(OK,index=0,entry=entry));mm.file(1,w=[0]*5)
                    mm.retire_owner();assert mm.ram[F.STATE]==0 and mm.ram[27]==1
    print('PASS six actual targeted owner/phase/lifetime/revoke mutations detected (unstamped owner independently traps)')
    print('PASS native owner lifetime four selectors, stamped read/EOF, denied teardown, stale token, unsigned maximum/exhaustion/cold reset and pending fail-stop',sha(rom),r)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('font',type=Path);p.add_argument('--compact',action='store_true');a=p.parse_args();main(a.font,a.compact)
