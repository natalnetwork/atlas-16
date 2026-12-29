"""Exact partitioned SDK0.11 BASIC with verified synchronous overlay RTL."""
from pathlib import Path
import tempfile,subprocess,shutil,struct,json,argparse
from build_atlas_os_overlay_candidate import build
from test_atlas_native_basic_text import fixtures,num
from test_atlas_native_basic_for import cases,old_fixtures,expected_index
from hackasm import first_pass,second_pass
ROOT=Path(__file__).resolve().parents[1]
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("sdk",type=Path);p.add_argument("--font",type=Path,required=True);p.add_argument("--monitor-page",action="store_true");p.add_argument("--verilator",type=Path);p.add_argument("--basic-arrays",action="store_true");p.add_argument("--basic-strings",action="store_true");p.add_argument("--basic-slices",action="store_true");p.add_argument("--basic-compare",action="store_true");p.add_argument("--basic-input",action="store_true");p.add_argument("--basic-prompt",action="store_true");p.add_argument("--basic-mod",action="store_true");p.add_argument("--basic-string-input",action="store_true");p.add_argument("--basic-val",action="store_true");p.add_argument("--basic-str",action="store_true");p.add_argument("--basic-concat",action="store_true");p.add_argument("--basic-expr-common",action="store_true");p.add_argument("--basic-chr",action="store_true");a=p.parse_args()
    with tempfile.TemporaryDirectory() as td:
        target=Path(td)/"candidate";info=build(a.sdk,a.font,target,desktop_shell=a.monitor_page,monitor_page=a.monitor_page,basic_arrays=a.basic_arrays,basic_strings=a.basic_strings,editor_test=a.basic_slices,basic_slices=a.basic_slices,basic_compare=a.basic_compare,basic_input=a.basic_input,basic_prompt=a.basic_prompt,basic_mod=a.basic_mod,basic_string_input=a.basic_string_input,basic_val=a.basic_val,basic_str=a.basic_str,basic_concat=a.basic_concat,basic_expr_common=a.basic_expr_common,basic_chr=a.basic_chr)
        labels=json.loads((target/"labels.json").read_text())
        data=(target/"instruction_store.rom16le").read_bytes()
        rom=list(struct.unpack(f"<{len(data)//2}H",data))
        gate=info["common_linked_words"];ret=gate+16
        assert labels["BASIC_CONTROL"][0]==1
        entry=labels["BASIC_CONTROL"][1]
        source=f"@9998\nM=D\n@1\nD=A\n@25760\nM=D\nD=M\n@1\nD=D-A\n@{labels['FAIL'][1]}\nD;JNE\n@9998\nD=M\nM=0\n@{entry}\n0;JMP\n@{ret}\n0;JMP"
        code=[int(w,2) for w in second_pass(source.splitlines(),first_pass(source.splitlines()))]
        assert len(code)==18 and ret+2<24576 and all(w==0 for w in rom[gate:gate+len(code)])
        rom[:2]=[gate,0xea87];rom[gate:gate+len(code)]=code
        t=Path(td);(t/"rom.hex").write_text("".join(f"{w:04x}\n" for w in rom))
        rows=[(s,2048,st,res,outs,err) for s,st,res,outs,err in fixtures()]
        if a.basic_arrays:
            from test_atlas_native_basic_arrays import fixtures as array_cases
            rows += [(s,2048,st,res,outs,err) for s,st,res,outs,err in array_cases()]
        if a.basic_strings:
            from test_atlas_native_basic_strings import fixtures as string_cases
            rows += [(s,2048,st,res,outs,err) for s,st,res,outs,err in string_cases()]
        if a.basic_slices:
            from test_atlas_native_basic_slices import fixtures as slice_cases
            rows += [(s,2048,st,res,outs,err) for s,st,res,outs,err in slice_cases()]
        if a.basic_compare:
            from test_atlas_native_basic_string_compare import fixtures as compare_cases
            rows += [(s,2048,st,res,outs,err) for s,st,res,outs,err in compare_cases()]
        if a.basic_mod:
            from test_atlas_native_basic_mod import fixtures as mod_cases
            rows += [(s,2048,st,res,outs,err) for s,st,res,outs,err in mod_cases()]
        if a.basic_val:
            from test_atlas_native_basic_val import fixtures as val_cases
            rows += [(s,2048,st,res,outs,err) for s,st,res,outs,err in val_cases()]
        if a.basic_str:
            from test_atlas_native_basic_str import fixtures as str_cases
            rows += [(s,2048,st,res,outs,err) for s,st,res,outs,err in str_cases()]
        if a.basic_concat:
            from test_atlas_native_basic_concat import fixtures as concat_cases
            rows += [(s,2048,st,res,outs,err) for s,st,res,outs,err in concat_cases()]
        if a.basic_chr:
            from test_atlas_native_basic_chr import fixtures as chr_cases
            rows += [(s,2048,st,res,outs,err) for s,st,res,outs,err in chr_cases()]
        ntext=len(rows);prior=cases()
        rows += [(s,b,st,res,[num(v) for v in outs],err) for s,b,st,res,outs,err in prior+old_fixtures()]
        def words(a):return " ".join(f"{w:04x}" for w in a)+"\n"
        with (t/"vectors").open("w") as f:
            f.write(f"{len(rows)}\n")
            for i,(s,budget,st,res,outs,err) in enumerate(rows):
                idx=(expected_index(s) if i>=ntext+len(prior) and 1<=budget<=8192 else None) or []
                f.write(f"{len(s)} {budget} {st} {res} {len(outs)} {err} {len(idx)}\n"+words(list(map(ord,s[:2048])))+words([o[0] for o in outs])+words([o[1] for o in outs])+words(idx))
        tool=ROOT.parent/"toolchain/iverilog/usr";lib=tool/"lib/x86_64-linux-gnu/ivl"
        cc=[str(tool/"bin/iverilog"),"-B",str(lib)] if tool.exists() else [shutil.which("iverilog")]
        vv=[str(tool/"bin/vvp"),"-M",str(lib)] if tool.exists() else [shutil.which("vvp")]
        sources=[str(ROOT/"Hardware"/name) for name in ("hack_cpu.sv","atlas_instruction_overlay.sv","tb_atlas_overlay_native_basic.sv")]
        args=[f"+rom={t/'rom.hex'}",f"+fixture={t/'vectors'}",f"+return_pc={ret}",f"+gate={gate}"]
        if a.verilator:
            subprocess.run([str(a.verilator.resolve()),"--binary","--timing","-Wno-fatal","--top-module","tb_atlas_overlay_native_basic",
                f"-GPAGE_COUNT={info['published_pages']}",f"-GARRAY_TEST={int(a.basic_arrays)}",f"-GSTRING_TEST={int(a.basic_strings)}",f"-GSLICE_TEST={int(a.basic_slices)}",f"-GCOMPARE_TEST={int(a.basic_compare)}",f"-GINPUT_TEST={int(a.basic_input)}",f"-GPROMPT_TEST={int(a.basic_prompt)}",f"-GMOD_TEST={int(a.basic_mod)}",f"-GSTRING_INPUT_TEST={int(a.basic_string_input)}",f"-GVAL_TEST={int(a.basic_val)}",f"-GCONCAT_TEST={int(a.basic_concat)}","--Mdir",str(t/"obj"),"-j","2",*sources],
                check=True,timeout=300)
            subprocess.run([str(t/"obj"/"Vtb_atlas_overlay_native_basic"),*args],check=True,timeout=600)
        else:
            subprocess.run(cc+["-g2012","-s","tb_atlas_overlay_native_basic",f"-Ptb_atlas_overlay_native_basic.PAGE_COUNT={info['published_pages']}",f"-Ptb_atlas_overlay_native_basic.ARRAY_TEST={int(a.basic_arrays)}",f"-Ptb_atlas_overlay_native_basic.STRING_TEST={int(a.basic_strings)}",f"-Ptb_atlas_overlay_native_basic.SLICE_TEST={int(a.basic_slices)}",f"-Ptb_atlas_overlay_native_basic.COMPARE_TEST={int(a.basic_compare)}",f"-Ptb_atlas_overlay_native_basic.INPUT_TEST={int(a.basic_input)}",f"-Ptb_atlas_overlay_native_basic.PROMPT_TEST={int(a.basic_prompt)}",f"-Ptb_atlas_overlay_native_basic.MOD_TEST={int(a.basic_mod)}",f"-Ptb_atlas_overlay_native_basic.STRING_INPUT_TEST={int(a.basic_string_input)}",f"-Ptb_atlas_overlay_native_basic.VAL_TEST={int(a.basic_val)}",f"-Ptb_atlas_overlay_native_basic.CONCAT_TEST={int(a.basic_concat)}","-o",str(t/"tb"),*sources],check=True)
            subprocess.run(vv+[str(t/"tb"),*args],check=True,timeout=600)
if __name__=="__main__":main()
