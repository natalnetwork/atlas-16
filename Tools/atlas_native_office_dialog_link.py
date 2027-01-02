"""Opt-in cold GUI chooser renderer. No physical port or file grant.

The exact prior page-pin remains a separate profile. A protected test
fixture owns token16/event32 and the checked 104-word catalog page;
actual HPS-to-native transfer/admission is not implemented here.
"""
import hashlib
from pathlib import Path
from atlas_native_office_intent_link import build as prior_build
from atlas_dos_metadata import check_ne,branch_equal,label,jump,clear
from atlas_modal_alert_link import put as wide_put,nonzero
ROOT=Path(__file__).resolve().parents[1]
BASE='5d4f43533571063baef3b45b6866a1e6665c46300f7a21be6f9314ae8ad6a09b'
TRAP='ADP_GUI_TRAP'
def put(a,v):
    return f'@{a}\nM={v}\n' if v in (0,1) else wide_put(a,v)
def call(target,ret,word):
    return f'@{ret}\nD=A\n@{word}\nM=D\n'+jump(target)+label(ret)
def copy(a,b):
    return f'@{a}\nD=M\n@{b}\nM=D\n'
def rect(x,y,w,h,color,ret):
    return ''.join(put(a,v) for a,v in zip(range(13700,13705),(x,y,w,h,color)))+call('AG_FILL',ret,3066)
def print_line(x,top,start,length,ret):
    s=put(3070,x)+f'@{top}\nD=A\n@3034\nD=D+M\n@3071\nM=D\n'+put(3072,start)+put(3073,length)
    return s+call('AG_TEXT',ret,3079)
def literal(s):
    return ''.join(f'@{ord(ch)}\nD=A\n'+''.join(f'@{3051+i}\nM=D\n' for i,c in enumerate(s) if c==ch) for ch in dict.fromkeys(s))
def gui():
    # Permit only the cold protected, separately staged GUI page. The
    # selector is already 0; no ordinary F6 path or common gate is modified.
    s=label('ADP_GUI_ENTRY')+call('ADP_GUI_CONTEXT','ADP_GUI_CONTEXT_OK',3731)
    s+=call('ADP_VALIDATE','ADP_GUI_VALIDATED',3731)+check_ne(3724,1,'ADP_GUI_DENIED')+clear(3726,3728)
    s+=label('ADP_GUI_DRAW')+call('ADP_GUI_CONTEXT','ADP_GUI_DRAW_OK',3731)
    s+=f'@13722\nD=M\n@{TRAP}\nD;JLT\n@1\nD=A-D\n@{TRAP}\nD;JLT\n@13721\nM=D\n'
    s+=copy('BANK_CTRL',3042)+clear(3078)
    s+=rect(0,0,854,480,219,'ADP_GUI_PAPER')+rect(180,64,494,352,182,'ADP_GUI_PANEL')
    s+=rect(200,120,454,236,255,'ADP_GUI_LIST')
    s+=f'@3624\nD=M\n@ADP_GUI_SAVE_TITLE\nD;JNE\n'+literal('OPEN')+jump('ADP_GUI_TITLE')
    s+=label('ADP_GUI_SAVE_TITLE')+literal('SAVE')+label('ADP_GUI_TITLE')+print_line(204,82,3051,4,'ADP_GUI_TITLE_DONE')
    s+=literal('Enter/Esc')+print_line(204,374,3051,9,'ADP_GUI_FOOTER')
    s+=put(3725,3652)+put(3729,138)+clear(3730)
    s+=label('ADP_GUI_ROW')+f'@3730\nD=M\n@3628\nD=D-M\n@ADP_GUI_PRESENT\nD;JGE\n@3730\nD=M\n@3726\nD=D-M\n@ADP_GUI_ROW_TEXT\nD;JNE\n'
    s+=put(13700,204)+f'@3729\nD=M\n@4\nD=D-A\n@13701\nM=D\n'+put(13702,446)+put(13703,32)+put(13704,182)+call('AG_FILL','ADP_GUI_SELECTED',3066)
    s+=label('ADP_GUI_ROW_TEXT')+clear(3727)+label('ADP_GUI_LEN')+f'@3725\nD=M\n@3727\nA=D+M\nD=M\n@ADP_GUI_LEN_OK\nD;JEQ\n@3727\nM=M+1\n'+jump('ADP_GUI_LEN')
    s+=label('ADP_GUI_LEN_OK')+put(3070,220)+f'@3729\nD=M\n@3034\nD=D+M\n@3071\nM=D\n'+copy(3725,3072)+copy(3727,3073)+call('AG_TEXT','ADP_GUI_ROW_DRAWN',3079)
    s+=f'@17\nD=A\n@3725\nM=D+M\n@50\nD=A\n@3729\nM=D+M\n@3730\nM=M+1\n'+jump('ADP_GUI_ROW')
    s+=label('ADP_GUI_PRESENT')+put(13744,1)+call('GFX_NATIVE_PRESENT','ADP_GUI_PRESENTED',13745)+check_ne(13746,0,TRAP)
    # The modal consumes only its own key sample. No RAM24/25/156 writes
    # occur while visible, preserving the original independent notice.
    s+=label('ADP_GUI_POLL')+call('ADP_GUI_CONTEXT','ADP_GUI_POLL_OK',3731)
    s+=f'@KBD\nD=M\n@3727\nM=D\n@ADP_GUI_UP_RELEASE\nD;JEQ\n@3728\nD=M\n@ADP_GUI_POLL\nD;JEQ\n@3728\nM=0\n@3727\nD=M\n@140\nD=D-A\n@ADP_GUI_CANCEL\nD;JEQ\n@12\nD=D+A\n@ADP_GUI_ENTER\nD;JEQ\n@3\nD=D-A\n@ADP_GUI_UP\nD;JEQ\n@2\nD=D-A\n@ADP_GUI_POLL\nD;JNE\n'
    s+=f'@3726\nD=M+1\n@3628\nD=D-M\n@ADP_GUI_POLL\nD;JGE\n@3726\nM=M+1\n'+jump('ADP_GUI_DRAW')
    s+=label('ADP_GUI_UP')+f'@3726\nD=M\n@ADP_GUI_POLL\nD;JEQ\n@3726\nM=M-1\n'+jump('ADP_GUI_DRAW')
    s+=label('ADP_GUI_UP_RELEASE')+'@3728\nM=1\n'+jump('ADP_GUI_POLL')
    s+=label('ADP_GUI_ENTER')+'@3628\nD=M\n@ADP_GUI_POLL\nD;JEQ\n'+label('ADP_GUI_CHOICE')+jump('ADP_GUI_CLOSE')
    s+=label('ADP_GUI_CANCEL')+jump('ADP_GUI_CLOSE')
    s+=label('ADP_GUI_CLOSE')+call('ADP_GUI_CONTEXT','ADP_GUI_CLOSE_CONTEXT',3731)+'@KBD\nD=M\n@ADP_GUI_CLOSE\nD;JNE\n'+put(155,13)+jump('ADP_GUI_SCRUB')
    s+=label('ADP_GUI_DENIED')+jump('ADP_GUI_SCRUB')
    s+=label('ADP_GUI_SCRUB')+f'@3616\nD=A\n@3731\nM=D\n(ADP_GUI_CLEAR)\n@3731\nA=M\nM=0\nD=M\n@ADP_GUI_TRAP\nD;JNE\n@3731\nMD=M+1\n@3731\nD=D-A\n@ADP_GUI_CLEAR\nD;JLT\n@3731\nM=0\n'
    s+=clear(3525,3526)+jump('KEY_POLL')
    s+=label('ADP_GUI_CONTEXT')+check_ne(3526,16,TRAP)+check_ne(3525,32,TRAP)+check_ne(25760,0,TRAP)
    s+=check_ne(20,2,TRAP)+check_ne(155,14,TRAP)+check_ne(2804,1,TRAP)+check_ne(2785,1,TRAP)+check_ne(2805,2,TRAP)+check_ne(3000,1,TRAP)
    s+=branch_equal(3610,3620,TRAP)+branch_equal(3610,3611,TRAP)+branch_equal(2806,3623,TRAP)
    s+=nonzero([3523,3524,3527,3528,3529,3545,3548,3547,3531,3562,3577,3614,3615,9926,14104,13744,13747],TRAP)
    s+='@3731\nA=M\n0;JMP\n'+label(TRAP)+clear(13744)+put(13747,1)+label('ADP_GUI_STOP')+jump('ADP_GUI_STOP')
    # Compact literal zero/one comparisons without weakening any guard.
    for addr,v in ((25760,0),(2804,1),(2785,1),(3000,1)):
        before=check_ne(addr,v,TRAP)
        after=f'@{addr}\nD=M{("-1" if v else "")}\n@{TRAP}\nD;JNE\n'
        assert s.count(before)==1
        s=s.replace(before,after,1)
    return s
def build(font):
    import atlas_dos_native_check as n
    original=n.partition;captured=[]
    def cap(h,**o):
        result=original(h,**o)
        if 'OFFICE_INTENT_KEY' in o.get('extra_common',''):captured.append((h,o,result))
        return result
    n.partition=cap
    try:_,base=prior_build(font)
    finally:n.partition=original
    assert len(captured)==1 and captured[0][2][0]==base[0] and hashlib.sha256(base[0]).hexdigest()==BASE
    h,o,_=captured[0];h+='\n'+(ROOT/'Software/os/atlas_office_dialog_page.asm').read_text()+'\n'+gui()
    return base,original(h,**o)
