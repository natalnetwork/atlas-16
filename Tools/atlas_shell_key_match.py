"""Lossless 15-bit prefix dispatch for already-folded native shell input.

Each three-letter prefix is injective (5 bits per A..Z letter). Group
same prefixes in original precedence order, retaining the exact
length, suffix and argument checks. Nonletters never match, and
shorter input never reads stale folded characters. No new memory or
device operations; RAM186 is the existing temporary fold character.
"""
from collections import defaultdict

def compact_matchers(matcher):
    split=matcher.index("(SHELL_FOLD_DONE)")+1
    head=list(matcher[:split]);tail=matcher[split:]
    groups=defaultdict(list);start=0
    for i,token in enumerate(tail):
        if not (token.startswith("(SHELL_NOT_") or token.startswith("(SHELL_MON_NOT_")):continue
        chunk=tail[start:i+1];start=i+1
        fail="@"+token[1:-1]
        assert chunk[:2]==["@157","D=M"] and chunk[3]=="D=D-A" and chunk[4]==fail
        assert chunk[5] in ("D;JNE","D;JLT")
        prefix=[]
        for n in range(3):
            part=chunk[6+6*n:12+6*n]
            assert part[:2]==[f"@{4708+n}","D=M"] and part[3:]==["D=D-A",fail,"D;JNE"],part
            value=int(part[2][1:]);assert 65<=value<=90
            prefix.append(value-64)
        key=prefix[0]*1024+prefix[1]*32+prefix[2]
        groups[key].extend(chunk[:6]+chunk[24:])
    assert start==len(tail) and groups
    code=head
    # The unchanged fold validates length <=24. All commands are
    # at least three letters; the key's value lies in 1057..27482.
    code += ["@157","D=M","@3","D=D-A","@SHELL_UNKNOWN","D;JLT"]
    for n in range(3):
        code += [f"@{4708+n}","D=M","@65","D=D-A","@SHELL_UNKNOWN","D;JLT",
                 "@25","D=D-A","@SHELL_UNKNOWN","D;JGT","@26","D=D+A"]
        if n:code += ["@186","D=D+M"]
        if n<2:code += ["@186","M=D"]+["MD=D+M"]*5
    prev=0
    for key in sorted(groups):
        delta=key-prev;prev=key;assert 0<delta<32768
        code += [f"@{delta}","D=D-A",f"@SHELL_PREFIX_{key}","D;JEQ"]
    code += ["@SHELL_UNKNOWN","0;JMP"]
    for key,chunk in sorted(groups.items()):
        code += [f"(SHELL_PREFIX_{key})"]+chunk+["@SHELL_UNKNOWN","0;JMP"]
    return code
