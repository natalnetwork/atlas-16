"""AES2d: first real native app window envelope; fixed geometry, no public ABI."""
from atlas_aes_window_drag import rd,st,cv,lab,j,replace,within

# Trusted desktop preflight, actual Calc app and ordinary (not F2) frame.
def scope(other):
    return ''.join(rd(a)+f'@{v}\nD=D-A\n'+j(other,'D;JNE') for a,v in ((14109,3),(14462,1)))+rd(9905)+j(other,'D;JNE')+rd(3724)+j(other,'D;JNE')+rd(3706)+'@2\nD=D-A\n'+j(other,'D;JEQ')

def rect(vals,tag):
    return ''.join(cv(13700+i,v) for i,v in enumerate(vals))+f'@{tag}\nD=A\n'+st(3066)+j('AG_FILL')+lab(tag)

def mask(x,y,rows,tag,color=0,width=7):
    return ''.join(cv(14032+i,v) for i,v in enumerate(rows))+''.join(cv(a,v) for a,v in ((14000,x),(14001,y),(14002,width),(14003,len(rows)),(14004,color)))+f'@{tag}\nD=A\n'+st(14005)+j('GFX_NATIVE_GLYPH')+lab(tag)+rd(14006)+j('AG_BAD','D;JNE')

def transform(h,c,page7):
    # All callers of the common record decoder get the exact same map.
    a='@3060\nM=M+1\n@3059\nA=M\n0;JMP\n(AG_HALF_CLAMP)\n'
    s='@3060\nM=M+1\n'+scope('AWI_RECORD_DONE')
    s+=within(3052,0,431,'AWI_INVALID')+within(3053,0,231,'AWI_INVALID')
    s+=rd(3051)+'@36\nD=D-A\n'+j('AWI_LABEL','D;JEQ')+'@2\nD=D-A\n'+j('AWI_INVALID','D;JNE')
    s+=within(3054,1,432,'AWI_INVALID')+within(3055,1,232,'AWI_INVALID')
    for pos,size,limit in ((3052,3054,432),(3053,3055,232)):
        s+=rd(pos)+f'@{size}\nD=D+M\n@{limit}\nD=D-A\n'+j('AWI_INVALID','D;JGT')
    s+=rd(3056)+'@32767\nD=D-A\n'+j('AWI_INVALID','D;JEQ')+j('AWI_TRANSLATE')
    s+=lab('AWI_LABEL')+within(3058,0,80,'AWI_INVALID')
    # 32 maximum glyph advance + 32 extent margin, no unsigned wrap.
    # D*32 via scratch3059 is NOT allowed (return). Reuse 3060 row pointer:
    # it is dead after the last decoded field on every caller.
    s+=rd(3058)+st(3060)
    for _ in range(5):s+='@3060\nD=M\nM=D+M\n'
    s+=rd(3060)+'@3052\nD=D+M\n@400\nD=D-A\n'+j('AWI_INVALID','D;JGT')+rd(3053)+'@184\nD=D-A\n'+j('AWI_INVALID','D;JGT')
    s+=lab('AWI_TRANSLATE')+'@204\nD=A\n@3052\nM=D+M\n@104\nD=A\n@3053\nM=D+M\n'+j('AWI_RECORD_DONE')
    s+=lab('AWI_INVALID')+'@3051\nM=-1\n'+lab('AWI_RECORD_DONE')+'@3059\nA=M\n0;JMP\n(AG_HALF_CLAMP)\n'
    h=replace(h,a,s)
    # Reject viewport/invalid mapped records before touching the back frame.
    h=replace(h,lab('AG_VALID_REC'),lab('AG_VALID_REC')+rd(3051)+j('AG_BAD','D;JLT'))
    # Label clipping is whole glyph, exactly as existing buttons. The
    # conservative local bound above rejects oversized label payloads;
    # slight negative bearing at the client edge is simply clipped.
    a='@3078\nD=M\n@AG_GLYPH_DRAW\nD;JEQ\n'
    b='@3078\nD=M\n@AWI_EXISTING_CLIP\nD;JNE\n'+scope('AG_GLYPH_DRAW')
    for addr,val in ((14000,204),(14001,104)):
        b+=rd(addr)+f'@{val}\nD=D-A\n'+j('AG_SINGLE_DONE','D;JLT')
    for pos,size,limit in ((14000,14002,636),(14001,14003,336)):
        b+=rd(pos)+f'@{size}\nD=D+M\n@{limit}\nD=D-A\n'+j('AG_SINGLE_DONE','D;JGT')
    b+=j('AG_GLYPH_DRAW')+lab('AWI_EXISTING_CLIP')
    h=replace(h,a,b)
    # Complete validated frame, inactive surface only. F2 decoration uses
    # its existing gate; scope rejects modal records. No extra PRESENT.
    a=lab('AG_CLEARED')
    b=a+scope('AWI_CHROME_DONE')
    b+=rect((200,80,440,260,36),'AWI_BORDER')+rect((204,104,432,232,255),'AWI_PAPER')+rect((204,84,432,20,10),'AWI_TITLE')+rect((614,84,22,16,182),'AWI_CLOSE_FACE')
    # Paired 5x7 pixel title glyphs, native transparent masks; no font
    # bank access or host-side chrome. Mask bit0 is leftmost.
    patterns=[(14,17,1,1,1,17,14),(14,17,17,31,17,17,17),(1,1,1,1,1,1,31),(14,17,1,1,1,17,14)]
    for i in range(2):
        rows=[a|(b<<6) for a,b in zip(patterns[i*2],patterns[i*2+1])]
        b+=mask(210+i*13,90,rows,'AWI_TITLE_'+str(i),255,11)
    b+=mask(622,88,[65,34,20,8,20,34,65],'AWI_X')+lab('AWI_CHROME_DONE')
    h=replace(h,a,b)
    # Only ordinary Calc, after checked frame header and selector. Close
    # is private and covered by the same coherent press/release hit gate.
    a='@32\nD=D-A\n@APP_GUI_HIT_BAD\nD;JGT\n@28676\nD=A\n'
    b='@32\nD=D-A\n@APP_GUI_HIT_BAD\nD;JGT\n'+scope('AWI_HIT_CONTENT')
    for addr,lo,hi in ((14076,614,635),(14077,84,99)):
        b+=within(addr,lo,hi,'AWI_HIT_CONTENT')
    b+=cv(14079,32767)+j('APP_GUI_HIT_RESTORE')+lab('AWI_HIT_CONTENT')+'@28676\nD=A\n'
    h=replace(h,a,b)
    h=replace(h,lab('APP_GUI_HIT_RECORD'),lab('APP_GUI_HIT_RECORD')+rd(3051)+j('APP_GUI_HIT_BAD','D;JLT'))
    a=lab('APP_CURSOR_UPDATED')+rd(14071)+j('KEY_POLL','D;JEQ')
    b=a+scope('AWI_APP_EVENT')+rd(14071)+'@32767\nD=D-A\n'+j('SHELL_APP_EXIT','D;JEQ')+lab('AWI_APP_EVENT')
    h=replace(h,a,b)
    return h,c,page7
