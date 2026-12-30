#!/usr/bin/env python3
"""Offline candidate: partition the exact SDK0.11 source, not a board image.

Common: original boot/OS/renderers. Page0: editor services, Page1: native
BASIC. All cross-page symbolic transfers must be direct jumps; replace
with verified common gates preserving D. Same-page and common targets
remain near. This is a trusted source partition experiment, not a
general proof of indirect call safety or a new released SDK.
"""
import argparse,base64,json,re,struct,sys,tempfile,zipfile
from pathlib import Path
from build_atlas_os_boot import build_boot
from build_sdk_boot_payload import read_sdk
from atlas_instruction_linker import link
from atlas_instruction_image import sha,verify_image
from hackasm import first_pass,second_pass,strip_line,PREDEFINED,DECIMAL
ROOT=Path(__file__).resolve().parents[1]
SDK_SHA="7b8aad32c1f279b16b81ee1f4c47e8bcaa988f53681b19113b60c6b22a14c435"
SELECTOR=25760 # fixture only, not canonical MMIO
SCRATCH=9998  # reserved for candidate gate (no direct old source reference)

def partition(source,*,extended=False,monitor_page=False,basic_expr_common=False,extra_common=None,extra_page=None,extra_monitor=None,profile=4,extra_pages=None):
    # Explicit profile only: never infer a wider store from source size.
    # The legacy profile has exactly its previous layout and report.
    from atlas_instruction_image import require_profile
    require_profile(profile)
    if profile==4 and extra_pages is not None:raise ValueError("extra pages require explicit eight-bank profile")
    if profile==8 and (type(extra_pages) not in (list,tuple) or len(extra_pages)!=4 or extra_page is None):
        raise ValueError("eight-bank OS profile requires four explicit additional source pages")
    tokens=[strip_line(s).replace(" ","") for s in source.splitlines() if strip_line(s)]
    a=tokens.index("(SHELL_BASIC_USAGE)");b=tokens.index("(SETUP_LOAD)")
    parts=[tokens[:a],tokens[b:],tokens[a:b]] # common, editor, BASIC
    if monitor_page:
        assert extended
        x=parts[0].index("(MON_ASSEMBLE)")
        y=parts[0].index("(SHELL_BEEP)")
        monitor=parts[0][x:y]
        assert parts[0][x-1]=="0;JMP" and monitor[-1]=="0;JMP"
        parts[0]=parts[0][:x]+parts[0][y:]
        parts.append(monitor)
    if basic_expr_common:
        if not (extended and monitor_page):raise ValueError("common expression requires three-page candidate")
        x=parts[2].index("(BASIC_EXPR)")
        expr=parts[2][x:]
        # Move the whole expression evaluator, not an arbitrary suffix.
        # Its caller stays in BASIC page1; common execution does not
        # change the selector, so indirect return addresses remain valid.
        assert parts[2][x-1]=="0;JMP" and expr[-1]=="0;JMP"
        parts[2]=parts[2][:x]
        parts[0]+=expr
    if (extra_common is None)!=(extra_page is None):
        raise ValueError("paired extra common and fourth page required")
    if extra_page is not None:
        if not (extended and monitor_page and basic_expr_common):
            raise ValueError("fourth page requires explicit three-page profile")
        def tokenize(text):
            return [strip_line(s).replace(" ","") for s in text.splitlines() if strip_line(s)]
        parts[0]+=tokenize(extra_common)
        parts.append(tokenize(extra_page))
    if extra_monitor is not None:
        if not (extended and monitor_page and basic_expr_common and extra_page is not None):
            raise ValueError("extended monitor code requires explicit four-page profile")
        # Page2 is the monitor page, not a dynamic return address.
        parts[3]+=tokenize(extra_monitor)
    if profile==8:
        assert len(parts)==5
        parts.extend([strip_line(s).replace(" ","") for s in page.splitlines() if strip_line(s)] for page in extra_pages)
    assert all(p and p[-1]=="0;JMP" for p in parts),"segment fallthrough"
    labels={}
    counts=[]
    for group,part in enumerate(parts):
        symbols=first_pass(part);pc=sum(not w.startswith("(") for w in part);counts.append(pc)
        for k,v in symbols.items():
            if k not in PREDEFINED:
                if k in labels:raise ValueError("duplicate cross-segment label")
                labels[k]=(group,v)
    if not extended:assert counts==[24009,4874,3845],counts
    gates={};sites=[]
    for group,part in enumerate(parts):
        for i,t in enumerate(part):
            if not t.startswith("@"):continue
            name=t[1:]
            if DECIMAL.fullmatch(name):
                if i+1<len(part) and ";" in part[i+1]:raise ValueError("untyped numeric jump in source")
                continue
            if name in PREDEFINED:continue
            if name not in labels:raise ValueError("unresolved original label "+name)
            dest=labels[name][0]
            if dest in (0,group):continue
            if i+1==len(part) or ";" not in part[i+1]:
                raise ValueError("cross-page reference is not direct branch: "+name)
            gate="OVERLAY_GATE_"+name
            gates[gate]=(dest-1,name);part[i]="@"+gate
            sites.append((group,name,part[i+1]))
    for part in parts:part.extend(["@FAIL","0;JMP"])
    common="\n".join(parts[0])+"\n";pages=["\n".join(p)+"\n" for p in parts[1:]]
    image,meta,locations=link(common,pages,gates,SELECTOR,"FAIL",preserve_d_scratch=SCRATCH,profile=profile)
    assert verify_image(image,meta,meta["image_sha256"],profile=profile)==meta
    for name,(segment,pc) in labels.items():
        assert locations[name]==([None,pc] if segment==0 else [segment-1,24576+pc])
    gate_addresses=sorted(locations[g][1] for g in gates)
    report={
        "base_legacy_words":32728,"common_original_words":counts[0],
        "unbanked_candidate_words":sum(counts),
        "common_linked_words":counts[0]+2+16*len(gates),
        "page0_words":counts[1]+2,"page1_words":counts[2]+2,
        "free_overlay_words":len(counts[1:])*8192-sum(counts[1:])-2*len(counts[1:]),
        "published_pages":len(parts)-1,"gate_count":len(gates),"redirected_sites":len(sites),
        "selector_fixture":SELECTOR,"gate_scratch_candidate":SCRATCH,
        "physical_access_allowed":False
    }
    if monitor_page:report["page2_words"]=counts[3]+2
    if extra_page is not None:report["page3_words"]=counts[4]+2
    if profile==8:
        for p in range(4,8):report[f"page{p}_words"]=counts[p+1]+2
        report["instruction_profile"]=8
    if basic_expr_common:report["native_basic_expr_common"]=True
    return image,meta,locations,report,gate_addresses

def test_html(html,image,addresses,*,fast_raster=False):
    words=list(struct.unpack(f"<{len(image)//2}H",image))
    rom=re.findall(r"const ROM=(\[[\d,]+\]);",html)
    if len(rom)!=1:raise ValueError("expected exact SDK ROM literal")
    html=html.replace("const ROM="+rom[0]+";","const ROM="+json.dumps(words[:32768],separators=(",",":"))+";",1)
    anchor="root.AtlasDesktopRuntime={AtlasDesktopCPU,render};\n})(globalThis);"
    if html.count(anchor)!=1:raise ValueError("runtime class anchor drift")
    code=(ROOT/"Software/simulator/instruction_overlay_core.js").read_text()
    model=anchor+"\n"+code+f"\nglobalThis.AtlasDesktopRuntime.AtlasDesktopCPU=globalThis.AtlasInstructionOverlay.bankedDesktop({json.dumps(words,separators=(',',':'))},{SELECTOR},{SCRATCH},{json.dumps(addresses)});\n"
    if fast_raster:model+="\n"+(ROOT/"Software/simulator/native_desktop_fast_raster.js").read_text()+"\n"
    return html.replace(anchor,model,1).replace("Runtime 0.17 Preview","Banked ROM experiment (functional model; not released)")

def build(sdk,font,output,*,desktop_shell=False,monitor_page=False,basic_arrays=False,basic_strings=False,editor_test=False,basic_slices=False,basic_compare=False,basic_input=False,basic_prompt=False,basic_mod=False,basic_string_input=False,basic_val=False,basic_str=False,basic_concat=False,basic_expr_common=False,basic_chr=False,browser_app_preview=False,browser_app_strings=False,browser_app_diagnostics=False,browser_app_slices=False,browser_app_conversion=False,browser_app_compare=False,browser_app_concat=False,browser_app_mod=False,browser_app_case=False):
    if browser_app_case and not browser_app_mod:raise ValueError("APP case requires SDK0.31 MOD")
    if browser_app_mod and not browser_app_concat:raise ValueError("APP MOD requires SDK0.30 concat")
    if browser_app_concat and not browser_app_compare:raise ValueError("APP concatenation requires SDK0.29 compare")
    if browser_app_compare and not browser_app_conversion:raise ValueError("APP compare requires SDK0.28 conversion")
    if browser_app_conversion and not browser_app_slices:raise ValueError("APP conversion requires SDK0.27 slices")
    if browser_app_slices and not browser_app_diagnostics:raise ValueError("APP slices requires SDK0.26 diagnostics")
    if browser_app_diagnostics and not browser_app_strings:raise ValueError("APP diagnostics requires SDK0.25 strings")
    if browser_app_strings and not browser_app_preview:raise ValueError("APP strings requires SDK0.24 preview")
    if browser_app_preview and not basic_chr:raise ValueError("APP preview requires SDK0.23 candidate")
    if basic_chr and not basic_expr_common:raise ValueError("CHR$ requires common expression candidate")
    if basic_expr_common and not basic_concat:raise ValueError("common expression requires SDK0.22 candidate")
    if basic_concat and not basic_str:raise ValueError("concat requires SDK0.21 profile")
    if basic_str and not basic_val:raise ValueError("STR$ requires SDK0.20 profile")
    if basic_val and not basic_string_input:raise ValueError("VAL requires SDK0.19 profile")
    if basic_string_input and not basic_mod:raise ValueError("string INPUT requires SDK0.18 profile")
    if basic_mod and not basic_prompt:raise ValueError("MOD requires SDK0.17 profile")
    if basic_prompt and not basic_input:raise ValueError("literal prompt requires SDK0.16 profile")
    if basic_input and not basic_compare:raise ValueError("INPUT requires SDK0.15 profile")
    if basic_compare and not basic_slices:raise ValueError('string relations require SDK0.14 profile')
    if basic_slices and not (basic_strings and editor_test):raise ValueError('slices require SDK0.13 direct-test candidate')
    if editor_test and not basic_strings:raise ValueError('editor direct test requires SDK0.13 candidate')
    if basic_strings and not basic_arrays:raise ValueError('strings require array candidate')
    if basic_arrays and not (desktop_shell and monitor_page):raise ValueError('arrays require opt-in three-page candidate')
    if monitor_page and not desktop_shell:raise ValueError('monitor page requires opt-in desktop candidate')
    expected,raw,disk,info=read_sdk(sdk,SDK_SHA)
    with tempfile.TemporaryDirectory() as td:
        tmp=Path(td)
        base=build_boot(tmp,desktop_font=font.resolve(),desktop_pointer=True,desktop_cursor=True,
            desktop_compact=True,cursor_compact=True,scene_compact=True,shell_compact=True,
            sound_test=True,monitor_import=True,app_text=True,app_gui=True,native_basic=True,native_editor_services=True,
            native_basic_division=True,shell_key_match=True,native_basic_compact=True,native_editor_open=True,
            native_basic_unpack_safe=True,rom_tail_merge=True,native_basic_for=True,native_basic_text=True,native_writer=True)
        words=[int(w,16) for w in (tmp/"atlas_boot.hex").read_text().splitlines()]
        assert words==expected and base["rom_words"]==32728,"source does not reproduce exact delivered ROM"
        if desktop_shell:
            extension=tmp/"desktop"
            build_boot(extension,desktop_font=font.resolve(),desktop_pointer=True,desktop_cursor=True,
                desktop_compact=True,cursor_compact=True,scene_compact=True,shell_compact=True,
                sound_test=True,monitor_import=True,app_text=True,app_gui=True,native_basic=True,native_editor_services=True,
                native_basic_division=True,shell_key_match=True,native_basic_compact=True,native_editor_open=True,
                native_basic_unpack_safe=True,rom_tail_merge=True,native_basic_for=True,native_basic_text=True,native_writer=True,
                desktop_launcher_history=True,source_only=True,fast_glyph=True,native_basic_arrays=basic_arrays,native_basic_strings=basic_strings,native_basic_slices=basic_slices,native_basic_string_compare=basic_compare,native_basic_input=basic_input,native_basic_input_prompt=basic_prompt,native_basic_mod=basic_mod,native_basic_string_input=basic_string_input,native_basic_val=basic_val,native_basic_str=basic_str,native_basic_concat=basic_concat,native_basic_chr=basic_chr)
            image,manifest,labels,report,gates=partition((extension/"atlas_boot.asm").read_text(),extended=True,monitor_page=monitor_page,basic_expr_common=basic_expr_common)
        else:image,manifest,labels,report,gates=partition((tmp/"atlas_boot.asm").read_text())
    with zipfile.ZipFile(sdk) as z:
        html=z.read(info["profile"]+"/Atlas16-Native-Editor-Runtime-0.17.html").decode()
    model=test_html(html,image,gates,fast_raster=desktop_shell)
    disk_name="APPS11.IMG"
    if desktop_shell:
        from atlas_desktop_launcher_history import browser_patch
        from atlas_edit_app import editor_image
        from atlas_atx3_gui_font import encode_font
        from atlas_graphics_font import import_font
        from atlasfs import parse_image,build_image
        resources={e.name:e.data for e in parse_image(disk).entries}
        writer=editor_image(writer=True,seeded=True,writer_fonts=True)
        resources["WRITER.ATX"]=writer
        for name,filename,pin in (
            ("MONO.FNT","FreeMono.ttf","00447c497bde729f21fc1399d187fe4614f8b45877f5c6009d2ab920e49d5334"),
            ("SERIF.FNT","FreeSerif.ttf","b39d2bcde19222a3513d6e16cbce06a9addf3bdaaa929c0afe06433703ec3552")
        ):
            resource=encode_font(import_font(font.resolve().parent/filename,size=14,codepoints=range(32,127)))
            if sha(resource)!=pin:raise ValueError("additional font does not match pinned AFN1")
            resources[name]=resource
        if basic_arrays:
            resources["ARRAY.BAS"]=(ROOT/"Software/sdk/ARRAY.BAS").read_bytes()
            resources["ARRERR.BAS"]=(ROOT/"Software/sdk/ARRERR.BAS").read_bytes()
        if basic_strings:
            resources["STRINGS.BAS"]=(ROOT/"Software/sdk/STRINGS.BAS").read_bytes()
            resources["STRERR.BAS"]=(ROOT/"Software/sdk/STRERR.BAS").read_bytes()
            from atlas_editor_setup_pack import build_files
            profile="atlas_edit_languages_sdk23.json" if basic_chr else "atlas_edit_languages_sdk21.json" if basic_str else "atlas_edit_languages_sdk20.json" if basic_val else "atlas_edit_languages_sdk18.json" if basic_mod else "atlas_edit_languages_sdk16.json" if basic_input else "atlas_edit_languages_sdk14.json" if basic_slices else "atlas_edit_languages.json"
            setup=build_files(json.loads((ROOT/"Software/apps"/profile).read_text()),resident=True)
            for name,data in setup.items():
                if name in ("BASIC.ASP","L1.ASP"):resources[name]=data
                elif resources[name]!=data:raise ValueError("unexpected other editor profile drift")
        if basic_slices:
            for name in ("SLICE.BAS","SLERR.BAS"):resources[name]=(ROOT/"Software/sdk"/name).read_bytes()
        if basic_compare:
            for name in ("CMP.BAS","CMPERR.BAS"):resources[name]=(ROOT/"Software/sdk"/name).read_bytes()
        if basic_input:
            for name in ("INPUT.BAS","INERR.BAS"):resources[name]=(ROOT/"Software/sdk"/name).read_bytes()
        if basic_prompt:
            for name in ("PROMPT.BAS","PRMERR.BAS"):resources[name]=(ROOT/"Software/sdk"/name).read_bytes()
        if basic_mod:
            for name in ("MOD.BAS","MODERR.BAS"):resources[name]=(ROOT/"Software/sdk"/name).read_bytes()
        if basic_string_input:
            for name in ("STRIN.BAS","SIEMPTY.BAS","SICAP.BAS"):resources[name]=(ROOT/"Software/sdk"/name).read_bytes()
        if basic_val:
            for name in ("VAL.BAS","VALERR.BAS"):resources[name]=(ROOT/"Software/sdk"/name).read_bytes()
        if basic_str:
            for name in ("STR.BAS","STRCAP.BAS"):resources[name]=(ROOT/"Software/sdk"/name).read_bytes()
        if basic_concat:
            for name in ("CONCAT.BAS","CONCAP.BAS"):resources[name]=(ROOT/"Software/sdk"/name).read_bytes()
        if basic_chr:
            for name in ("CHR.BAS","CHRERR.BAS"):resources[name]=(ROOT/"Software/sdk"/name).read_bytes()
        if browser_app_preview:
            for name in ("COUNTER.BAS","BUFFER.BAS","ARITH.BAS","GUIHELLO.BAS","APPBAD.BAS"):
                resources[name]=(ROOT/"Software/sdk"/name).read_bytes()
        if browser_app_strings:
            source=(ROOT/"Software/sdk/TEXTIN.BAS").read_bytes()
            sys.path.insert(0,str(ROOT/"Software/sdk"))
            from atlas_basic_app import compile_app
            resources["TEXTIN.BAS"]=source
            resources["TEXTIN.ATX"]=compile_app(source.decode("ascii"))
        if browser_app_slices:
            source=(ROOT/"Software/sdk/LINEEDIT.BAS").read_bytes()
            resources["LINEEDIT.BAS"]=source
            resources["LINEEDIT.ATX"]=compile_app(source.decode("ascii"))
        if browser_app_conversion:
            source=(ROOT/"Software/sdk/NUMFIELD.BAS").read_bytes()
            resources["NUMFIELD.BAS"]=source
            resources["NUMFIELD.ATX"]=compile_app(source.decode("ascii"))
        if browser_app_compare:
            source=(ROOT/"Software/sdk/MATCH.BAS").read_bytes()
            resources["MATCH.BAS"]=source
            resources["MATCH.ATX"]=compile_app(source.decode("ascii"))
        if browser_app_concat:
            source=(ROOT/"Software/sdk/GREET.BAS").read_bytes()
            resources["GREET.BAS"]=source
            resources["GREET.ATX"]=compile_app(source.decode("ascii"))
        if browser_app_mod:
            source=(ROOT/"Software/sdk/CYCLE.BAS").read_bytes()
            resources["CYCLE.BAS"]=source
            resources["CYCLE.ATX"]=compile_app(source.decode("ascii"))
        if browser_app_case:
            source=(ROOT/"Software/sdk/CASECHK.BAS").read_bytes()
            resources["CASECHK.BAS"]=source
            resources["CASECHK.ATX"]=compile_app(source.decode("ascii"))
        disk=build_image(resources);disk_name="APPS32.IMG" if browser_app_case else "APPS31.IMG" if browser_app_mod else "APPS30.IMG" if browser_app_concat else "APPS29.IMG" if browser_app_compare else "APPS28.IMG" if browser_app_conversion else "APPS27.IMG" if browser_app_slices else "APPS25.IMG" if browser_app_strings else "APPS24.IMG" if browser_app_preview else "APPS23.IMG" if basic_chr else "APPS22.IMG" if basic_concat else "APPS21.IMG" if basic_str else "APPS20.IMG" if basic_val else "APPS19.IMG" if basic_string_input else "APPS18.IMG" if basic_mod else "APPS17.IMG" if basic_prompt else "APPS16.IMG" if basic_input else "APPS15.IMG" if basic_compare else "APPS14.IMG" if basic_slices else "APPS13.IMG" if basic_arrays else "APPS12.IMG"
        pattern=r'const DEMO=Uint8Array.from\(atob\("([A-Za-z0-9+/=]+)"\)'
        model,n=re.subn(pattern,lambda _: 'const DEMO=Uint8Array.from(atob("'+base64.b64encode(disk).decode()+'")',model,count=1)
        if n!=1:raise ValueError("candidate embedded disk anchor")
        writer_words=list(struct.unpack(f"<{len(writer)//2}H",writer))
        model,n=re.subn(r"const WRITER_CODE=\[[\d,]+\];","const WRITER_CODE="+json.dumps(writer_words,separators=(",",":"))+";",model,count=1)
        if n!=1:raise ValueError("candidate Writer identity anchor")
        model=browser_patch(model.replace("APPS11","APPS12"))
        if basic_arrays:
            model=model.replace("APPS12","APPS13").replace("0.18 (SDK 0.12 banked emulator preview)","0.19 (SDK 0.13 banked emulator preview)")
            report["native_basic_arrays"]=True
        if editor_test:
            # Replace just the old exported API with the checked small single-file constructor.
            old='const api=Object.freeze({parse,copyWithText});'
            new='function singleText(name,text){return copyWithText(build(new Map()),name,text);}\n    const api=Object.freeze({parse,copyWithText,singleText});'
            if model.count(old)!=1:raise ValueError("AtlasFS copy API anchor")
            model=model.replace(old,new,1)
            from atlas_desktop_launcher_history import once
            post=labels["SHELL_POST_CHAR"];entry=labels["SHELL_BASIC"]
            assert post[0] is None and entry[0]==1
            module=(ROOT/"Software/simulator"/("atlas_basic_editor_input_test.js" if basic_input else "atlas_basic_editor_test.js")).read_text()
            ui=(ROOT/"Software/simulator"/("atlas_basic_editor_input_ui.js" if basic_input else "atlas_basic_editor_test_ui.js")).read_text()
            if basic_string_input:
                module=once(module,'target:String.fromCharCode(65+guest.mem[5848]),transcript,steps','target:String.fromCharCode(65+guest.mem[5848])+(guest.mem[5877]===1?"$":""),stringInput:guest.mem[5877]===1,transcript,steps')
                ui=once(ui,'input:({target,transcript})','input:({target,transcript,stringInput})')
                ui=once(ui,'status.textContent="INPUT "+target+" · wartet auf eine Zahl";','status.textContent="INPUT "+target+(stringInput?" · wartet auf Text":" · wartet auf eine Zahl");')
            profile=json.dumps({"postChar":post[1],"basicEntry":entry})
            model=once(model,'function nativeDocumentKind(){',module+"\nconst BASIC_TEST_PROFILE="+profile+";\n"+ui+'\nfunction nativeDocumentKind(){')
            model=once(model,'$("copyEditorImage").disabled=!editorImageReady();','$("copyEditorImage").disabled=!editorImageReady();updateBasicTestControls();')
            controls='<div class="controls"><button id="testBasic" disabled>BASIC testen</button><button id="cancelBasicTest" disabled>Abbrechen</button><span id="basicTestStatus" class="muted" aria-live="polite"></span></div><pre id="basicTestOutput" hidden style="white-space:pre-wrap;max-height:22rem;overflow:auto;background:#111b38;color:#ffe46b;padding:12px;border-radius:4px"></pre>'
            if basic_input:
                controls+='<div id="basicInputRow" class="controls" style="display:none" hidden><label for="basicInputValue">BASIC INPUT (Zahl)</label><input id="basicInputValue" type="text" inputmode="text" disabled aria-label="BASIC Eingabe"><button id="basicInputSubmit" disabled>Übernehmen ↵</button><button id="basicInputCancel" disabled>Programm abbrechen (Esc)</button></div>'
            if basic_string_input:controls=once(controls,"BASIC INPUT (Zahl)","BASIC INPUT (Text/Zahl)")
            model=once(model,'<div class="controls"><input id="editorImageName"',controls+'<div class="controls"><input id="editorImageName"')
            report["editor_test"]=True
        if basic_strings:report["native_basic_strings"]=True
        if basic_slices:
            model=model.replace("APPS13","APPS14").replace("0.19 (SDK 0.13 banked emulator preview)","0.20 (SDK 0.14 banked emulator preview)")
            report["native_basic_slices"]=True
        if basic_compare:
            model=model.replace("APPS14","APPS15").replace("0.20 (SDK 0.14 banked emulator preview)","0.21 (SDK 0.15 banked emulator preview)")
            report["native_basic_string_compare"]=True
        if basic_input:
            model=model.replace("APPS15","APPS16").replace("0.21 (SDK 0.15 banked emulator preview)","0.22 (SDK 0.16 banked emulator preview)")
            # Primary shell controls explicitly announce the guest input state
            # and never route values through the command field or host evaluator.
            model=once(model,'cpu.mem[155]===0?"Startet":"Arbeitet ("+cpu.mem[155]+")"','cpu.mem[155]===0?"Startet":cpu.mem[155]===19?"BASIC INPUT · Zahl am Bildschirm eingeben":"Arbeitet ("+cpu.mem[155]+")"')
            model=once(model,'updateMonitorImportControls();$("exportEditor").disabled','updateMonitorImportControls();if(cpu.mem[155]===19)$("command").disabled=true;$("exportEditor").disabled')
            model=once(model,'BASIC COUNT.BAS\nBASIC BAD.BAS','BASIC COUNT.BAS\nBASIC INPUT.BAS\nBASIC BAD.BAS')
            model=once(model,'BASIC NAME.BAS interpretiert die begrenzte Quelltextsprache mit PRINT-Textliteralen mit WHILE,','BASIC NAME.BAS interpretiert die Quelltextsprache mit PRINT, INPUT für eine Zahl am Bildschirm, WHILE,')
            # A native prompt flush can take longer than a browser key press.
            # Queue actual key codes, acknowledge one-by-one via the existing
            # HAL event handshake; drop type-ahead after Enter/Escape.
            model=once(model,'if(keyPhase===0&&!queue.length&&appInput.length&&cpu.mem[155]===14){oldKeyCount=cpu.mem[24];cpu.keyboard=appInput.shift();keyPhase=1;}',
                'if(keyPhase===0&&!queue.length&&appInput.length&&(cpu.mem[155]===14||(cpu.mem[155]===19&&cpu.mem[5866]===6&&!cpu.mem[13619]&&!cpu.textPending&&!cpu.mem[146]))){oldKeyCount=cpu.mem[24];const k=appInput.shift();if(cpu.mem[155]===19&&(k===128||k===140))appInput=[];cpu.keyboard=k;keyPhase=1;}')
            model=once(model,'if(appActive()){if(!e.repeat&&appInput.length<64)appInput.push(k);}else if(!queue.length&&!keyPhase&&!e.repeat)cpu.keyboard=k;',
                'if(appActive()||(cpu.mem[155]===19&&cpu.mem[5866]===6)){if(!e.repeat&&appInput.length<64)appInput.push(k);}else if(cpu.mem[155]!==19&&!queue.length&&!keyPhase&&!e.repeat)cpu.keyboard=k;')
            report["native_basic_input"]=True
        if basic_prompt:
            model=model.replace("APPS16","APPS17").replace("0.22 (SDK 0.16 banked emulator preview)","0.23 (SDK 0.17 banked emulator preview)")
            model=once(model,'BASIC INPUT.BAS\nBASIC BAD.BAS','BASIC INPUT.BAS\nBASIC PROMPT.BAS\nBASIC BAD.BAS')
            report["native_basic_input_prompt"]=True
        if basic_mod:
            model=model.replace("APPS17","APPS18").replace("0.23 (SDK 0.17 banked emulator preview)","0.24 (SDK 0.18 banked emulator preview)")
            model=once(model,'BASIC PROMPT.BAS\nBASIC BAD.BAS','BASIC PROMPT.BAS\nBASIC MOD.BAS\nBASIC BAD.BAS')
            report["native_basic_mod"]=True
        if basic_string_input:
            model=model.replace("APPS18","APPS19").replace("0.24 (SDK 0.18 banked emulator preview)","0.25 (SDK 0.19 banked emulator preview)")
            model=once(model,'BASIC MOD.BAS\nBASIC BAD.BAS','BASIC MOD.BAS\nBASIC STRIN.BAS\nBASIC BAD.BAS')
            model=once(model,'"BASIC INPUT · Zahl am Bildschirm eingeben"','(cpu.mem[5877]===1?"BASIC INPUT · Text am Bildschirm eingeben":"BASIC INPUT · Zahl am Bildschirm eingeben")')
            model=once(model,"INPUT für eine Zahl am Bildschirm","INPUT für Zahl oder Text am Bildschirm")
            report["native_basic_string_input"]=True
        if basic_val:
            model=model.replace("APPS19","APPS20").replace("0.25 (SDK 0.19 banked emulator preview)","0.26 (SDK 0.20 banked emulator preview)")
            model=once(model,'BASIC STRIN.BAS\nBASIC BAD.BAS','BASIC STRIN.BAS\nBASIC VAL.BAS\nBASIC BAD.BAS')
            report["native_basic_val"]=True
        if basic_str:
            model=model.replace("APPS20","APPS21").replace("0.26 (SDK 0.20 banked emulator preview)","0.27 (SDK 0.21 banked emulator preview)")
            model=once(model,'BASIC VAL.BAS\nBASIC BAD.BAS','BASIC VAL.BAS\nBASIC STR.BAS\nBASIC BAD.BAS')
            report["native_basic_str"]=True
        if basic_concat:
            model=model.replace("APPS21","APPS22").replace("0.27 (SDK 0.21 banked emulator preview)","0.28 (SDK 0.22 banked emulator preview)")
            model=once(model,'BASIC STR.BAS\nBASIC BAD.BAS','BASIC STR.BAS\nBASIC CONCAT.BAS\nBASIC BAD.BAS')
            report["native_basic_concat"]=True
        if basic_chr:
            model=model.replace("APPS22","APPS23").replace("0.28 (SDK 0.22 banked emulator preview)","0.29 (SDK 0.23 banked emulator preview)")
            model=once(model,'BASIC CONCAT.BAS\nBASIC BAD.BAS','BASIC CONCAT.BAS\nBASIC CHR.BAS\nBASIC BAD.BAS')
            report["native_basic_chr"]=True
        if browser_app_preview:
            model=model.replace("APPS23","APPS24").replace("0.29 (SDK 0.23 banked emulator preview)","0.30 (SDK 0.24 banked emulator preview)")
            disk_module=(ROOT/"Software/simulator/atlasfs_copy.js").read_text()
            start=disk_module.index("    // BEGIN ATX3 app-copy extension")
            end=disk_module.index("    const api=Object.freeze",start)
            old="const api=Object.freeze({parse,copyWithText,singleText});"
            model=once(model,old,disk_module[start:end]+"const api=Object.freeze({parse,copyWithText,singleText,copyWithApp,singleApp,validateApp});")
            compiler=(ROOT/"Software/simulator"/("atlas_basic_app_compiler.js" if browser_app_case else "atlas_basic_app_compiler_sdk31.js" if browser_app_mod else "atlas_basic_app_compiler_sdk30.js" if browser_app_concat else "atlas_basic_app_compiler_sdk29.js" if browser_app_compare else "atlas_basic_app_compiler_sdk28.js" if browser_app_conversion else "atlas_basic_app_compiler_sdk27.js" if browser_app_slices else "atlas_basic_app_compiler_sdk26.js" if browser_app_strings else "atlas_basic_app_compiler_sdk24.js")).read_text()
            preview=(ROOT/"Software/simulator"/("atlas_basic_app_preview.js" if browser_app_diagnostics else "atlas_basic_app_preview_sdk25.js")).read_text()
            app_ui=(ROOT/"Software/simulator/atlas_basic_app_preview_ui.js").read_text()
            assert labels["SHELL_APP_RENDER_OK"][0] is None
            model=once(model,'function nativeDocumentKind(){',compiler+"\n"+preview+"\nconst APP_PREVIEW_RENDER_OK="+str(labels["SHELL_APP_RENDER_OK"][1])+";\n"+app_ui+'\nfunction nativeDocumentKind(){')
            model=once(model,'if(basicTestJob||cpu.mem[9905]!==1||!editorExportReady())return false;','if(basicTestJob||appPreviewJob||cpu.mem[9905]!==1||!editorExportReady())return false;')
            model=once(model,'return id===1;\n}','return id===1&&!currentBasicApp();\n}')
            model=once(model,'$("basicInputRow").hidden=!pending;$("basicInputRow").style.display=pending?"flex":"none";','$("basicInputRow").hidden=!pending;$("basicInputRow").style.display=pending?"flex":"none";updateAppPreviewControls();')
            app_controls=('<div class="controls"><button id="testAppText" disabled>APP testen (TEXT)</button>'
                '<button id="testAppGui" disabled>APP testen (GUI)</button>'
                '<button id="exportApp" disabled>ATX herunterladen</button>'
                '<input id="appImageName" type="text" value="USERAPP.ATX" maxlength="16" aria-label="APP-Dateiname in Abbild-Kopie">'
                '<button id="exportAppImage" disabled>APP-Abbild-Kopie</button>'
                '<button id="closeAppPreview" disabled>Vorschau schließen</button>'
                '<button id="appPreviewFullscreen" disabled>APP Vollbild</button>'
                '<span class="muted" id="appPreviewStatus" aria-live="polite">APP: PC-Browser-Compiler, nativer ATX3-Gast</span></div>'
                '<canvas id="appPreviewCanvas" tabindex="0" width="1280" height="720" hidden aria-label="Unabhängige native ATX3 APP-Vorschau" style="border:2px solid #4b6653;margin-top:8px"></canvas>')
            model=once(model,'<div class="controls"><input id="editorImageName"',app_controls+'<div class="controls"><input id="editorImageName"')
            model=once(model,'</style>','#appPreviewCanvas[hidden]{display:none!important} #appPreviewCanvas:fullscreen{object-fit:contain;background:#000;width:100%;height:100%;}</style>')
            report["browser_app_preview"]=True
        if browser_app_strings:
            model=model.replace("APPS24","APPS25").replace("0.30 (SDK 0.24 banked emulator preview)","0.31 (SDK 0.25 banked emulator preview)")
            report["browser_app_strings"]=True
        if browser_app_diagnostics:
            model=model.replace("0.31 (SDK 0.25 banked emulator preview)","0.32 (SDK 0.26 banked emulator preview)")
            report["browser_app_diagnostics"]=True
        if browser_app_slices:
            model=model.replace("APPS25","APPS27").replace("0.32 (SDK 0.26 banked emulator preview)","0.33 (SDK 0.27 banked emulator preview)")
            report["browser_app_slices"]=True
        if browser_app_conversion:
            model=model.replace("APPS27","APPS28").replace("0.33 (SDK 0.27 banked emulator preview)","0.34 (SDK 0.28 banked emulator preview)")
            report["browser_app_conversion"]=True
        if browser_app_compare:
            model=model.replace("APPS28","APPS29").replace("0.34 (SDK 0.28 banked emulator preview)","0.35 (SDK 0.29 banked emulator preview)")
            report["browser_app_compare"]=True
        if browser_app_concat:
            model=model.replace("APPS29","APPS30").replace("0.35 (SDK 0.29 banked emulator preview)","0.36 (SDK 0.30 banked emulator preview)")
            report["browser_app_concat"]=True
        if browser_app_mod:
            model=model.replace("APPS30","APPS31").replace("0.36 (SDK 0.30 banked emulator preview)","0.37 (SDK 0.31 banked emulator preview)")
            report["browser_app_mod"]=True
        if browser_app_case:
            model=model.replace("APPS31","APPS32").replace("0.37 (SDK 0.31 banked emulator preview)","0.38 (SDK 0.32 banked emulator preview)")
            report["browser_app_case"]=True
        report["sdk_disk_sha256"]=sha(disk)
        report["native_writer_words"]=len(writer_words)
    output=Path(output);output.mkdir(exist_ok=False)
    created=[]
    try:
        for name,data in {
            "instruction_store.rom16le":image,"manifest.json":json.dumps(manifest,indent=2).encode(),
        "labels.json":json.dumps(labels,indent=2,sort_keys=True).encode(),
        "partition.json":json.dumps(report,indent=2).encode(),
        "Overlay-Candidate.html":model.encode(),disk_name:disk
        }.items():
            path=output/name
            with path.open("xb") as f:
                created.append(path);f.write(data)
    except BaseException:
        for path in created:path.unlink(missing_ok=True)
        output.rmdir()
        raise
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("sdk",type=Path);p.add_argument("output",type=Path);p.add_argument("--font",type=Path,required=True);p.add_argument("--desktop-shell",action="store_true");p.add_argument("--monitor-page",action="store_true");p.add_argument("--basic-arrays",action="store_true");p.add_argument("--basic-strings",action="store_true");p.add_argument("--editor-test",action="store_true");p.add_argument("--basic-slices",action="store_true");p.add_argument("--basic-compare",action="store_true");p.add_argument("--basic-input",action="store_true");p.add_argument("--basic-prompt",action="store_true");p.add_argument("--basic-mod",action="store_true");p.add_argument("--basic-string-input",action="store_true");p.add_argument("--basic-val",action="store_true");p.add_argument("--basic-str",action="store_true");p.add_argument("--basic-concat",action="store_true");p.add_argument("--basic-expr-common",action="store_true");p.add_argument("--basic-chr",action="store_true");p.add_argument("--browser-app-preview",action="store_true");p.add_argument("--browser-app-strings",action="store_true");p.add_argument("--browser-app-diagnostics",action="store_true");p.add_argument("--browser-app-slices",action="store_true");p.add_argument("--browser-app-conversion",action="store_true");p.add_argument("--browser-app-compare",action="store_true");p.add_argument("--browser-app-concat",action="store_true");p.add_argument("--browser-app-mod",action="store_true");p.add_argument("--browser-app-case",action="store_true");a=p.parse_args()
    print(json.dumps(build(a.sdk,a.font,a.output,desktop_shell=a.desktop_shell,monitor_page=a.monitor_page,basic_arrays=a.basic_arrays,basic_strings=a.basic_strings,editor_test=a.editor_test,basic_slices=a.basic_slices,basic_compare=a.basic_compare,basic_input=a.basic_input,basic_prompt=a.basic_prompt,basic_mod=a.basic_mod,basic_string_input=a.basic_string_input,basic_val=a.basic_val,basic_str=a.basic_str,basic_concat=a.basic_concat,basic_expr_common=a.basic_expr_common,basic_chr=a.basic_chr,browser_app_preview=a.browser_app_preview,browser_app_strings=a.browser_app_strings,browser_app_diagnostics=a.browser_app_diagnostics,browser_app_slices=a.browser_app_slices,browser_app_conversion=a.browser_app_conversion,browser_app_compare=a.browser_app_compare,browser_app_concat=a.browser_app_concat,browser_app_mod=a.browser_app_mod,browser_app_case=a.browser_app_case),indent=2))
if __name__=="__main__":main()
