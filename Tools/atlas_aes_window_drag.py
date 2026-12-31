"""AES2b opt-in source extension for AES2a's pinned native Window core.

Old candidate bytes unchanged. The extension adds typed min dimensions,
property checks and native transactional pointer capture. All generated
instructions are ordinary Hack assembly; no host geometry computation.
"""
from pathlib import Path
import hashlib
from atlas_atx3_banked import ROOT
BASE=ROOT/'Software/os/atlas_aes_window_candidate.asm'
def replace(s,a,b,n=1):
    if s.count(a)!=n:raise ValueError(('Window source anchor drift',a,s.count(a),n))
    return s.replace(a,b)
def lab(n):return '('+n+')\n'
def j(n,c='0;JMP'):return '@'+n+'\n'+c+'\n'
def rd(a):return f'@{a}\nD=M\n'
def st(a):return f'@{a}\nM=D\n'
def cv(a,v):return f'@{v}\nD=A\n'+st(a)
def mov(a,b):return rd(a)+st(b)
def r(off):return rd(80)+f'@{off}\nA=D+A\nD=M\n'
def rowaddr(off):return rd(80)+f'@{off}\nD=D+A\n'+st(85)
def w(off):return st(87)+rowaddr(off)+rd(87)+'@85\nA=M\nM=D\n'
def rw(off,a):return rd(a)+w(off)
def within(a,lo,hi,err):
    return rd(a)+j(err,'D;JLT')+f'@{lo}\nD=D-A\n'+j(err,'D;JLT')+f'@{hi-lo}\nD=D-A\n'+j(err,'D;JGT')
def phase():return rd(64)+j('AW_PHASE','D;JNE')
def rev_advance():return r(5)+'@32767\nD=D-A\n'+j('AW_EXHAUST','D;JGE')+rowaddr(5)+'@85\nA=M\nM=M+1\n'
def minvalid():return within(62,72,854,'AW_BAD')+within(63,48,428,'AW_BAD')
def coords(err):return within(36,0,853,err)+within(37,0,479,err)+within(110,0,16383,err)
def capture_clear(status,event=None):
    if event is not None:return cv(43,event)+'D=0\n'+j('AWB_CLEAR')
    return f'@{status}\nD=A\n'+j('AWB_CLEAR')
def clamp_block(n,out,lo,hi,*,lo_mem=False,hi_mem=False):
    """D contains signed candidate; fixed bounds or explicit scratch words."""
    s=st(out)+rd(out)+f'@{lo}\nD=D-M\n' if lo_mem else st(out)+rd(out)+f'@{lo}\nD=D-A\n'
    s+=j(n+'_LOW','D;JLT')+rd(out)+f'@{hi}\nD=D-{"M" if hi_mem else "A"}\n'+j(n+'_HIGH','D;JGT')+j(n+'_DONE')
    s+=lab(n+'_LOW')+(rd(lo) if lo_mem else f'@{lo}\nD=A\n')+st(out)+j(n+'_DONE')
    s+=lab(n+'_HIGH')+(rd(hi) if hi_mem else f'@{hi}\nD=A\n')+st(out)+lab(n+'_DONE')
    return s

def source():
    s=BASE.read_text()
    assert hashlib.sha256(s.encode()).hexdigest()==BASE_SHA,'AES2a source digest'
    s=replace(s,'// Type, handle, owner, flags, state, revision, current xywh, normal xywh, reserved2.','// AES2b type, handle, owner, flags, state, revision, current xywh, normal xywh, MinWidth/MinHeight.\n// Additional req62/63 minima, req110 seq, capture64..79, scratch111..119.')
    s=replace(s,'@6\nD=D-A\n@AW_BAD\nD;JGT\n@33','@13\nD=D-A\n@AW_BAD\nD;JGT\n@33')
    s=replace(s,'@3\nD=D-A\n@AW_BAD\nD;JGT\n','@15\nD=D-A\n@AW_BAD\nD;JGT\n',2)
    s=replace(s,'(AW_CREATE)\n','(AW_CREATE)\n'+phase())
    s=replace(s,'(AW_CREATE_RECT_OK)\n','(AW_CREATE_RECT_OK)\n'+minvalid()+rd(38)+'@62\nD=D-M\n'+j('AW_BAD','D;JLT')+rd(39)+'@63\nD=D-M\n'+j('AW_BAD','D;JLT'))
    a=lab('AW_CREATE_STORED');b=j('AW_OK_ROW')+lab('AW_OPEN')
    start=s.index(a)+len(a);end=s.index(b,start)
    s=s[:start]+rw(14,62)+rw(15,63)+s[end:]
    a='(AW_FOUND)\n@32\nD=M\n@3\nD=D-A\n@AW_OK_ROW\nD;JEQ\n'
    s=replace(s,a,a+rd(32)+'@13\nD=D-A\n'+j('AWB_PROBE','D;JEQ')+rd(32)+'@14\nD=D-A\n'+j('AWB_BEGIN','D;JEQ')+rd(32)+'@9\nD=D-A\n'+j('AWB_DRAG','D;JGE')+phase())
    a='@7\nD=D-A\n@AW_SET_RECT\nD;JEQ\n@AW_BAD\n0;JMP\n'
    s=replace(s,a,'@7\nD=D-A\n@AW_SET_RECT\nD;JEQ\n'+rd(32)+'@8\nD=D-A\n'+j('AWB_SET_MIN','D;JEQ')+j('AW_BAD'))
    # Programmatic changes check min geometry first, then independent flags.
    policy=r(14)+'@38\nD=M-D\n'+j('AW_BAD','D;JLT')+r(15)+'@39\nD=M-D\n'+j('AW_BAD','D;JLT')
    policy+=r(8)+'@38\nD=D-M\n'+j('AWB_RECT_RESIZE','D;JNE')+r(9)+'@39\nD=D-M\n'+j('AWB_RECT_MOVE','D;JEQ')
    policy+=lab('AWB_RECT_RESIZE')+r(3)+'@8\nD=D&A\n'+j('AW_PHASE','D;JEQ')+lab('AWB_RECT_MOVE')+r(3)+'@4\nD=D&A\n'+j('AWB_RECT_POLICY_OK','D;JNE')
    for axis,orig,size,newpos,newsize in [('X',6,8,36,38),('Y',7,9,37,39)]:
        policy+=r(orig)+f'@{newpos}\nD=D-M\n'+j('AWB_RECT_'+axis+'_OK','D;JEQ')
        policy+=r(orig)+st(92)+r(size)+'@92\nM=D+M\n'+rd(newpos)+f'@{newsize}\nD=D+M\n@92\nD=D-M\n'+j('AW_PHASE','D;JNE')+lab('AWB_RECT_'+axis+'_OK')
    policy+=lab('AWB_RECT_POLICY_OK')
    s=replace(s,'(AW_SET_RECT_OK)\n','(AW_SET_RECT_OK)\n'+policy)
    # Query the same native titlebar hit routine without mutating. Close
    # already only emits an event; max control needs early no-change return.
    anchor=lab('AW_CLICK_MAX')+r(3)+'@2\nD=D&A\n'+j('AW_IGNORE','D;JEQ')+rd(83)+'@24\nD=D-A\n@36\nD=M-D\n'+j('AW_IGNORE','D;JLT')
    s=replace(s,anchor,anchor+rd(32)+'@13\nD=D-A\n'+j('AWB_PROBE_MAX','D;JEQ'))
    # The outer 5px resize frame takes precedence around all four corners
    # only in a normal resizable window. The same interior click geometry
    # is used by PROBE and CLICK; maximized buttons stay fully usable.
    a=lab('AW_CLICK')+r(4)+'@1\nD=D-A\n'+j('AW_PHASE','D;JLE')
    border=r(4)+'@2\nD=D-A\n'+j('AWB_CLICK_BORDER_OK','D;JNE')+r(3)+'@8\nD=D&A\n'+j('AWB_CLICK_BORDER_OK','D;JEQ')
    border+=r(6)+'@36\nD=M-D\n@5\nD=D-A\n'+j('AW_IGNORE','D;JLT')
    border+=r(7)+'@37\nD=M-D\n@5\nD=D-A\n'+j('AW_IGNORE','D;JLT')
    border+=r(6)+st(92)+r(8)+'@92\nD=D+M\n@36\nD=D-M\n@5\nD=D-A\n'+j('AW_IGNORE','D;JLE')+lab('AWB_CLICK_BORDER_OK')
    # Preserve the existing active/coordinate guards before doing signed
    # edge arithmetic: a malformed high-bit coordinate must not wrap.
    anchor=within(37,26,453,'AW_IGNORE')
    assert s.count(anchor)==1
    s=replace(s,anchor,anchor+border)
    # If the captured descriptor itself disappeared, a matching trusted
    # UPDATE/RELEASE/CANCEL may discard stale capture even when lookup
    # cannot find the row. Foreign/other requests never clear it.
    a=lab('AW_STALE')+'@4\nD=A\n'+j('AW_EMPTY_RESULT')
    s=replace(s,a,lab('AW_STALE')+rd(32)+'@10\nD=D-A\n'+j('AWB_STALE_ORDINARY','D;JLT')+'@2\nD=D-A\n'+j('AWB_STALE_ORDINARY','D;JGT')+rd(64)+j('AWB_STALE_ORDINARY','D;JEQ')+rd(65)+'@34\nD=D-M\n'+j('AWB_STALE_ORDINARY','D;JNE')+rd(66)+'@33\nD=D-M\n'+j('AWB_STALE_ORDINARY','D;JNE')+j('AWB_STALE_CAPTURE')+lab('AWB_STALE_ORDINARY')+'@4\nD=A\n'+j('AW_EMPTY_RESULT'))
    # Minimum fields remain unchanged when maximized; check saved normal.
    p=lab('AWB_SET_MIN')+minvalid()+r(12)+'@62\nD=D-M\n'+j('AW_BAD','D;JLT')+r(13)+'@63\nD=D-M\n'+j('AW_BAD','D;JLT')
    p+=r(14)+'@62\nD=D-M\n'+j('AWB_MIN_CHANGE','D;JNE')+r(15)+'@63\nD=D-M\n'+j('AW_OK_ROW','D;JEQ')+lab('AWB_MIN_CHANGE')+rev_advance()+rw(14,62)+rw(15,63)+j('AW_OK_ROW')
    p+=lab('AWB_PROBE')+phase()+r(5)+'@40\nD=D-M\n'+j('AW_STALE','D;JNE')+j('AW_CLICK')+lab('AWB_PROBE_MAX')+cv(43,2)+j('AW_OK_ROW')
    # Capture routing after type/handle/owner lookup. Foreign receipt cannot
    # cancel another owner's drag. A matching stale revision aborts.
    p+=lab('AWB_DRAG')+rd(32)+'@9\nD=D-A\n'+j('AWB_BEGIN','D;JEQ')+rd(64)+j('AW_PHASE','D;JEQ')
    p+=rd(65)+'@34\nD=D-M\n'+j('AW_STALE','D;JNE')+rd(66)+'@33\nD=D-M\n'+j('AW_STALE','D;JNE')+rd(64)+'@1\nD=D-A\n'+j('AWB_STALE_CAPTURE','D;JNE')
    p+=r(5)+'@40\nD=D-M\n'+j('AWB_STALE_CAPTURE','D;JNE')+rd(67)+'@40\nD=D-M\n'+j('AWB_STALE_CAPTURE','D;JNE')
    p+=r(4)+'@2\nD=D-A\n'+j('AWB_PHASE_CAPTURE','D;JNE')+rd(61)+'@34\nD=D-M\n'+j('AWB_PHASE_CAPTURE','D;JNE')
    p+=rd(32)+'@12\nD=D-A\n'+j('AWB_CANCEL','D;JEQ')
    # Revalidate the captured origin and kind before signed projections.
    for i in range(4):p+=r(6+i)+f'@{71+i}\nD=D-M\n'+j('AWB_STALE_CAPTURE','D;JNE')
    p+=within(69,0,853,'AWB_STALE_CAPTURE')+within(70,0,479,'AWB_STALE_CAPTURE')+within(79,0,16383,'AWB_STALE_CAPTURE')
    p+=rd(68)+'@1\nD=D-A\n'+j('AWB_CAPTURE_MOVE_KIND','D;JEQ')
    for kind in (2,4,8,16,10,12,18,20):p+=rd(68)+f'@{kind}\nD=D-A\n'+j('AWB_CAPTURE_RESIZE_KIND','D;JEQ')
    p+=j('AWB_STALE_CAPTURE')+lab('AWB_CAPTURE_MOVE_KIND')+r(3)+'@4\nD=D&A\n'+j('AWB_STALE_CAPTURE','D;JEQ')+j('AWB_CAPTURE_KIND_OK')
    p+=lab('AWB_CAPTURE_RESIZE_KIND')+r(3)+'@8\nD=D&A\n'+j('AWB_STALE_CAPTURE','D;JEQ')+lab('AWB_CAPTURE_KIND_OK')+coords('AWB_BAD_CAPTURE')
    p+=rd(79)+'D=D+1\n@16383\nD=D&A\n@110\nD=D-M\n'+j('AWB_STALE_CAPTURE','D;JNE')+j('AWB_PROJECT')
    # Begin only after all guards. Precompute original right/bottom and title
    # band. Exterior 5px resize region precedes interior control hits.
    p+=lab('AWB_BEGIN')+phase()+r(5)+'@40\nD=D-M\n'+j('AW_STALE','D;JNE')+r(4)+'@2\nD=D-A\n'+j('AW_PHASE','D;JNE')+rd(61)+'@34\nD=D-M\n'+j('AW_PHASE','D;JNE')+coords('AW_BAD')
    p+=r(6)+st(92)+'@36\nD=M-D\n'+j('AW_IGNORE','D;JLT')+r(8)+'@92\nM=D+M\nD=M\n@36\nD=M-D\n'+j('AW_IGNORE','D;JGE')
    p+=r(7)+st(93)+'@37\nD=M-D\n'+j('AW_IGNORE','D;JLT')+r(9)+'@93\nM=D+M\nD=M\n@37\nD=M-D\n'+j('AW_IGNORE','D;JGE')
    p+=cv(95,0)+r(3)+'@8\nD=D&A\n'+j('AWB_MOVE_HIT','D;JEQ')
    tests=[('LEFT',r(6)+'@36\nD=M-D\n@5\nD=D-A\n','D;JGE',2),
           ('RIGHT',rd(92)+'@36\nD=D-M\n@5\nD=D-A\n','D;JGT',4),
           ('TOP',r(7)+'@37\nD=M-D\n@5\nD=D-A\n','D;JGE',8),
           ('BOTTOM',rd(93)+'@37\nD=D-M\n@5\nD=D-A\n','D;JGT',16)]
    for name,q,branch,flag in tests:
        p+=q+j('AWB_EDGE_'+name+'_DONE',branch)+f'@{flag}\nD=A\n@95\nM=D+M\n'+lab('AWB_EDGE_'+name+'_DONE')
    p+=rd(95)+j('AWB_CAPTURE_START','D;JNE')+lab('AWB_MOVE_HIT')+r(7)+'@37\nD=M-D\n@24\nD=D-A\n'+j('AW_IGNORE','D;JGE')+mov(92,95)
    p+=r(3)+'@1\nD=D&A\n'+j('AWB_NO_CLOSE','D;JEQ')+rd(95)+'@24\nD=D-A\n'+st(95)+lab('AWB_NO_CLOSE')
    p+=r(3)+'@2\nD=D&A\n'+j('AWB_NO_MAX','D;JEQ')+rd(95)+'@24\nD=D-A\n'+st(95)+lab('AWB_NO_MAX')
    p+=rd(36)+'@95\nD=D-M\n'+j('AW_IGNORE','D;JGE')+r(3)+'@4\nD=D&A\n'+j('AW_IGNORE','D;JEQ')+cv(95,1)
    p+=lab('AWB_CAPTURE_START')+r(5)+'@32767\nD=D-A\n'+j('AW_EXHAUST','D;JGE')
    p+=rd(32)+'@14\nD=D-A\n'+j('AWB_CAPTURE_MUTATE','D;JNE')+rd(95)+'@16\nD=D+A\n'+st(43)+j('AW_OK_ROW')+lab('AWB_CAPTURE_MUTATE')
    p+=mov(34,65)+mov(33,66)+mov(40,67)+mov(95,68)+mov(36,69)+mov(37,70)
    for i in range(4):p+=r(6+i)+st(71+i)+st(75+i)
    p+=mov(110,79)+cv(64,1)+cv(43,3)+j('AW_OK_ROW')
    # Signed, bounded arithmetic; never accumulates deltas from preview.
    # Deltas max ±853/479, so all arithmetic falls within Hack signed range.
    p+=lab('AWB_PROJECT')+rd(36)+'@69\nD=D-M\n'+st(96)+rd(37)+'@70\nD=D-M\n'+st(97)
    for i in range(4):p+=mov(71+i,75+i)
    p+=rd(68)+'@1\nD=D-A\n'+j('AWB_RESIZE','D;JNE')
    p+='@854\nD=A\n@73\nD=D-M\n'+st(92)+rd(71)+'@96\nD=D+M\n'+clamp_block('AWB_MOVE_X',75,0,92,hi_mem=True)
    p+='@454\nD=A\n@74\nD=D-M\n'+st(92)+rd(72)+'@97\nD=D+M\n'+clamp_block('AWB_MOVE_Y',76,26,92,hi_mem=True)+j('AWB_PROJECT_DONE')
    p+=lab('AWB_RESIZE')+rd(71)+'@73\nD=D+M\n'+st(92)+rd(72)+'@74\nD=D+M\n'+st(93)
    # Min values already validated and immutable during captured operation.
    p+=r(14)+st(98)+r(15)+st(99)
    p+=rd(68)+'@2\nD=D&A\n'+j('AWB_RIGHT_PROJECT','D;JEQ')
    p+=rd(92)+'@98\nD=D-M\n'+st(111)+rd(71)+'@96\nD=D+M\n'+clamp_block('AWB_LEFT_CLAMP',75,0,111,hi_mem=True)
    p+=rd(92)+'@75\nD=D-M\n'+st(77)+j('AWB_TOP_PROJECT')
    p+=lab('AWB_RIGHT_PROJECT')+rd(68)+'@4\nD=D&A\n'+j('AWB_TOP_PROJECT','D;JEQ')
    p+=rd(71)+'@98\nD=D+M\n'+st(111)+rd(92)+'@96\nD=D+M\n'+clamp_block('AWB_RIGHT_CLAMP',112,111,854,lo_mem=True)+rd(112)+'@71\nD=D-M\n'+st(77)
    p+=lab('AWB_TOP_PROJECT')+rd(68)+'@8\nD=D&A\n'+j('AWB_BOTTOM_PROJECT','D;JEQ')
    p+=rd(93)+'@99\nD=D-M\n'+st(111)+rd(72)+'@97\nD=D+M\n'+clamp_block('AWB_TOP_CLAMP',76,26,111,hi_mem=True)+rd(93)+'@76\nD=D-M\n'+st(78)+j('AWB_PROJECT_DONE')
    p+=lab('AWB_BOTTOM_PROJECT')+rd(68)+'@16\nD=D&A\n'+j('AWB_PROJECT_DONE','D;JEQ')
    p+=rd(72)+'@99\nD=D+M\n'+st(111)+rd(93)+'@97\nD=D+M\n'+clamp_block('AWB_BOTTOM_CLAMP',112,111,454,lo_mem=True)+rd(112)+'@72\nD=D-M\n'+st(78)
    p+=lab('AWB_PROJECT_DONE')+mov(110,79)+rd(32)+'@10\nD=D-A\n'+j('AWB_RELEASE','D;JNE')+cv(43,3)+j('AW_OK_ROW')
    p+=lab('AWB_RELEASE')
    for i in range(4):p+=r(6+i)+f'@{75+i}\nD=D-M\n'+j('AWB_COMMIT_RECT','D;JNE')
    p+=capture_clear(0,2)+lab('AWB_COMMIT_RECT')+r(5)+'@32767\nD=D-A\n'+j('AWB_EXHAUST_CAPTURE','D;JGE')
    p+=rowaddr(5)+'@85\nA=M\nM=M+1\n'+cv(88,75)+rowaddr(6)+mov(85,89)+rowaddr(10)+mov(85,90)+cv(86,4)
    p+=lab('AWB_COMMIT_LOOP')+'@88\nA=M\nD=M\n@89\nA=M\nM=D\n@90\nA=M\nM=D\n@88\nM=M+1\n@89\nM=M+1\n@90\nM=M+1\n@86\nMD=M-1\n'+j('AWB_COMMIT_LOOP','D;JGT')+capture_clear(0,2)
    p+=lab('AWB_CANCEL')+capture_clear(0,4)
    for n,v in [('STALE',4),('PHASE',3),('BAD',2),('EXHAUST',6)]:p+=lab('AWB_'+n+'_CAPTURE')+capture_clear(v)
    p+=lab('AWB_CLEAR')+st(111)+cv(85,64)+cv(86,16)+lab('AWB_CLEAR_LOOP')+'@85\nA=M\nM=0\n@85\nM=M+1\n@86\nMD=M-1\n'+j('AWB_CLEAR_LOOP','D;JGT')+rd(111)+j('AW_OK_ROW','D;JEQ')+j('AW_EMPTY_RESULT')
    return s+p

BASE_SHA='98668a7fac765cb8666f73c650f3ae1abf439df44b0b152d6c9234fd18f47b27'
