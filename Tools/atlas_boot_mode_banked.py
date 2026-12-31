"""ROMBANK9k: relocate only three cold BOOTMODE1 routines to IR2 page6."""
from atlas_dos_metadata import check_ne,clear,label,jump,replace_once
from atlas_modal_alert_link import put,nonzero,require_range
from atlas_dos_snapshot_integration import SAVE_D,SAVE_PAGE,EVENT,GATE_BUSY,event_test
from build_atlas_os_overlay_candidate import SELECTOR

TRAP='BOOT_CONF_FATAL'
BUSY=5
IDLE=(27,33,43,146,3254,3277,3527,3562,3598,3610,3832,9905,9926,13744,13747,14104,14460,14462)
SCRATCH=(SAVE_D,SAVE_PAGE,EVENT,GATE_BUSY)
ENTRY=('BEGIN','PARSE','NOTICE')
CONT=('SHELL_FILE_COMMAND','BOOT_CONF_NEXT','SHELL_START_OUTPUT')


def phase(kind):
    if kind=='BEGIN':
        return check_ne(189,1,TRAP)+check_ne(14461,5,TRAP)
    if kind=='PARSE':
        return check_ne(14461,7,TRAP)+check_ne(44,12,TRAP)
    return check_ne(14461,8,TRAP)+check_ne(14109,0,TRAP)+(
        '@14105\nD=M\n@1\nD=D-A\n@BOOT_BANK_NOTICE_PHASE_OK\nD;JEQ\n'
        'D=D-1\n@BOOT_CONF_FATAL\nD;JNE\n(BOOT_BANK_NOTICE_PHASE_OK)\n')


def dispatch(suffix):
    return ''.join(event_test(i,'BOOT_BANK_'+n+suffix) for i,n in enumerate(ENTRY,1))+jump(TRAP)


def transform(h,c,page):
    a=c.index(label('BOOT_CONF_BEGIN'));b=c.index(label('BOOT_CONF_PARSE'),a)
    q=c.index(label('BOOT_MOUNT_OUTPUT'),b)
    n=c.index(label('BOOT_CONF_NOTICE'),q);z=c.index(label(TRAP),n)
    begin=c[a:b];parse=c[b:q];notice=c[n:z]
    assert begin.endswith(jump('SHELL_FILE_COMMAND'))
    assert parse.endswith(jump('BOOT_CONF_NEXT'))
    assert notice.endswith(jump('SHELL_START_OUTPUT'))
    assert c[z:]==label(TRAP)+jump(TRAP)
    # Pin all three extracted blocks to the old, verified entry/tail
    # semantics. Parser's invalid target is duplicated to stay bank-local;
    # common invalid output path remains exactly as before.
    begin=replace_once(begin,label('BOOT_CONF_BEGIN'),label('BOOT_BANK_BEGIN_BODY'))
    begin=replace_once(begin,jump('SHELL_FILE_COMMAND'),jump('BOOT_BANK_RETURN'))
    parse=replace_once(parse,label('BOOT_CONF_PARSE'),label('BOOT_BANK_PARSE_BODY'))
    parse=parse.replace('@BOOT_CONF_INVALID\n','@BOOT_BANK_INVALID\n').replace(jump('BOOT_CONF_NEXT'),jump('BOOT_BANK_RETURN'))
    parse+=label('BOOT_BANK_INVALID')+clear(14109)+put(14105,1)+jump('BOOT_BANK_RETURN')
    notice=replace_once(notice,label('BOOT_CONF_NOTICE'),label('BOOT_BANK_NOTICE_BODY'))
    notice=notice.replace(jump('SHELL_START_OUTPUT'),jump('BOOT_BANK_RETURN'))
    # Original common dispatch targets remain stable symbols.
    stubs=''
    for i,kind in enumerate(ENTRY,1):
        stubs+=label('BOOT_CONF_'+kind)+phase(kind)+nonzero(SCRATCH,TRAP)+put(EVENT,i)+jump('BOOT_BANK_ENTER')
    c=c[:a]+stubs+c[q:n]+c[z:]
    # A nonzero event here is a private request, not ownership. Guard
    # every shared resource before acquiring BUSY and writing selector.
    c+=label('BOOT_BANK_ENTER')+nonzero(IDLE,TRAP)+check_ne('BLIT_BUSY',0,TRAP)+require_range(SELECTOR,3,TRAP)
    c+='@IRQ_STATUS\nD=M\n@1\nD=D&A\n@BOOT_CONF_FATAL\nD;JNE\n@IRQ_CTRL\nD=M\n@BOOT_BANK_IRQ_SAFE\nD;JEQ\n@IRQ_MASK\nD=M\n@4\nD=D-A\n@BOOT_CONF_FATAL\nD;JNE\n@IRQ_VECTOR2\nD=M\n@TIMER_ISR\nD=D-A\n@BOOT_CONF_FATAL\nD;JNE\n(BOOT_BANK_IRQ_SAFE)\n'
    c+=f'@{SELECTOR}\nD=M\n@{SAVE_PAGE}\nM=D\n'+put(GATE_BUSY,BUSY)+jump('BOOT_BANK_PAGE')
    c+=label('BOOT_BANK_RETURN')+check_ne(GATE_BUSY,BUSY,TRAP)+check_ne(SELECTOR,6,TRAP)+require_range(SAVE_PAGE,3,TRAP)+require_range(EVENT,3,TRAP)
    c+=f'@{EVENT}\nD=M\n@{TRAP}\nD;JEQ\n@{SAVE_PAGE}\nD=M\n@{SELECTOR}\n'+label('BOOT_BANK_RETURN_WRITE')+f'M=D\nD=M\n@{SAVE_PAGE}\nD=D-M\n@{TRAP}\nD;JNE\n'
    c+=clear(SAVE_PAGE,GATE_BUSY)+f'@{EVENT}\nD=M\nM=0\n@1\nD=D-A\n@{CONT[0]}\nD;JEQ\nD=D-1\n@{CONT[1]}\nD;JEQ\n'+jump(CONT[2])
    page+=label('BOOT_BANK_PAGE')+check_ne(GATE_BUSY,BUSY,TRAP)+check_ne(SELECTOR,6,TRAP)+require_range(SAVE_PAGE,3,TRAP)+nonzero(IDLE+(SAVE_D,),TRAP)+dispatch('_PHASE')
    # Revalidate entry phase after page selection; the notice labels in
    # phase checks need a unique label in the second copy.
    for kind in ENTRY:
        page+=label('BOOT_BANK_'+kind+'_PHASE')+phase(kind).replace('BOOT_BANK_NOTICE_PHASE_OK','BOOT_BANK_NOTICE_PAGE_PHASE_OK')+jump('BOOT_BANK_'+kind+'_BODY')
    page+=begin+parse+notice
    return h,c,page
