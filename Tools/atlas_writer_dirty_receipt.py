"""GFX2c capture-only native receipt candidate, explicit IR2; no repair grant."""
from pathlib import Path
import re
from atlas_dos_revoke_compact import components as prior_components,build as prior_build
from atlas_dos_metadata import check_ne,clear,label,jump,move,branch_equal,replace_once
from atlas_instruction_image import sha
from build_atlas_os_overlay_candidate import partition,SELECTOR
from hackasm import strip_line
ROOT=Path(__file__).resolve().parents[1]
BASE='857489a432e60136100c9aa343aac6b8f13ae3440df7eaf4766514518b537047'
SLOTS=(3776,3792);BUFFERS=(3648,3712)
PENDING=3808;SERIAL=3809;SAVED=3810;BUSY=3811;KIND=3812
OWNER=3610;HIGH=3611;LAUNCH=3615

def revoke():return clear(*SLOTS,PENDING)

def capture_strip():
    s=(ROOT/'Software/os/graphics_dirty_strip.asm').read_text()
    # Read-only subset of the established strip: never allow restore or
    # paint, and remove all external write instructions, not just a guard.
    start=s.index('@12003\nD=M\n@DS_INVALID\nD;JLT');end=s.index('@12006\nD=M\n@DS_UNSAFE',start)
    s=s[:start]+check_ne(12003,0,'DS_INVALID')+s[end:]
    start=s.index('(DS_COUNT)\n');end=s.index('(DS_VALIDATED)\n',start)
    s=s[:start]+label('DS_COUNT')+s[end:]
    start=s.index('// Full restore needs no read.');end=s.index('(DS_ADVANCE)\n',start)
    s=s[:start]+'@12016\nA=M\nD=M\n@12018\nD=D&M\n@12013\nA=M\nM=D\n'+s[end:]
    s=replace_once(s,'@12032\nD=A\n@12013\nM=D\n',f'@12006\nD=M\n@DS_BUFFER_B\nD;JNE\n@{BUFFERS[0]}\nD=A\n@DS_BUFFER_READY\n0;JMP\n(DS_BUFFER_B)\n@{BUFFERS[1]}\nD=A\n(DS_BUFFER_READY)\n@12013\nM=D\n')
    s=replace_once(s,'@IRQ_CTRL\nD=M\n@DS_UNSAFE\nD;JNE\n','@IRQ_CTRL\nD=M\n@DS_IRQ_OK\nD;JEQ\n@IRQ_MASK\nD=M\n@4\nD=D-A\n@DS_UNSAFE\nD;JNE\n@IRQ_VECTOR2\nD=M\n@TIMER_ISR\nD=D-A\n@DS_UNSAFE\nD;JNE\n(DS_IRQ_OK)\n')
    s=replace_once(s,'@12010\nD=M\n@BANK_CTRL\nM=D\n@BANK_CTRL\nD=M\n@12010\nD=D-M\n','@16384\nD=A\n@12010\nD=D+M\n@BANK_CTRL\nM=D\n@BANK_CTRL\nD=M\n@16384\nD=D-A\n@12010\nD=D-M\n')
    # Source comments are from old fixture; remove to avoid implying ABI.
    s='\n'.join(l for l in s.splitlines() if not l.startswith('//'))+'\n'
    s=re.sub(r'(?m)^@(120[0-2][0-9]|1203[01])$',lambda m:'@'+str(3616+int(m[1])-12000),s)
    assert not re.search(r'(?m)^@120[0-9][0-9]$',s)
    return s

def context(fail,irq_ok):
    s=''
    for a,v in ((20,2),(155,13),(2785,1),(2805,2),(9905,2),(9909,0),(14460,0),(3000,1),(13747,0),(13744,0),(LAUNCH,0),(3614,0)):
        s+=check_ne(a,v,fail)
    for a in (2806,3001,13721,13722):
        s+=f'@{a}\nD=M\n@{fail}\nD;JLT\n@1\nD=D-A\n@{fail}\nD;JGT\n'
    s+=f'@{OWNER}\nD=M\n@{fail}\nD;JEQ\n'+branch_equal(OWNER,HIGH,fail)
    s+=f'@24709\nD=M\n@{fail}\nD;JGE\n@7\nD=D&A\n@4\nD=D-A\n@{fail}\nD;JNE\n@VGA_STATUS\nD=M\n@{fail}\nD;JNE\n@BLIT_BUSY\nD=M\n@{fail}\nD;JNE\n@IRQ_STATUS\nD=M\n@1\nD=D&A\n@{fail}\nD;JNE\n'
    s+=f'@IRQ_CTRL\nD=M\n@{irq_ok}\nD;JEQ\n@IRQ_MASK\nD=M\n@4\nD=D-A\n@{fail}\nD;JNE\n@IRQ_VECTOR2\nD=M\n@TIMER_ISR\nD=D-A\n@{fail}\nD;JNE\n' # local unique label added by caller
    return s

def capture_manager():
    # Keep common entry and all branch targets explicit.
    s=label('DC_PAGE_ENTRY')+check_ne(BUSY,1,'DC_FATAL')+check_ne(SELECTOR,4,'DC_FATAL')+f'@{KIND}\nD=M\nD=D-1\n@DC_CAPTURE\nD;JEQ\nD=D-1\n@DC_COMMIT\nD;JEQ\n'+jump('DC_FATAL')
    s+=label('DC_CAPTURE')+context('DC_SKIP','DC_CAPTURE_IRQ_SAFE')+label('DC_CAPTURE_IRQ_SAFE')+check_ne(PENDING,0,'DC_SKIP')+check_ne(13702,2,'DC_SKIP')+check_ne(13704,22,'DC_SKIP')
    s+=f'@13721\nD=M\n@13722\nD=D-M\n@DC_SKIP\nD;JEQ\n@{SERIAL}\nD=M+1\n@DC_SKIP\nD;JEQ\n'
    s+=move([13700,13701,13703,13721],[3616,3617,3618,3622])+clear(3619)+'@3620\nM=1\n@DC_CAPTURE_DONE\nD=A\n@3621\nM=D\n'+jump('DIRTY_STRIP')
    s+=label('DC_CAPTURE_DONE')+'@3620\nM=0\n@3623\nD=M\n@DC_CAPTURE_OK\nD;JEQ\n@4\nD=D-A\n@DC_FATAL\nD;JEQ\n'+jump('DC_SKIP')
    s+=label('DC_CAPTURE_OK')+f'@{SERIAL}\nM=M+1\n@13721\nD=M\n@DC_SAVE_B\nD;JNE\n'
    fields=(OWNER,2806,3001,3034,3035,3616,3617,3618)
    for t,slot in enumerate(SLOTS):
        if t:s+=label('DC_SAVE_B')
        s+=clear(slot)+move(fields,range(slot+1,slot+9))
        # Derive occupied word count (even x: h, odd x: 2h).
        s+=f'@3616\nD=M\n@1\nD=D&A\n@DC_COUNT_EVEN_{t}\nD;JEQ\n@3618\nD=M\nD=D+M\n@DC_COUNT_DONE_{t}\n0;JMP\n(DC_COUNT_EVEN_{t})\n@3618\nD=M\n(DC_COUNT_DONE_{t})\n@{slot+9}\nM=D\n'
        s+=move([3086,3090,3091,3095,SERIAL],range(slot+10,slot+15))+clear(slot+15)+f'@{t+1}\nD=A\n@{PENDING}\nM=D\n'+jump('DC_GATE_RETURN')
    s+=label('DC_COMMIT')+context('DC_SKIP','DC_COMMIT_IRQ_SAFE')+label('DC_COMMIT_IRQ_SAFE')+check_ne(13746,0,'DC_SKIP')+branch_equal(13721,13722,'DC_SKIP')
    s+=f'@13721\nD=M+1\n@{PENDING}\nD=D-M\n@DC_SKIP\nD;JNE\n@13721\nD=M\n@DC_PUBLISH_B\nD;JNE\n'
    for t,slot in enumerate(SLOTS):
        if t:s+=label('DC_PUBLISH_B')
        s+=check_ne(slot,0,'DC_SKIP')
        for a,b in zip(fields,range(slot+1,slot+9)):s+=branch_equal(a,b,'DC_SKIP')
        for a,b in zip((3086,3090,3091,3095),range(slot+10,slot+14)):s+=branch_equal(a,b,'DC_SKIP')
        s+=f'@3616\nD=M\n@1\nD=D&A\n@DC_COMMIT_COUNT_EVEN_{t}\nD;JEQ\n@3618\nD=M\nD=D+M\n@DC_COMMIT_COUNT_DONE_{t}\n0;JMP\n(DC_COMMIT_COUNT_EVEN_{t})\n@3618\nD=M\n(DC_COMMIT_COUNT_DONE_{t})\n@{slot+9}\nD=D-M\n@DC_SKIP\nD;JNE\n'
        s+=branch_equal(SERIAL,slot+14,'DC_SKIP')+f'@{SERIAL}\nD=M\n@DC_SKIP\nD;JEQ\n'+f'@{t+3}\nD=A\n@{PENDING}\nM=D\n'+jump('DC_GATE_RETURN')
    s+=label('DC_SKIP')+revoke()+jump('DC_GATE_RETURN')+capture_strip()
    return s

def common_gate():
    s=label('DC_CALL_CAPTURE')+'@1\nD=A\n'+jump('DC_GATE_ENTER')+label('DC_CALL_COMMIT')+'@2\nD=A\n'+label('DC_GATE_ENTER')+f'@{KIND}\nM=D\n'
    for a in (BUSY,3526,3562,3598,3601,3614):s+=check_ne(a,0,'DC_FATAL')
    s+='@IRQ_STATUS\nD=M\n@1\nD=D&A\n@DC_FATAL\nD;JNE\n@IRQ_CTRL\nD=M\n@DC_GATE_IRQ_SAFE\nD;JEQ\n@IRQ_MASK\nD=M\n@4\nD=D-A\n@DC_FATAL\nD;JNE\n@IRQ_VECTOR2\nD=M\n@TIMER_ISR\nD=D-A\n@DC_FATAL\nD;JNE\n(DC_GATE_IRQ_SAFE)\n'
    s+=f'@{SELECTOR}\nD=M\n@DC_FATAL\nD;JLT\n@4\nD=D-A\n@DC_FATAL\nD;JGE\n@{SELECTOR}\nD=M\n@{SAVED}\nM=D\n@{BUSY}\nM=1\n'+jump('DC_PAGE_ENTRY')
    s+=label('DC_GATE_RETURN')+check_ne(BUSY,1,'DC_FATAL')+check_ne(SELECTOR,4,'DC_FATAL')+f'@{SAVED}\nD=M\n@DC_FATAL\nD;JLT\n@4\nD=D-A\n@DC_FATAL\nD;JGE\n@{SAVED}\nD=M\n@{SELECTOR}\n(DC_RETURN_WRITE)\nM=D\nD=M\n@{SAVED}\nD=D-M\n@DC_FATAL\nD;JNE\n'+clear(BUSY,SAVED)
    s+=f'@{KIND}\nD=M\n@{KIND}\nM=0\nD=D-1\n@DC_RESUME_CAPTURE\nD;JEQ\nD=D-1\n@DC_PUBLISH_COMMON\nD;JEQ\n'+jump('DC_FATAL')
    # Status is not visible until both selector restorations succeeded.
    # Only the checked bank4 commit can turn 1/2 into prepared 3/4.
    s+=label('DC_PUBLISH_COMMON')+f'@{PENDING}\nD=M\n@SHELL_APP_GUI_OK\nD;JEQ\n@3\nD=D-A\n@DC_READY_A\nD;JEQ\nD=D-1\n@DC_FATAL\nD;JNE\n'+clear(PENDING)+f'@{SLOTS[1]}\n(DC_PUBLISH_1)\nM=1\n'+jump('SHELL_APP_GUI_OK')+label('DC_READY_A')+clear(PENDING)+f'@{SLOTS[0]}\n(DC_PUBLISH_0)\nM=1\n'+jump('SHELL_APP_GUI_OK')
    s+=label('DC_RESUME_CAPTURE')+'@22\nD=A\n@13704\nM=D\n'+jump('AG_FILL')+label('DC_FATAL')+revoke()+jump('SHELL_APP_QUARANTINE')
    return s

def build(source,*,phase_isolation=False):
    if type(phase_isolation) is not bool:raise ValueError("explicit phase isolation must be boolean")
    old,*_=prior_build(source)
    if sha(old)!=BASE:raise ValueError('unreviewed phase-local predecessor')
    h,c,p,m=prior_components(source)
    # The only direct numeric references in 3616..3839 are proven
    # constants, not memory access. Actual indirect uses are phase-tested.
    hits=[]
    for text in (h,c,p,m):
        tokens=[strip_line(x) for x in text.splitlines() if strip_line(x)]
        for i,t in enumerate(tokens):
            if t.startswith('@') and t[1:].isdigit() and 3616<=int(t[1:])<=3839:hits.append((t,tokens[i+1]))
    if hits!=[('@3712','D=A')]+[('@3628','D=D-A')]*5:raise ValueError('phase-local direct source collision: '+str(hits))
    for k in ('GFX_NATIVE_INIT','SHELL_APP_BEGIN','ATX3_FONT_LOAD','SHELL_APP_TEXT_SELECT','SHELL_APP_EXIT_SELECT','SHELL_APP_QUARANTINE','GFX_NATIVE_EXECUTE','GFX_DESKTOP_DRAW','SETUP_LOAD','FAIL','SHELL_APP_RESTORE','SHELL_APP_ERROR','FS_HEADER_BEGIN','SHELL_BASIC','WRITER_FONT_POLL'):
        a=label(k);h=replace_once(h,a,a+revoke())
    h=replace_once(h,label('DOS1D_COLD_DONE'),revoke()+clear(SERIAL,SAVED,BUSY,KIND)+label('DOS1D_COLD_DONE'))
    h=replace_once(h,label('SHELL_APP_BEGIN')+revoke(),label('SHELL_APP_BEGIN')+revoke()+clear(SERIAL,SAVED,BUSY,KIND))
    # A full draw invalidates only its chosen target and any pending capture,
    # before the first clear. The other published underlay stays unconsumed.
    h=replace_once(h,label('AG_CLEAR'),label('AG_CLEAR')+clear(PENDING)+f'@13721\nD=M\n@DC_CLEAR_B\nD;JNE\n@{SLOTS[0]}\nM=0\n@DC_CLEAR_DONE\n0;JMP\n(DC_CLEAR_B)\n@{SLOTS[1]}\nM=0\n(DC_CLEAR_DONE)\n')
    h=replace_once(h,'@AG_CARET_DRAWN\nD=A\n@3066\nM=D\n@AG_FILL\n0;JMP\n', '@AG_CARET_DRAWN\nD=A\n@3066\nM=D\n@9905\nD=M\n@2\nD=D-A\n@AG_FILL\nD;JNE\n@13722\nD=M\n@2\nD=D-A\n@AG_FILL\nD;JEQ\n'+jump('DC_CALL_CAPTURE'))
    h=replace_once(h,label('SHELL_APP_GUI_DRAWN')+'@3041\nD=M\n@SHELL_APP_GUI_PRESENT\nD;JEQ\n',label('SHELL_APP_GUI_DRAWN')+'@3041\nD=M\n@SHELL_APP_GUI_PRESENT\nD;JEQ\n'+revoke())
    h=replace_once(h,label('SHELL_APP_GUI_PRESENTED')+'@13746\nD=M\n@SHELL_APP_GUI_OK\nD;JEQ\n',label('SHELL_APP_GUI_PRESENTED')+'@13746\nD=M\n@DC_PRESENT_OK\nD;JEQ\n'+revoke())
    h=replace_once(h,label('SHELL_APP_GUI_OK'),label('DC_PRESENT_OK')+f'@{PENDING}\nD=M\n@SHELL_APP_GUI_OK\nD;JEQ\n'+jump('DC_CALL_COMMIT')+label('SHELL_APP_GUI_OK'))
    # Crucially GFX_REUSE direct path jumps to SHELL_APP_GUI_OK, not commit.
    reserved=[label(f'GFX2C_RESERVED_{i}')+jump('FAIL') for i in (5,6,7)]
    c+=common_gate()
    if phase_isolation:
        # Explicit combined test-only profile. Keep previous pinned IR2
        # bytes by default. Contiguous same-trap zero checks can use OR
        # because OR equals zero iff every input is zero; D is zero on
        # the same success path, and the same fatal branch is retained.
        from atlas_basic_dos_phase import protect_components
        h,c,p,m=protect_components(h,c,p,m,graphics=True)
        for target,addresses,trap in (('c',(3811,3526,3562,3598,3601,3614),'DC_FATAL'),('c',(3598,3526,3562),'GFX_REUSE_ROM_FATAL'),('h',(3601,3526,3562,3598),'CURSOR_OVERLAY_TRAP')):
            body=c if target=='c' else h
            original=''.join(check_ne(a,0,trap) for a in addresses)
            compact=f'@{addresses[0]}\nD=M\n'+''.join(f'@{a}\nD=D|M\n' for a in addresses[1:])+f'@{trap}\nD;JNE\n'
            body=replace_once(body,original,compact)
            if target=='c':c=body
            else:h=body
        # Exact two-word savings per constant comparison. No memory write
        # and identical D/branch/A destination; only applied to the
        # common extra native gate routines, not arbitrary guest source.
        pattern=r'(?m)^@([^\n]+)\nD=M\n@([01])\nD=D-A\n(@[^\n]+\nD;JNE\n)'
        c,n=re.subn(pattern,lambda q:'@'+q[1]+'\nD=M'+('-1' if q[2]=='1' else '')+'\n'+q[3],c)
        if n<5:raise ValueError('verified cold comparison compaction drift')
    return partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=p,extra_monitor=m,profile=8,extra_pages=[capture_manager(),*reserved])
