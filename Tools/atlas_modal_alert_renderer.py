"""Opt-in test-only private alert chrome, reusing native AG_FILL/validator.

Default renderer file and default ROM are unchanged. Caller must have
verified the inactive stage and must serialize the existing renderer.
"""
def once(s,old,new):
    if s.count(old)!=1:raise ValueError('alert renderer anchor drift: '+old[:60])
    return s.replace(old,new,1)

def source(s):
    # AG_CLEAR follows full frame validation and back-target selection.
    s=once(s,'@219\nD=A\n@13704\nM=D\n@AG_CLEARED', '''@140
D=M
@AG_ALERT_PLAIN
D;JEQ
@1
D=D-A
@AG_BAD
D;JNE
@122
D=M
@1
D=D-A
@AG_BAD
D;JNE
@141
D=M
@1
D=D-A
@AG_BAD
D;JNE
@151
D=M
@123
D=D-M
@AG_BAD
D;JNE
@2806
D=M
@210
D=D+A
@152
D=D-M
@AG_BAD
D;JNE
@22
D=A
@AG_ALERT_BG
0;JMP
(AG_ALERT_PLAIN)
@219
D=A
(AG_ALERT_BG)
@13704
M=D
@AG_CLEARED''')
    pre='''(AG_CLEARED)
@140
D=M
@AG_ALERT_CHROME_DONE
D;JEQ
'''
    for i,rect in enumerate(((48,40,758,388,36),(50,42,754,384,219),(50,42,754,52,182))):
        for addr,v in zip(range(13700,13705),rect):pre+=f'@{v}\nD=A\n@{addr}\nM=D\n'
        pre+=f'@AG_ALERT_RECT_{i}\nD=A\n@3066\nM=D\n@AG_FILL\n0;JMP\n(AG_ALERT_RECT_{i})\n'
    pre+='(AG_ALERT_CHROME_DONE)\n@3035\nD=M'
    return once(s,'(AG_CLEARED)\n@3035\nD=M',pre)
