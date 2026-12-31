"""Opt-in native chrome with new flags and checked transactional outline."""
import hashlib
from atlas_atx3_banked import ROOT
from atlas_aes_window_drag import replace,rd,st,cv,mov,within,lab,j
CHROME=ROOT/'Software/os/atlas_aes_window_chrome_candidate.asm'
CHROME_SHA='1459300cc1158359a2d25fab0ec33d371fbf36bc6c237e96f3d86dd22b9976b0'
def chrome_source():
    s=CHROME.read_text();assert hashlib.sha256(s.encode()).hexdigest()==CHROME_SHA
    s=replace(s,'@3\nD=D-A\n@AWC_INVALID\nD;JGT\n@48','@15\nD=D-A\n@AWC_INVALID\nD;JGT\n@48')
    a='@512\nD=A\n@101\nM=D\n'
    limits=within(58,72,854,'AWC_INVALID')+within(59,48,428,'AWC_INVALID')
    for dim,minimum in ((52,58),(53,59),(56,58),(57,59)):limits+=rd(dim)+f'@{minimum}\nD=D-M\n'+j('AWC_INVALID','D;JLT')
    return replace(s,a,limits+a)
def eq(a,b,err='AWO_INVALID'):return rd(a)+f'@{b}\nD=D-M\n'+j(err,'D;JNE')
def ck(a,v,err='AWO_INVALID'):return rd(a)+f'@{v}\nD=D-A\n'+j(err,'D;JNE')
def fill(values,tag):
    s=''
    for i,v in enumerate(values):
        dest=13700+i
        if isinstance(v,tuple):
            a,delta=v;s+=rd(a)
            if delta:s+=f'@{abs(delta)}\nD=D{"+" if delta>0 else "-"}A\n'
            s+=st(dest)
        else:s+=cv(dest,v)
    return s+f'@{tag}\nD=A\n'+st(13720)+j('GFX_NATIVE_FILL')+lab(tag)+rd(13723)+j('AWO_FAILED','D;JNE')
def outline():
    # Status121; scratch122..126. Require a live, accepted normal window
    # snapshot, matching capture, legal minimum/bounds before any draw.
    # This is isolated: trusted caller owns the back surface and must
    # discard on status2 and PRESENT only after all draws succeed.
    s='// AES2b checked native preview outline, separate from committed chrome.\n// Capture64..79 readonly; fixture result121, scratch122..126.\n'
    s+=lab('AES_WINDOW_DRAG_OUTLINE')+cv(121,1)+ck(64,1)+ck(41,1)+ck(44,1)+ck(48,2)
    s+=rd(42)+j('AWO_INVALID','D;JLE')+eq(42,45)+eq(42,61)+eq(42,65)+eq(46,66)+eq(49,67)
    s+=rd(46)+j('AWO_INVALID','D;JLE')+rd(49)+j('AWO_INVALID','D;JLE')+within(47,0,15,'AWO_INVALID')+within(79,0,16383,'AWO_INVALID')
    for i in range(4):s+=eq(71+i,50+i)
    s+=within(58,72,854,'AWO_INVALID')+within(59,48,428,'AWO_INVALID')
    s+=rd(68)+'@1\nD=D-A\n'+j('AWO_MOVE_KIND','D;JEQ')
    for k in (2,4,8,16,10,12,18,20):s+=rd(68)+f'@{k}\nD=D-A\n'+j('AWO_RESIZE_KIND','D;JEQ')
    s+=j('AWO_INVALID')+lab('AWO_MOVE_KIND')+rd(47)+'@4\nD=D&A\n'+j('AWO_INVALID','D;JEQ')+eq(77,73)+eq(78,74)+j('AWO_GEOMETRY')
    s+=lab('AWO_RESIZE_KIND')+rd(47)+'@8\nD=D&A\n'+j('AWO_INVALID','D;JEQ')+lab('AWO_GEOMETRY')
    s+=within(75,0,853,'AWO_INVALID')+within(76,26,453,'AWO_INVALID')+within(77,72,854,'AWO_INVALID')+within(78,48,428,'AWO_INVALID')
    s+=rd(77)+'@58\nD=D-M\n'+j('AWO_INVALID','D;JLT')+rd(78)+'@59\nD=D-M\n'+j('AWO_INVALID','D;JLT')
    s+=rd(75)+'@77\nD=D+M\n'+st(125)+'@854\nD=D-A\n'+j('AWO_INVALID','D;JGT')
    s+=rd(76)+'@78\nD=D+M\n'+st(126)+'@454\nD=D-A\n'+j('AWO_INVALID','D;JGT')
    # Resize outline must keep the opposing edge anchored and leave an
    # untouched axis exactly unchanged. Move already verified fixed size.
    s+=rd(68)+'@1\nD=D-A\n'+j('AWO_ANCHORS_DONE','D;JEQ')
    for axis,leftbit,rightbit,oldpos,oldsize,newpos,newsize,end in (
       ('X',2,4,71,73,75,77,125),('Y',8,16,72,74,76,78,126)):
        s+=rd(68)+f'@{leftbit}\nD=D&A\n'+j('AWO_'+axis+'_NO_LOW','D;JEQ')
        s+=rd(oldpos)+f'@{oldsize}\nD=D+M\n@{end}\nD=D-M\n'+j('AWO_INVALID','D;JNE')+j('AWO_'+axis+'_OK')
        s+=lab('AWO_'+axis+'_NO_LOW')+eq(oldpos,newpos)+rd(68)+f'@{rightbit}\nD=D&A\n'+j('AWO_'+axis+'_OK','D;JNE')+eq(oldsize,newsize)+lab('AWO_'+axis+'_OK')
    s+=lab('AWO_ANCHORS_DONE')
    # Match the entire current live row; do not trust a stale GET receipt.
    s+=cv(122,512)+cv(123,4)+lab('AWO_SCAN')+rd(122)+'@1\nA=D+A\nD=M\n@42\nD=D-M\n'+j('AWO_MATCH','D;JEQ')
    s+=rd(122)+'@16\nD=D+A\n'+st(122)+'@123\nMD=M-1\n'+j('AWO_SCAN','D;JGT')+j('AWO_INVALID')
    s+=lab('AWO_MATCH')+cv(124,44)+cv(123,16)+lab('AWO_COMPARE')+'@122\nA=M\nD=M\n@124\nA=M\nD=D-M\n'+j('AWO_INVALID','D;JNE')+'@122\nM=M+1\n@124\nM=M+1\n@123\nMD=M-1\n'+j('AWO_COMPARE','D;JGT')
    s+=cv(121,2)
    s+=fill(((75,0),(76,0),(77,0),1,252),'AWO_TOP')
    s+=fill(((75,0),(126,-1),(77,0),1,252),'AWO_BOTTOM')
    s+=fill(((75,0),(76,0),1,(78,0),252),'AWO_LEFT')
    s+=fill(((125,-1),(76,0),1,(78,0),252),'AWO_RIGHT')
    return s+'@121\nM=0\n'+j('RETURN')+lab('AWO_INVALID')+cv(121,1)+j('RETURN')+lab('AWO_FAILED')+cv(121,2)+j('RETURN')
