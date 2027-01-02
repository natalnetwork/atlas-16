"""Execute real ATX guest assembly via independent classic Hack instruction oracle."""
from pathlib import Path
import tempfile, struct, random
from build_atlas_os_boot import build_boot
from hackasm import first_pass
from hack_ref import Hack
from atlas_program import run, ProgramError
from test_atlas_program import image

STATUS={"ATX_FORMAT":2,"ATX_STACK":3,"ATX_PC":4,"ATX_BUDGET":5,"ATX_OUTPUT":6}

class Guarded(Hack):
    def __init__(self):
        super().__init__()
        self.limit=4096
    def read(self,address):
        address &= 32767
        assert address in (44,131) or 4096<=address<self.limit or 9216<=address<9664, f"out of range read {address}"
        return super().read(address)
    def write(self,address,value):
        address &= 32767
        assert 9217<=address<9664, f"out of range write {address}"
        super().write(address,value)

def check(m,rom,labels,raw,size=None,fs_status=12,api=False):
    m.ram[44]=fs_status
    m.ram[131]=len(raw) if size is None else size
    packed=raw[:4096].ljust(4096,b"\x00")
    m.ram[4096:6144]=struct.unpack("<2048H",packed)
    m.limit=4096+(min(len(raw),4096)+1)//2
    m.ram[9216]=labels["KEY_POLL"]
    m.pc=labels["ATX_RUN"]
    before=m.ram[:]
    for _ in range(1200000):
        m.step(rom[m.pc])
        if m.pc==labels["KEY_POLL"]:break
    else: raise AssertionError("guest exceeded bounded instruction budget")
    assert m.ram[:9217]==before[:9217] and m.ram[9664:]==before[9664:]
    try:
        if fs_status!=12 or size is not None: raise ProgramError("ATX_FORMAT")
        expected=run(raw,api=api)
    except ProgramError as exc:
        assert m.ram[9217]==STATUS[exc.code],(exc.code,m.ram[9217],raw[:32])
        assert m.ram[9218:9221]==[0,0,0],"fault published result/length/steps"
    else:
        assert m.ram[9217:9221]==[1,expected.value,len(expected.output),expected.steps], (m.ram[9217:9221],expected)
        assert bytes(m.ram[9408:9408+len(expected.output)])==expected.output

def program_cases():
    cases=[image([(1,4660),(0,0)]), image([(15,63),(0,0)]),
           image([(1,65),(17,0),(1,10),(17,0),(1,7),(0,0)]),
           image([(1,1),(3,0),(1,2),(4,0),(2,0),(5,0),(0,0)]),
           image([(1,55),(16,63),(15,63),(0,0)]),image([(15,63),(0,0)]),
           image([(1,3),(16,63),(15,63),(1,1),(6,0),(3,0),(16,63),(14,9),(13,2),(15,63),(0,0)]),
           image([(1,1),(13,3),(0,0),(0,0)]),image([(1,0),(0,0),(0,0)],entry=1),
           image([(1,0xffff),(10,0),(0,0)]),
           image([(1,0xffff),(13,1019)]+[(1,0)]*1017+[(0,0)]),
           image([(1,1)]*64+[(2,0)]*63+[(0,0)]),
           image([(1,65),(17,0)]*256+[(1,0),(0,0)]),
           image([(1,65),(17,0)]*257+[(1,0),(0,0)]),
           image([(1,65),(17,0),(1,127),(17,0),(1,0),(0,0)]),
           image([(1,65),(17,0),(13,2)],budget=10),image([(13,0)]),
           image([(1,1)],budget=1),image([(1,1)]*65+[(0,0)]),
           image([(1,1)]*64+[(3,0),(0,0)]),
           image([(1,1),(1,2),(0,0)])]
    for op in [0,2,3,4,5,6,7,8,9,10,11,12,14,16,17]:cases.append(image([(op,0)]))
    rng=random.Random(16)
    vals=[0,1,32767,32768,65534,65535]+[rng.randrange(65536) for _ in range(12)]
    for op in (5,6,7,8,9,11,12):
        for a,b in zip(vals,reversed(vals)):cases.append(image([(1,a),(1,b),(op,0),(0,0)]))
    base=[(1,0),(0,0)]
    good=image(base)
    cases += [b"",good[:-1],good+b"\x00",image(base,magic=b"ATX2"),image(base,version=2),
              image(base,header=15),image(base,flags=1),image(base,count=3),
              image([],count=0),image(base,entry=2),image(base,budget=0),
              image(base,budget=4097),image([(1,0)]*1021),image(base+[(99,0)]),
              image(base+[(0,1)]),image(base+[(13,3)]),image(base+[(14,65535)]),
              image(base+[(15,64)]),image(base+[(16,64)]),image(base+[(17,1)]),
              image(base+[(65535,0)]),image(base+[(13,32768)]),
              image(base,entry=32768),image(base,budget=32768)]
    return cases

def main():
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument('--api',action='store_true');parser.add_argument('--control-flow-only',action='store_true');args=parser.parse_args();args.api=args.api or args.control_flow_only
    with tempfile.TemporaryDirectory() as td:
        build_boot(td,program=True,api=args.api)
        words=[int(line,16) for line in (Path(td)/"atlas_boot.hex").read_text().splitlines()]
        labels=first_pass((Path(td)/"atlas_boot.asm").read_text().splitlines())
        baseline=Path(td)/"baseline"
        build_boot(baseline,shell_dir=True)
        prior=[int(line,16) for line in (baseline/"atlas_boot.hex").read_text().splitlines()]
        assert len(prior)==9385 and words[:len(prior)]==prior and labels["ATX_RUN"]==len(prior)
        m=Guarded();m.ram[9217:9664]=[0xdead]*447
        cases=program_cases()
        if args.control_flow_only:
            from test_atlas_control_flow import success_cases,fault_cases
            from test_atlas_numeric_print import success_cases as numeric_cases
            from atlas_basic import compile_source as compile_basic
            from test_atlas_jack_sdk import success_cases as jack_cases,fault_cases as jack_faults
            cases=[raw for raw,_,_ in success_cases()+numeric_cases()+jack_cases()]+fault_cases()+jack_faults()+[compile_basic('X=0\nPRINT 42\nWHILE 1\n X=X+1\nWEND\nEXIT X')]
        elif args.api:
            from test_atlas_os_api import cases as api_cases,faults
            cases += [raw for raw,_,_ in api_cases()]+[raw for raw,_ in faults()]
            from test_atlas_basic import cases as basic_cases, division_fault_cases, for_fault_cases, array_fault_cases, compile_source
            for source,value,output in basic_cases():
                raw=compile_source(source)
                r=run(raw,api=True)
                assert (r.value,r.output)==(value,output)
                cases.append(raw)
            cases += [compile_source(source) for source in division_fault_cases()+for_fault_cases()+array_fault_cases()]
        for raw in cases:check(m,words,labels,raw,api=args.api)
        for size in (0,15,4097,32768,65535):check(m,words,labels,b"",size=size)
        for status in (0,9,11,13):check(m,words,labels,image([(1,0),(0,0)]),fs_status=status)
        # Repeated successful run after failures cannot observe past locals/output.
        check(m,words,labels,image([(15,63),(0,0)]))
        print(f"PASS {len(cases)+10} actual guest assembly scenarios; ROM {len(words)} words, bounded memory and publication")
if __name__=="__main__":main()
