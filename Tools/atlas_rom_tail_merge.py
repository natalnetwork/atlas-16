"""Opt-in exact cross-jump compaction of resident foreground ROM tails.

Only named shell/ATX/BASIC/editor tails ending in a static unconditional
jump are eligible. A shared suffix starts with an A-instruction (so the
extra branch's A value is overwritten before use), has no label or
internal jump, and preserves every C-instruction and its order. It
spares fixed startup/interrupt entry code. No new RAM or opcode.
"""
from collections import defaultdict

_PREFIX="ATLAS_ROMTAIL_"
_EXACT={"@SHELL_PACKED_NEXT","@ATX_STEP","@A3E_NEXT"}
_FAMILIES=("@BCF_","@BE_","@BL_","@A3E_","@A3T_","@A3G_","@EL_","@NI_","@"+_PREFIX)

def _allowed(target):
    return target in _EXACT or target.startswith(_FAMILIES)

def merge_tails(source,min_pc=0):
    """Merge disjoint identical suffixes, repeatedly to a fixed point."""
    lines=source.splitlines()
    def token(line):return line.split("//",1)[0].strip().replace(" ","")
    used={token(line)[1:-1] for line in lines if token(line).startswith("(")}
    serial=0
    while True:
        tokens=[];pcs=[];pc=0
        for line_num,line in enumerate(lines):
            t=token(line)
            if not t:continue
            tokens.append((line_num,t));pcs.append(pc)
            if not t.startswith("("):pc+=1
        groups=defaultdict(list)
        for end,(_,t) in enumerate(tokens):
            if t!="0;JMP" or end==0 or not _allowed(tokens[end-1][1]):continue
            start=end-1
            while start>=max(0,end-80) and pcs[start]>=min_pc:
                v=tokens[start][1]
                if v.startswith("(") or ";" in v:break
                if v.startswith("@") and end-start>=4:
                    groups[tuple(v for _,v in tokens[start:end+1])].append(start)
                start-=1
        # Longest total positive saving first, deterministic tie break.
        selected=set();edits={}
        for seq,occurrences in sorted(groups.items(),key=lambda kv:(-(len(kv[1])-1)*(len(kv[0])-2),-len(kv[0]),kv[0])):
            candidates=[start for start in occurrences if not any(j in selected for j in range(start,start+len(seq)))]
            if len(candidates)<2:continue
            while _PREFIX+str(serial) in used:serial+=1
            name=_PREFIX+str(serial);serial+=1;used.add(name)
            first=tokens[candidates[0]][0]
            edits[first]=[f"({name})",lines[first]]
            for start in candidates[1:]:
                edits[tokens[start][0]]=["@"+name,"0;JMP"]
                for i in range(start+1,start+len(seq)):edits[tokens[i][0]]=[]
            for start in candidates:selected.update(range(start,start+len(seq)))
        if not edits:break
        lines=[l for i,old in enumerate(lines) for l in edits.get(i,[old])]
    return "\n".join(lines)+("\n" if source.endswith("\n") else "")
