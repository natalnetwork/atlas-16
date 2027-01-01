"""Generate bounded read-only native Writer view extractor from pinned UI."""
from atlas_native_writer_identity import expected_image
from atlas_app import AppMachine,GUI
BASE=12412;END=12495
STATIC_PREFIX=39;STATIC_SUFFIX=37
MAX_TEXT=55
def frame_words(text,caret=None):
    """Actual VM record ordering, independently reconstructed from app model."""
    f=AppMachine(expected_image(),GUI,editor_services=True,editor_open=True).frame
    assert len(f.labels)==3 and len(f.buttons)==5 and f.viewport==(31,62,792,382)
    records=[];payload=[]
    def label(l):
        records.append((36,l.x,l.y,1,1,0,len(payload),len(l.text)));payload.extend(map(ord,l.text))
    def button(b):
        records.append((38,b.x,b.y,b.w,b.h,b.action,len(payload),len(b.text)));payload.extend(map(ord,b.text))
    label(f.labels[0]);button(f.buttons[0]);button(f.buttons[1]);label(f.labels[1])
    for b in f.buttons[2:]:button(b)
    assert len(payload)==STATIC_PREFIX
    records.append((37,*f.viewport,len(text) if caret is None else caret,len(payload),len(text)));payload.extend(map(ord,text));label(f.labels[2])
    assert len(records)==9 and len(payload)==STATIC_PREFIX+len(text)+STATIC_SUFFIX
    words=[9,len(payload),1,2,*[v for rec in records for v in rec]]
    words += [0xdead]*(260-len(words));words+=payload;words += [0xdead]*(4096-len(words))
    return words
def source():
    f=frame_words('');parts=['''// Isolated test ABI: return12412, expected frame-slot12413,
// owner12414, acknowledged front12415; status12416, text length12417,
// zero-padded 56 text words12418..12473. Scratch12474..12495 cleared.
// No external data writes, no bank222 allocation, no surface authority.
(WR_FRAME_EXTRACT)
@2
D=A
@12416
M=D
@WFR_BEGIN
D=A
@12484
M=D
@WFR_CLEAR_OUTPUT
0;JMP
(WFR_BEGIN)
@12476
M=0
@12413
D=M
@WFR_FAIL
D;JLT
@1
D=D-A
@WFR_FAIL
D;JGT
@12413
D=M
@2806
D=D-M
@WFR_FAIL
D;JNE
@12414
D=M
@WFR_FAIL
D;JEQ
@3610
D=D-M
@WFR_FAIL
D;JNE
@12414
D=M
@3611
D=D-M
@WFR_FAIL
D;JNE
@12415
D=M
@WFR_FAIL
D;JLT
@1
D=D-A
@WFR_FAIL
D;JGT
@12415
D=M
@13722
D=D-M
@WFR_FAIL
D;JNE
''']
    def check(a,v,bad):
        # Literal comparison; special zero and one avoid a separate constant.
        if v==0:return f'@{a}\nD=M\n@{bad}\nD;JNE\n'
        if v==1:return f'@{a}\nD=M-1\n@{bad}\nD;JNE\n'
        return f'@{a}\nD=M\n@{v}\nD=D-A\n@{bad}\nD;JNE\n'
    for a,v in ((20,2),(155,13),(2785,1),(2805,2),(9905,2),(14109,2),(13746,0),(13744,0),(13747,0)):
        parts.append(check(a,v,'WFR_FAIL'))
    parts.append('''// Timer-only IRQ may stay enabled; the exact common TIMER_ISR
// touches only tick RAM21/22 and its ACK/return registers.
@IRQ_STATUS
D=M
@1
D=D&A
@WFR_FAIL
D;JNE
@IRQ_CTRL
D=M
@WFR_IRQ_OK
D;JEQ
D=D-1
@WFR_FAIL
D;JNE
@IRQ_MASK
D=M
@4
D=D-A
@WFR_FAIL
D;JNE
@IRQ_VECTOR2
D=M
@TIMER_ISR
D=D-A
@WFR_FAIL
D;JNE
(WFR_IRQ_OK)
@24709
D=M
@WFR_FAIL
D;JGE
@7
D=D&A
@4
D=D-A
@WFR_FAIL
D;JNE
@3
D=A
@12416
M=D
@BLIT_BUSY
D=M
@1
D=D&A
@WFR_FAIL
D;JNE
@VGA_STATUS
D=M
@1
D=D&A
@WFR_FAIL
D;JNE
@2
D=A
@12416
M=D
@BANK_CTRL
D=M
@WFR_FAIL
D;JLT
@12474
M=D
@16594
D=A
@12413
D=D+M
@12475
M=D
@4
D=A
@12416
M=D
@12475
D=M
@BANK_CTRL
M=D
D=M
@12475
D=D-M
@WFR_RESTORE
D;JNE
@12476
M=0
@12416
M=1
// View length, caret and dynamic used/footer offset.
@28739
D=M
@WFR_RESTORE
D;JLT
@55
D=D-A
@WFR_RESTORE
D;JGT
@28739
D=M
@12477
M=D
@28737
D=D-M
@WFR_RESTORE
D;JNE
@12477
D=M
@76
D=D+A
@28673
D=D-M
@WFR_RESTORE
D;JNE
@12477
D=M
@39
D=D+A
@28746
D=D-M
@WFR_RESTORE
D;JNE
// Static metadata and prefix: observed exact Writer record order.
''')
    for i in [*range(76),*range(260,299)]:
        if i not in (1,65,67,74):parts.append(check(28672+i,f[i],'WFR_RESTORE'))
    parts.append('''// Static footer starts immediately after the bounded TEXTVIEW.
@28971
D=A
@12477
D=D+M
@12478
M=D
''')
    for v in f[299:336]:
        parts.append(f'@12478\nA=M\nD=M\n@{v}\nD=D-A\n@WFR_RESTORE\nD;JNE\n@12478\nM=M+1\n')
    parts.append('''// Read only the bounded ASCII view payload, all padding was cleared.
@28971
D=A
@12478
M=D
@12418
D=A
@12479
M=D
@12477
D=M
@12480
M=D
(WFR_TEXT)
@12480
D=M
@WFR_TEXT_DONE
D;JEQ
@12478
A=M
D=M
@12481
M=D
@32
D=D-A
@WFR_RESTORE
D;JLT
@12481
D=M
@126
D=D-A
@WFR_RESTORE
D;JGT
@12481
D=M
@12479
A=M
M=D
@12478
M=M+1
@12479
M=M+1
@12480
M=M-1
@WFR_TEXT
0;JMP
(WFR_TEXT_DONE)
@12477
D=M
@12417
M=D
@12476
M=1
(WFR_RESTORE)
@12474
D=M
@BANK_CTRL
M=D
D=M
@12474
D=D-M
@WFR_RESTORE_BAD
D;JNE
@12476
D=M
@WFR_FAIL
D;JEQ
@12416
M=0
@WFR_RETURN
0;JMP
(WFR_RESTORE_BAD)
@4
D=A
@12416
M=D
(WFR_FAIL)
@WFR_RETURN
D=A
@12484
M=D
@WFR_CLEAR_OUTPUT
0;JMP
(WFR_CLEAR_OUTPUT)
@12417
M=0
@12418
D=A
@12482
M=D
@56
D=A
@12483
M=D
(WFR_CLEAR_NEXT)
@12482
A=M
M=0
@12482
M=M+1
@12483
MD=M-1
@WFR_CLEAR_NEXT
D;JGT
@12484
A=M
0;JMP
(WFR_RETURN)
''')
    parts.extend(f'@{a}\nM=0\n' for a in range(12474,12496))
    parts.append('@12412\nA=M\n0;JMP\n')
    return ''.join(parts)
