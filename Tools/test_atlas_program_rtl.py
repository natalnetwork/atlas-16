"""Run actual assembled ATX1 guest on the real CPU RTL and bounded RAM fixture."""
from pathlib import Path
import tempfile, struct, shutil, subprocess, json, re, hashlib
from build_atlas_os_boot import build_boot
from hackasm import first_pass
from atlas_program import run, ProgramError
from test_atlas_program_guest import program_cases, STATUS
from test_atlas_program import image
ROOT=Path(__file__).resolve().parents[1]
def main():
    import argparse
    parser=argparse.ArgumentParser();parser.add_argument("--api",action="store_true");parser.add_argument("--basic-cycle-report",type=Path);parser.add_argument("--basic-mul-pair-report",type=Path);parser.add_argument("--basic-div-cycle-report",type=Path);parser.add_argument("--basic-for-cycle-report",type=Path);parser.add_argument("--basic-array-cycle-report",type=Path);parser.add_argument("--control-flow-only",action="store_true");parser.add_argument("--c-m11-only",action="store_true");parser.add_argument("--c-m11b-only",action="store_true");parser.add_argument("--c-m11c-only",action="store_true");parser.add_argument("--c-m11d-only",action="store_true");parser.add_argument("--c-m11e-only",action="store_true");parser.add_argument("--c-m11f-only",action="store_true");parser.add_argument("--c-m11g-only",action="store_true");parser.add_argument("--c-m11h-only",action="store_true");parser.add_argument("--cycle-report",type=Path);args=parser.parse_args();args.api=args.api or bool(args.basic_cycle_report or args.basic_mul_pair_report or args.basic_div_cycle_report or args.basic_for_cycle_report or args.basic_array_cycle_report) or args.control_flow_only or args.c_m11_only or args.c_m11b_only or args.c_m11c_only or args.c_m11d_only or args.c_m11e_only or args.c_m11f_only or args.c_m11g_only or args.c_m11h_only
    if args.cycle_report and not (args.c_m11f_only or args.c_m11g_only or args.c_m11h_only):parser.error("--cycle-report requires --c-m11f-only, --c-m11g-only or --c-m11h-only")
    profiles=[]
    iverilog=ROOT.parent/"toolchain/iverilog/usr"
    if iverilog.exists():
        libs=iverilog/"lib/x86_64-linux-gnu/ivl"
        cc=[str(iverilog/"bin/iverilog"),"-B",str(libs)]
        vm=[str(iverilog/"bin/vvp"),"-M",str(libs)]
    else:
        cc=[shutil.which("iverilog")];vm=[shutil.which("vvp")]
        if not cc[0] or not vm[0]:raise SystemExit("Install Icarus Verilog")
    with tempfile.TemporaryDirectory() as work:
        p=Path(work);build_boot(p,program=True,api=args.api)
        words=[int(line,16) for line in (p/"atlas_boot.hex").read_text().splitlines()]
        labels=first_pass((p/"atlas_boot.asm").read_text().splitlines())
        words[0:2]=[labels["ATX_RUN"],0xea87] # test reset trampoline @ATX_RUN; 0;JMP
        (p/"rtl-rom.hex").write_text("".join(f"{word:04x}\n" for word in words+[0]*(32768-len(words))))
        valid=image([(1,7),(0,0)])
        raw_cases=program_cases()
        if args.basic_cycle_report or args.basic_mul_pair_report or args.basic_div_cycle_report or args.basic_for_cycle_report or args.basic_array_cycle_report:
            from test_atlas_basic import multiplication_cases,division_cases,for_cases,array_cases,compile_source
            raw_cases=[]
            rows=array_cases() if args.basic_array_cycle_report else for_cases() if args.basic_for_cycle_report else division_cases() if args.basic_div_cycle_report else multiplication_cases()
            for source,value,output in rows:
                for optimized in (False,True) if args.basic_mul_pair_report else (bool(args.basic_div_cycle_report or args.basic_for_cycle_report or args.basic_array_cycle_report),):
                    raw=compile_source(source,optimize_mul=optimized);result=run(raw,api=True)
                    assert (result.value,result.output)==(value,output)
                    entry=dict(case=len(raw_cases),source=source,value=value,output=output.decode(),atx_instructions=(len(raw)-16)//4,atx_sha256=hashlib.sha256(raw).hexdigest())
                    if args.basic_mul_pair_report:entry['form']='optimized' if optimized else 'baseline'
                    profiles.append(entry)
                    raw_cases.append(raw)
        elif args.c_m11h_only:
            from test_atlas_c_m11h import success_cases,fault_cases,cw,pairs,corruptions,build,FORMS
            raw_cases=[build(source) for source,_,_ in success_cases()]
            raw_cases += [build(source) for source in fault_cases()]
            raw_cases += [raw for _,_,raw in corruptions()]+[build(cw('return 42;'))]
            for label,source,value,output in pairs():
                for form in FORMS:
                    raw=build(source,form);result=run(raw,api=True)
                    assert (result.value,result.output)==(value,output)
                    profiles.append(dict(case=len(raw_cases),form=form,label=label,value=value,
                        output=output.decode(),atx_instructions=(len(raw)-16)//4,atx_sha256=hashlib.sha256(raw).hexdigest()))
                    raw_cases.append(raw)
        elif args.c_m11g_only:
            from test_atlas_c_m11g import success_cases,fault_cases,cw,paired_cases,corrupted_return_case
            from atlas_c import compile_source
            raw_cases=[compile_source(source,shared_calls=True) for source,_,_ in success_cases()]
            raw_cases += [compile_source(source,shared_calls=True) for source in fault_cases()+[cw('return 42;')]]+[corrupted_return_case()]
            for n,source,value,output in paired_cases():
                for form,shared in [('inline',False),('shared',True)]:
                    raw=compile_source(source,shared_calls=shared);result=run(raw,api=True)
                    assert (result.value,result.output)==(value,output)
                    profiles.append(dict(case=len(raw_cases),form=form,input=n,value=value,
                        output=output.decode(),atx_instructions=(len(raw)-16)//4,atx_sha256=hashlib.sha256(raw).hexdigest()))
                    raw_cases.append(raw)
        elif args.c_m11f_only:
            from test_atlas_c_m11f import success_cases,fault_cases,cw,paired_cases
            from atlas_c import compile_source
            raw_cases=[compile_source(source) for source,_,_ in success_cases()]
            raw_cases += [compile_source(source) for source in fault_cases()+[cw('return 42;')]]
            for form,n,source,value,output in paired_cases():
                raw=compile_source(source);result=run(raw,api=True)
                assert (result.value,result.output)==(value,output)
                profiles.append(dict(case=len(raw_cases),form=form,input=n,value=value,
                    output=output.decode(),atx_instructions=(len(raw)-16)//4,atx_sha256=hashlib.sha256(raw).hexdigest()))
                raw_cases.append(raw)
        elif args.c_m11e_only:
            from test_atlas_c_m11e import success_cases,fault_cases,cw
            from atlas_c import compile_source
            raw_cases=[compile_source(source) for source,_,_ in success_cases()]
            raw_cases += [compile_source(source) for source in fault_cases()+[cw('return 42;')]]
        elif args.c_m11d_only:
            from test_atlas_c_m11d import success_cases,fault_cases,cw
            from atlas_c import compile_source
            raw_cases=[compile_source(source) for source,_,_ in success_cases()]
            raw_cases += [compile_source(source) for source in fault_cases()+[cw('return 42;')]]
        elif args.c_m11c_only:
            from test_atlas_c_m11c import success_cases,fault_cases,cw
            from atlas_c import compile_source
            raw_cases=[compile_source(source) for source,_,_ in success_cases()]
            raw_cases += [compile_source(source) for source in fault_cases()+[cw('return 42;')]]
        elif args.c_m11b_only:
            from test_atlas_c_m11b import success_cases
            from atlas_c import compile_source
            raw_cases=[compile_source(source) for source,_,_ in success_cases()]
        elif args.c_m11_only:
            from test_atlas_c_m11 import success_cases,cw
            from atlas_c import compile_source
            raw_cases=[compile_source(source) for source,_,_ in success_cases()]
            raw_cases += [compile_source(cw('atlasos_print_text("x"); for(;;){} return 0;'))]
        elif args.control_flow_only:
            from test_atlas_control_flow import success_cases,fault_cases
            from test_atlas_numeric_print import success_cases as numeric_cases
            from atlas_basic import compile_source as compile_basic
            from test_atlas_jack_sdk import success_cases as jack_cases,fault_cases as jack_faults
            raw_cases=[raw for raw,_,_ in success_cases()+numeric_cases()+jack_cases()]+fault_cases()+jack_faults()+[compile_basic('X=0\nPRINT 42\nWHILE 1\n X=X+1\nWEND\nEXIT X')]
        elif args.api:
            from test_atlas_os_api import cases as api_cases,faults
            raw_cases += [raw for raw,_,_ in api_cases()]+[raw for raw,_ in faults()]
            from test_atlas_basic import cases as basic_cases, division_fault_cases, for_fault_cases, array_fault_cases, compile_source
            for source,value,output in basic_cases():
                raw=compile_source(source)
                result=run(raw,api=True)
                assert (result.value,result.output)==(value,output)
                raw_cases.append(raw)
            raw_cases += [compile_source(source) for source in division_fault_cases()+for_fault_cases()+array_fault_cases()]
        cases=[(raw,len(raw),12) for raw in raw_cases]
        cases += [(b"",n,12) for n in (0,15,4097,32768,65535)]
        cases += [(valid,len(valid),s) for s in (0,9,11,13)]
        cases += [(image([(15,63),(0,0)]),24,12)]
        with (p/"atx.vec").open("w") as out:
            out.write(f"{len(cases)}\n")
            for raw,size,status in cases:
                raw_words=raw[:4096];raw_words+=b"\x00"*(len(raw_words)%2)
                data=struct.unpack(f"<{len(raw_words)//2}H",raw_words)
                try:
                    if size!=len(raw) or status!=12:raise ProgramError("ATX_FORMAT")
                    result=run(raw,api=args.api);expected=(1,result.value,len(result.output),result.steps);output=result.output
                except ProgramError as exc:
                    expected=(STATUS[exc.code],0,0,0);output=b""
                out.write(" ".join(map(str,(status,size,len(data),*expected)))+"\n")
                out.write(" ".join(f"{word:04x}" for word in data)+"\n")
                out.write(" ".join(f"{byte:04x}" for byte in output)+"\n")
        subprocess.run(cc+["-g2005-sv","-s","tb_atx_guest","-o",str(p/"tb"),str(ROOT/"Hardware/hack_cpu.sv"),str(ROOT/"Hardware/tb_atx_guest.sv")],check=True)
        cmd=vm+[str(p/"tb"),f"+rom={p/'rtl-rom.hex'}",f"+fixture={p/'atx.vec'}",f"+return_pc={labels['KEY_POLL']}"]
        profile_enabled=bool(args.cycle_report or args.basic_cycle_report or args.basic_mul_pair_report or args.basic_div_cycle_report or args.basic_for_cycle_report or args.basic_array_cycle_report or args.c_m11g_only or args.c_m11h_only)
        if profile_enabled:cmd.append("+profile")
        r=subprocess.run(cmd,check=True,timeout=300 if args.c_m11c_only or args.c_m11d_only or args.c_m11e_only or args.c_m11f_only or args.c_m11g_only or args.c_m11h_only else 120,capture_output=profile_enabled,text=True)
        if profile_enabled:
            print(r.stdout,end="");print(r.stderr,end="")
            parsed={int(i):(int(c),int(st),int(v),int(steps)) for i,c,st,v,steps in re.findall(r"PROFILE case=(\d+) clocks=(\d+) status=(\d+) value=(\d+) steps=(\d+)",r.stdout)}
            assert len(parsed)==len(cases)
            for entry in profiles:
                clocks,status,value,steps=parsed[entry["case"]]
                assert status==1 and value==entry["value"]
                entry.update(fixture_cpu_clocks=clocks,retired_instructions=clocks,atx_steps=steps)
            ledger=dict(domain="actual hack_cpu RTL with asynchronous RAM/ROM, no bus holds; entry trampoline to KEY_POLL; not synchronous whole-system or physical timing",rows=profiles)
            if args.c_m11h_only:
                fixed=ROOT/'Spec/atlas_c_010_cycle_pairs.json'
                assert ledger==json.loads(fixed.read_text()),'C10 fixed paired cycle ledger drift'
                for i in range(0,len(profiles),3):
                    inline,shared,fast=profiles[i:i+3]
                    assert shared['label']==fast['label']==inline['label']
                    assert fast['atx_instructions']<shared['atx_instructions'] and fast['atx_steps']<shared['atx_steps']
                    assert fast['fixture_cpu_clocks']<shared['fixture_cpu_clocks'],(shared,fast)
            if args.c_m11g_only:
                assert ledger==json.loads((ROOT/'Spec/atlas_c_09_cycle_pairs.json').read_text()),'C09 fixed paired cycle ledger drift'
            if args.cycle_report:args.cycle_report.write_text(json.dumps(ledger,indent=2)+"\n")
            if args.basic_cycle_report:args.basic_cycle_report.write_text(json.dumps(ledger,indent=2)+"\n")
            if args.basic_div_cycle_report:args.basic_div_cycle_report.write_text(json.dumps(ledger,indent=2)+"\n")
            if args.basic_for_cycle_report:args.basic_for_cycle_report.write_text(json.dumps(ledger,indent=2)+"\n")
            if args.basic_array_cycle_report:args.basic_array_cycle_report.write_text(json.dumps(ledger,indent=2)+"\n")
            if args.basic_mul_pair_report:
                for i in range(0,len(profiles),2):
                    slow,fast=profiles[i:i+2]
                    assert slow['source']==fast['source'] and slow['value']==fast['value'] and slow['output']==fast['output']
                    assert fast['atx_instructions']<slow['atx_instructions'] and fast['atx_steps']<slow['atx_steps'] and fast['fixture_cpu_clocks']<slow['fixture_cpu_clocks'],(slow,fast)
                args.basic_mul_pair_report.write_text(json.dumps(ledger,indent=2)+"\n")
if __name__=="__main__":main()
