"""Opt-in cold OPEN gate, full ROM candidate, no normal UI or physical entry."""
import re,hashlib
from pathlib import Path
from atlas_native_office_open_wire import source
from atlas_native_office_shared_sender import SHAPES
from atlas_native_office_link import build as prior_build,context as old_context,PERSIST,OLD_TRANSIENT
from atlas_native_document_lease import VLO,VHI,VOWNER
from atlas_dos_metadata import check_ne,branch_equal,label,jump,clear,move
from atlas_modal_alert_link import require_range,nonzero,put
from atlas_dos_snapshot_integration import GATE_BUSY,EVENT,SAVE_D,SAVE_PAGE
from atlas_dos_owner import ACTIVE
from build_atlas_os_overlay_candidate import SELECTOR
PAGE,BUSY,EV=2,15,31
TRAP='OPEN_LINK_TRAP'
def body_map():
    s=source();s=s[s.index('(OFFICE_IMPORT)'):]
    # Enter existing common event engine after the normal event-admission
    # prefix. Direct typed import-only path never changes ordinary event cycles.
    s=s.replace('@ATX3_EVENT\n0;JMP\n','@OPN_NATIVE_IMPORT\n0;JMP\n')
    # Normal renderer may select page0; its indirect return must land
    # in common ROM before a linker-generated jump restores page2.
    s=s.replace('@IMPORT_DONE\nD=A\n@2800','@OPEN_IMPORT_COMMON_RETURN\nD=A\n@2800')
    s+=label('OPN_NATIVE_IMPORT')+check_ne(GATE_BUSY,BUSY,TRAP)+check_ne(EVENT,EV,TRAP)+check_ne(SELECTOR,PAGE,TRAP)+check_ne(3808,3,TRAP)+check_ne(3786,2,TRAP)+clear(2804)+'@BANK_CTRL\nD=M\n@2914\nM=D\n'
    s+=check_ne(2801,3,TRAP)+branch_equal(2802,2805,TRAP)+'@2802\nD=M\n@14757\nD=D&M\n@A3E_MODE\nD;JEQ\n'+jump('IMPORT_COPY_SETUP')
    used={int(x[1:]) for x in s.splitlines() if x.startswith('@') and x[1:].isdigit() and 3732<=int(x[1:])<3852}
    old=sorted(set(PERSIST)&used|{x for x in used if x>=3830});holes=sorted(set(range(3732,3830))-used-set(PERSIST))
    assert len(holes)>=len(old)
    m=dict(zip(old,holes));a=lambda n:m.get(n,n)
    lines=s.splitlines()
    for i,x in enumerate(lines[:-1]):
        if x.startswith('@') and x[1:].isdigit() and int(x[1:]) in m:assert 'M' in lines[i+1],(x,lines[i+1])
    s=re.sub(r'(?m)^@(\d+)$',lambda x:'@'+str(a(int(x[1]))),s)
    s=s.replace('(OPN_SUCCESS)\n@OPN_SUCCESS\n0;JMP\n','(OPN_SUCCESS)\n'+jump('OPEN_LINK_FINISH'))
    return s,m,tuple(sorted(map(a,used)))
BODY,MAPPING,SCRATCH=body_map()
def addr(n):return MAPPING.get(n,n)
def token():
    return check_ne(GATE_BUSY,BUSY,TRAP)+check_ne(EVENT,EV,TRAP)+check_ne(SELECTOR,PAGE,TRAP)+require_range(SAVE_PAGE,7,TRAP)+f'@{SAVE_D}\nD=M\n@{SAVE_PAGE}\nD=D+M\nD=D+1\n@{TRAP}\nD;JNE\n'
def context(tag):return old_context('OPEN_'+tag).replace('OFFICE_LINK_TRAP',TRAP)
def common():
    s=label('OPEN_LINK_ENTRY')+nonzero([GATE_BUSY,EVENT,SAVE_D,SAVE_PAGE,*OLD_TRANSIENT,*SCRATCH],TRAP)+require_range(SELECTOR,7,TRAP)
    s+=move([SELECTOR],[SAVE_PAGE])+f'@{SAVE_PAGE}\nD=M\nD=!D\n@{SAVE_D}\nM=D\n'+put(GATE_BUSY,BUSY)+put(EVENT,EV)+jump('OPEN_LINK_PAGE')
    # Successful typed import has already changed paired bank. All scratch
    # is cleared after checking, then original selector is restored.
    s+=label('OPEN_IMPORT_COMMON_RETURN')+check_ne(GATE_BUSY,BUSY,TRAP)+check_ne(EVENT,EV,TRAP)+check_ne(addr(3786),2,TRAP)+jump('IMPORT_DONE')
    s+=label('OPEN_LINK_EXIT')+f'@{addr(3809)}\nM=D\n'+token()+require_range(addr(3809),1,TRAP)
    s+=f'@{SAVE_PAGE}\nD=M\n@{SELECTOR}\nM=D\nD=M\n@{SAVE_PAGE}\nD=D-M\n@{TRAP}\nD;JNE\n'
    s+=clear(GATE_BUSY,EVENT,SAVE_D,SAVE_PAGE)+f'@{addr(3809)}\nD=M\nM=0\n@OPEN_LINK_DELIVERED\nD;JEQ\n'+put(155,13)+'D=1\n'+label('OPEN_LINK_DELIVERED')+jump('KEY_POLL')+label(TRAP)+jump(TRAP)
    return s
def page():
    s=label('OPEN_LINK_PAGE')+token()+context('ENTRY')
    for p,n,sz,instr in SHAPES:s+=f'@14760\nD=M\n@{sz-64}\nD=D-A\n@OPEN_LINK_SHAPE_{p}\nD;JEQ\n'
    s+=jump('OPEN_LINK_DENIED')
    for p,n,sz,instr in SHAPES:
        s+=label(f'OPEN_LINK_SHAPE_{p}')+check_ne(14756,instr,'OPEN_LINK_DENIED')+clear(*SCRATCH)+put(addr(3782),p)+jump('OPEN_LINK_COUNTER')
    s+=label('OPEN_LINK_COUNTER')+check_ne(VHI,0,TRAP)+f'@{VOWNER}\nD=M\n@OPEN_LINK_OLD_OWNER\nD;JNE\n'+check_ne(VLO,0,TRAP)+move([ACTIVE],[VOWNER])+jump('OPEN_LINK_INC')
    s+=label('OPEN_LINK_OLD_OWNER')+branch_equal(VOWNER,ACTIVE,TRAP)+label('OPEN_LINK_INC')+f'@{VLO}\nD=M\n@{TRAP}\nD;JLT\n@32767\nD=D-A\n@{TRAP}\nD;JEQ\n@{VLO}\nMD=M+1\n@{addr(3800)}\nM=D\n@{addr(3802)}\nM=D\n@{addr(3803)}\nM=D\n'+jump('OPN_ENTRY')
    s+=BODY
    s+=label('OPEN_LINK_FINISH')+token()+context('RETURN')+branch_equal(VOWNER,ACTIVE,TRAP)+check_ne(addr(3809),1,TRAP)+check_ne(addr(3808),4,TRAP)+nonzero([addr(3786),addr(3787)],TRAP)+clear(*SCRATCH)+'D=1\n'+jump('OPEN_LINK_EXIT')
    s+=label('OPEN_LINK_DENIED')+'D=0\n'+jump('OPEN_LINK_EXIT')
    return s
def build(font):
    import atlas_dos_native_check as n
    original=n.partition;captured=[]
    def cap(h,**o):
        result=original(h,**o)
        if 'OFFICE_GATE_ENTRY' in o.get('extra_common',''):captured.append((h,o,result))
        return result
    n.partition=cap
    try: _,base=prior_build(font)
    finally:n.partition=original
    assert len(captured)==1 and captured[0][2][0]==base[0]
    assert hashlib.sha256(base[0]).hexdigest()=="abb0e864761b57bd3c5ab82f65b7416ada54a15fe7b7846153810e1a31f206e3"
    h,o,_=captured[0];o=o.copy();o['extra_common']+=common();o['extra_monitor']+=page()
    new=original(h,**o);return base,new
if __name__=='__main__':
    font=Path('../toolchain/freefont-pinned/pkg/usr/share/fonts/truetype/freefont/FreeSans.ttf')
    base,new=build(font)
    print(new[3],new[1]['image_sha256'])
    print({k:new[2][k] for k in ('OPEN_LINK_ENTRY','OPN_ENTRY','OPN_SUCCESS','OPEN_LINK_DELIVERED','OPN_NATIVE_IMPORT','IMPORT_COPY_SETUP','A3E_READY','IMPORT_DONE')})
