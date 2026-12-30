"""Independent native oracle for common cleanup, paired baseline/candidate."""
import argparse,struct
from pathlib import Path
from package_atlas_dir_glob import profile_source
from atlas_instruction_image import sha
from hack_ref import Hack

# Oracle enumerates actual DOS1e private words, independent of generator.
SHARED=({3390,3422,3454,3486,3545,3547,3548,3551,3563} |
        set(range(3230,3247))|set(range(3327,3339))|set(range(3574,3578))|
        set(range(3534,3545)))
MOUNT={3521,3522,3341,3342}
OWNERS={3301,3531}
OWNER_SCRATCH={3610,3612,3613,3614,3615}
TRAP_CLEAR={3610,3615,3577,3230,3540}
HOOKS=('SHELL_APP_BEGIN','SHELL_APP_RESTORE','SHELL_APP_ERROR','SHELL_APP_QUARANTINE','FS_HEADER_BEGIN','FAIL')
AFTER=('DOS_OWNER_AFTER_BEGIN','DOS_OWNER_AFTER_RESTORE','DOS_OWNER_AFTER_ERROR','DOS_OWNER_AFTER_QUARANTINE','DOS_OWNER_AFTER_MOUNT','IDLE')
# Modes 0/1 normal idle/verified, 2 pending, 3 gate busy, 4 bank busy,
# 5 lifecycle busy, 6 bad fixed return (direct revoke), 7 fatal idle,
# 8 fatal verified, 9 fatal pending. No new media data authority.
def seeds(sel,hook,mode):
    a={i:((i*37+sel*101+hook*17+mode)&65535) or 43690 for i in range(3200,3616)}
    a.update({16:5633,21:65535,22:9,27:0,31:2,33:0,43:7,44:8,
              3610:9,3611:9,3612:0,3613:0,3614:int(mode==5),3615:1,
              3526:int(mode==3 or mode>=7),3562:int(mode==4 or mode>=7),
              3545:1 if mode in (2,9) else 2 if mode in (1,8) else 0})
    if mode in (2,9):a.update({27:1,31:1,33:3})
    if mode==6:a.update({3612:1234,3613:0x9abc})
    return a
def cases():
    rows=[(sel,hook,mode,irq) for sel in range(4) for hook in range(6)
          for mode in (0,1) for irq in (0,1)]
    rows += [(sel,hook,mode,irq) for sel in range(4) for hook in range(6) for mode in (2,3,4,5) for irq in (0,1)]
    rows += [(sel,0,mode,irq) for sel in range(4) for mode in (6,7,8,9) for irq in (0,1)]
    return rows
def entry_stop(labels,hook,mode):
    entry=HOOKS[hook] if mode<6 else 'DOS_OWNER_REVOKE' if mode==6 else 'DOS1D_FATAL'
    stop=AFTER[hook] if mode<2 else 'DOS1D_TRAP' if mode in (7,8) else 'DOS_OWNER_STOP'
    return labels[entry][1],labels[stop][1]
def expected(sel,hook,mode,labels,irq=0):
    a=seeds(sel,hook,mode)
    if mode in (0,1,6):
        for k in SHARED|OWNERS|OWNER_SCRATCH:a[k]=0
        if mode==6:a.update({3612:1234,3613:0x9abc,3614:1})
        elif hook==5:
            for k in MOUNT|{3590}:a[k]=0
            a[16]=5887
    elif mode in (7,8):
        for k in SHARED|MOUNT|{3610,3615}:a[k]=0
    else:
        for k in TRAP_CLEAR:a[k]=0
        if mode<6:
            # Hooks always save D and their fixed actual label.
            a[3612]=labels['DOS_OWNER_AFTER_'+('BEGIN','RESTORE','ERROR','QUARANTINE','MOUNT','FAIL')[hook]][1]
            a[3613]=0x9abc;a[3614]=1
    if irq:a[21]=0;a[22]=10
    return a

class Native(Hack):
    def __init__(self,img,labels,case):
        super().__init__();self.words=struct.unpack(f'<{len(img)//2}H',img)
        self.sel,self.hook,self.mode,_=case;self.labels=labels;self.bank=0x4567
        self.ram=[0]*32768
        for i,v in seeds(self.sel,self.hook,self.mode).items():self.ram[i]=v
        self.writes=0
    def read(self,a):
        if a==25760:return self.sel
        if a==0x6430:return self.bank
        if a>=0x7000:raise AssertionError('external data read')
        return super().read(a)
    def write(self,a,v):
        self.writes+=1
        if a==0x6430:self.bank=v;return
        if a==25760 or a>=0x7000:raise AssertionError('selector/external write')
        assert a in SHARED|MOUNT|OWNERS|OWNER_SCRATCH|{3590,16}
        return super().write(a,v)
    def run(self):
        self.pc,stop=entry_stop(self.labels,self.hook,self.mode);self.d=0x9abc;count=0
        while self.pc!=stop:
            assert count<1000,(self.pc,stop)
            self.step(self.words[self.pc+(8192*self.sel if self.pc>=24576 else 0)]);count+=1
        for i,v in expected(self.sel,self.hook,self.mode,self.labels).items():
            assert self.ram[i]==v,(self.hook,self.mode,i,self.ram[i],v)
        assert self.bank==(0 if self.hook==5 and self.mode<2 else 0x4567)
        if self.mode<2:assert self.d==(5887 if self.hook==5 else 0x9abc)
        return count,self.writes

def main(font,red=False):
    from atlas_dos_owner import build as old
    if red:new=old
    else:from atlas_dos_revoke_compact import build as new
    src=profile_source(font,True)
    base,_,bl,br,_=old(src);assert sha(base)=='fde971e96693abf092189c1426e01f9b2ab58d79c1e3c78c9383fd7a24403cc9'
    cand,_,cl,cr,_=new(src)
    metrics=[]
    for row in cases():
        if row[-1]:continue # native interpreter has no IRQ; dedicated RTL covers all.
        a=Native(base,bl,row).run();b=Native(cand,cl,row).run();metrics.append((row,a,b))
    assert cr['common_linked_words']<=br['common_linked_words']-200,('common ROM was not reclaimed',br['common_linked_words'],cr['common_linked_words'])
    for row,a,b in metrics:
        _,hook,mode,_=row
        if mode<2 and hook==5:assert b[0]<a[0]-100 and b[1]<a[1]-50
        elif mode in (2,3,4,5,9):assert a==b
        elif mode<2:assert b[0]<=a[0]+3 and b[1]==a[1]
    print('PASS native paired cleanup',len(metrics),'cases; common words',br['common_linked_words'],cr['common_linked_words'])
    if not red:
        from unittest.mock import patch
        from atlas_dos_revoke_compact import components,SHARED as ENTRY
        from atlas_dos_owner import components as old_components
        from atlas_dos_metadata import clear,label,jump,replace_once
        from build_atlas_os_overlay_candidate import partition
        h,c,p,m=components(src)
        oldh,oldc,oldp,oldm=old_components(src)
        # Negative source topology probes: no arbitrary extra entrance
        # to the FAIL continuation or drift in the timer-only handler.
        for modified in (oldh+jump('DOS_OWNER_AFTER_FAIL'),oldh.replace('@21\nMD=M+1','@3230\nMD=M+1',1)):
            with patch('atlas_dos_revoke_compact.prior_components',return_value=(modified,oldc,oldp,oldm)):
                try:components(src)
                except ValueError:pass
                else:raise AssertionError('unsafe source accepted')
        prefix=label('DOS_OWNER_AFTER_FAIL')+clear(3590)
        cases_mut=[
            ('normal marker','c','D=0\n'+label(ENTRY),'D=1\n'+label(ENTRY),(0,0,0,0)),
            ('fatal marker','c','D=1\n'+jump(ENTRY),'D=0\n'+jump(ENTRY),(0,0,7,0)),
            ('lost slot zero','c',label(ENTRY)+clear(3390),label(ENTRY),(0,1,1,0)),
            ('lost mount revoke','h',prefix+clear(3521,3522,3341,3342),prefix,(0,5,1,0)),
        ]
        for name,part,a,b,row in cases_mut:
            hh,cc=h,c
            if part=='h':hh=replace_once(h,a,b)
            else:cc=replace_once(c,a,b)
            img,_,ll,_,_=partition(hh,extended=True,monitor_page=True,basic_expr_common=True,extra_common=cc,extra_page=p,extra_monitor=m)
            try:Native(img,ll,row).run()
            except AssertionError:pass
            else:raise AssertionError('unsafe mutation survived '+name)
        print('PASS four native targeted cleanup mutations and two source topology rejections')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('font',type=Path);p.add_argument('--red',action='store_true');a=p.parse_args();main(a.font,a.red)
