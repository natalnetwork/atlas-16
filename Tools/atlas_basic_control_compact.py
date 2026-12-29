"""Lossless compact classifier for the native BASIC structural prepass."""
def compact_control(source,for_loop=False):
    start="@4612\nD=M\n@2\nD=D-A\n@BCF_TRY_1"
    end="(BCF_SKIP_ARGS)\n"
    assert source.count(start)==1 and source.count(end)==1
    i=source.index(start);j=source.index(end,i)
    # Pack ASCII letters into two bounded 15-bit words. 4626/4627 keys,
    # 4628 cursor, 4629 remaining, 4630 first-group positions, 4631
    # character. All are within native BASIC's exclusive scratch range.
    new="""@4612
D=M
@2
D=D-A
@BCF_STORE_RECORD
D;JLT
@3
D=D-A
@BCF_STORE_RECORD
D;JGT
@4626
M=0
@4627
M=0
@4611
D=M
@4628
M=D
@4612
D=M
@4629
M=D
@3
D=A
@4630
M=D
(BCF_PACK_LOOP)
@BCF_PACK_UPPER
D=A
@4618
M=D
@4628
D=M
@BCF_UPPER_AT
0;JMP
(BCF_PACK_UPPER)
@65
D=D-A
@BCF_STORE_RECORD
D;JLT
@25
D=D-A
@BCF_STORE_RECORD
D;JGT
@26
D=D+A
@4631
M=D
@4630
D=M
@BCF_PACK_SECOND
D;JEQ
@4626
D=M
"""+("MD=D+M\n"*5)+"""@4631
D=M
@4626
M=D+M
@4630
M=M-1
@BCF_PACK_NEXT
0;JMP
(BCF_PACK_SECOND)
@4627
D=M
"""+("MD=D+M\n"*5)+"""@4631
D=M
@4627
M=D+M
(BCF_PACK_NEXT)
@4628
M=M+1
@4629
MD=M-1
@BCF_PACK_LOOP
D;JGT
@4626
D=M
"""
    def key(s):
        value=0
        for c in s:value=value*32+ord(c)-64
        return value
    keywords=("IF","ELSE","ENDIF","WHILE","WEND")+(("FOR","NEXT") if for_loop else ())
    items=sorted((key(word[:3]),key(word[3:]),kind) for kind,word in enumerate(keywords,1))
    prev=0
    for first,_,kind in items:
        delta=first-prev;prev=first
        new+=f"@{delta}\nD=D-A\n@BCF_PACK_HIT_{kind}\nD;JEQ\n"
    new+="@BCF_STORE_RECORD\n0;JMP\n"
    for _,second,kind in items:
        new+=f"(BCF_PACK_HIT_{kind})\n@4627\nD=M\n"
        if second:new+=f"@{second}\nD=D-A\n"
        new+=f"@BCF_STORE_RECORD\nD;JNE\n@{kind}\nD=A\n@4607\nM=D\n@BCF_SKIP_ARGS\n0;JMP\n"
    return source[:i]+new+source[j:]
