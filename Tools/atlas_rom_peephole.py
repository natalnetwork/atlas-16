"""Conservative local Hack assembly compaction for the editor candidate.

Only straight-line A loads and pure D arithmetic are changed. Labels and
jumps are explicit barriers. Does not remove, merge or reorder any RAM or
MMIO read/write instruction. A is overwritten before it can be observed
on the immediate-fold path. Changes retired instruction count, not the
architectural result at the next retained A instruction.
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
    return "\n".join(lines)+"\n"
