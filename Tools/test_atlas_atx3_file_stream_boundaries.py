"""Isolated actual assembled bank-7 position arithmetic, not host I/O.

The fixture supplies already verified counters at DOS2Z_CHUNK; it never
claims native event or persistent storage acceptance. The untrusted length
must not overrun declared total. Mutations below prove unsigned carry and
upper bound checks are observable through the actual Hack instruction code.
"""
import argparse,hashlib,struct,json,random
from pathlib import Path
from unittest.mock import patch
from test_atlas_atx3_file_stream import builds
from test_atlas_atx3_file_stage import CPU
import atlas_atx3_file_stream as stream
from atlas_atx3_file_stream import BPOS,BEND,BTOTAL,BOP

def check(raw,l,pos,n,total):
    cpu=CPU(struct.unpack('<90112H',raw),l);cpu.sel=7
    for a,v in ((BPOS,pos),(BTOTAL,total)):
        cpu.ram[a:a+2]=[v&65535,v>>16]
    cpu.ram[stream.LENGTH]=n+2
    end=pos+n
    stop,_=cpu.execute('DOS2Z_CHUNK',('DOS2Z_SUBMIT',stream.LOCAL),limit=300)
    want=0<n<=510 and end<=total<=4194304
    assert stop==('DOS2Z_SUBMIT' if want else stream.LOCAL),(pos,n,total,stop)
    if want:
        got=cpu.ram[BEND]|cpu.ram[BEND+1]<<16
        assert got==end and cpu.ram[BOP]==2,(pos,n,total,got,end)
    assert (cpu.ram[BPOS]|cpu.ram[BPOS+1]<<16)==pos
    assert not cpu.mmio
    return want

def main():
    p=argparse.ArgumentParser();p.add_argument('--font',required=True,type=Path);p.add_argument('--report',type=Path);a=p.parse_args()
    raw,l,b=builds(a.font)
    cases=set()
    for pos in (0,1,32765,32767,32768,32769,65026,65534,65535,65536,65537,131070,4193794,4194303,4194304):
        for n in (0,1,2,255,257,509,510):
            for total in (pos,max(pos,pos+n-1),min(4194304,pos+n),4194304):
                if pos<=total<=4194304:cases.add((pos,n,total))
    r=random.Random(4516)
    for _ in range(750):
        pos=r.randrange(4194305);n=r.randrange(1,511)
        total=min(4194304,pos+r.randrange(0,1021));cases.add((pos,n,total))
    ok=sum(check(raw,l,*c) for c in sorted(cases))
    # Mutate generated ROM, rebuild and execute the same arithmetic test.
    # No production source changes or host fixture injection.
    old=stream.entry;mutations=[]
    for name,old_text,new_text,case in (
        ('omit-carry',f'@{BEND+1}\nM=M+1\n','',(65535,1,65536)),
        ('omit-end-bound',stream.le32(BEND,BTOTAL,'DOS2Z_END_BOUND',stream.LOCAL),'',(65000,510,65001)),
    ):
        def mutant():
            s=old();assert s.count(old_text)==1
            return s.replace(old_text,new_text,1)
        with patch.object(stream,'entry',mutant):
            rm,lm,_=builds(a.font)
        try:check(rm,lm,*case)
        except AssertionError:mutations.append(name)
        else:raise AssertionError(('mutation survived',name))
    report=dict(rom_sha=hashlib.sha256(raw).hexdigest(),cases=len(cases),accepted=ok,rejected=len(cases)-ok,mutations=mutations,scope='isolated assembled arithmetic; not media or host request')
    print('PASS DOS2z boundaries',report)
    if a.report:a.report.write_text(json.dumps(report,indent=2)+'\n')
if __name__=='__main__':main()
