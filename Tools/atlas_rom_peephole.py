"""Conservative local Hack assembly compaction for the editor candidate.

Only straight-line A loads, pure D arithmetic, repeated reads of private
RAM and a fixed ATX3 continuation pattern are changed. No MMIO or RAM
writes are removed or reordered. The foreground owns RAM 256..16383;
the precise timer ISR modifies only RAM21/22 and its MMIO. Labels or
intervening writes are strict barriers. Changes retired instruction
count, not the program result.
"""
def compact(source):
    lines=source.splitlines()
    def token(line):return line.split("//",1)[0].strip().replace(" ","")
    while True:
        tokens=[(i,token(l)) for i,l in enumerate(lines) if token(l)]
        edits={}
        for k in range(len(tokens)-2):
            i,a=tokens[k];j,b=tokens[k+1];l,c=tokens[k+2]
            if any(x in edits for x in (i,j,l)):continue
            if a in ("@0","@1") and c.startswith("@") and b in ("D=A","D=D-A","D=D+A"):
                if b=="D=A":
                    edits[i]=None;edits[j]="D="+a[1:]
                elif a=="@0":
                    edits[i]=None;edits[j]=None
                else:
                    edits[i]=None;edits[j]="D=D-1" if b=="D=D-A" else "D=D+1"
                continue
            # Repeated A literal with one non-jumping C instruction between.
            # Its destination may include D/M but not A; no memory operation
            # is removed, and the same A is still valid for the next C.
            if a.startswith("@") and a==c and "=" in b and ";" not in b and "A" not in b.split("=",1)[0]:
                edits[l]=None
        if not edits:break
        lines=[edits.get(i,line) for i,line in enumerate(lines) if edits.get(i,line) is not None]
    # Adjacent comparisons of one foreground RAM word. On a branch
    # fallthrough D is exactly (value - previous constant) modulo 65536.
    # Updating by the delta preserves signs, zero and carry wrap exactly.
    tokens=[(i,token(l)) for i,l in enumerate(lines) if token(l)]
    def comparison(k):
        if k+5>=len(tokens):return None
        a,b,c,d,e,f=[v for _,v in tokens[k:k+6]]
        if (not a.startswith("@") or not a[1:].isdigit() or
            not 256<=int(a[1:])<16384 or b!="D=M" or
            not c.startswith("@") or not c[1:].isdigit() or
            not 0<=int(c[1:])<32768 or d!="D=D-A" or
            not e.startswith("@") or f not in
            ("D;JGT","D;JEQ","D;JGE","D;JLT","D;JNE","D;JLE")):return None
        return a,int(c[1:])
    edits={};k=0
    while k<len(tokens):
        prev=comparison(k)
        if prev is None:k+=1;continue
        k+=6
        while (cur:=comparison(k)) is not None and cur[0]==prev[0]:
            delta=cur[1]-prev[1]
            for i,_ in tokens[k:k+4]:edits[i]=None
            if delta:
                edits[tokens[k+2][0]]=f"@{abs(delta)}"
                edits[tokens[k+3][0]]="D=D-A" if delta>0 else "D=D+A"
            # Branch itself remains identical; branch targets cannot
            # enter a removed instruction since labels are barriers.
            prev=cur;k+=6
    lines=[edits.get(i,line) for i,line in enumerate(lines) if edits.get(i,line) is not None]
    # The ATX3 synthetic return address is private scratch 2816.
    # Collapse only complete, unaliased push-return-next sequences.
    tokens=[(i,token(l)) for i,l in enumerate(lines) if token(l)]
    from collections import Counter
    counts=Counter(v for _,v in tokens);edits={};matched=0
    for k in range(len(tokens)-8):
        v=[t for _,t in tokens[k:k+9]]
        label=v[0][1:] if v[0].startswith("@A3E_") else ""
        if (not label or counts[v[0]]!=1 or
            v[1:]!=["D=A","@2816","M=D","@A3E_PUSH","0;JMP",
                      "("+label+")","@A3E_NEXT","0;JMP"]):continue
        for i,_ in tokens[k:k+9]:edits[i]=None
        edits[tokens[k][0]]="@A3E_PUSH_NEXT";edits[tokens[k+1][0]]="0;JMP"
        matched+=1
    if matched>=2:
        assert not counts["(A3E_PUSH_NEXT)"]
        lines=[edits.get(i,line) for i,line in enumerate(lines) if edits.get(i,line) is not None]
        lines.extend(["(A3E_PUSH_NEXT)","@A3E_NEXT","D=A","@2816","M=D","@A3E_PUSH","0;JMP"])
    return "\n".join(lines)+"\n"
