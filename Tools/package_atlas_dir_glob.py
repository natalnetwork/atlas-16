"""Reproduce the exact SDK32 banked source and package an offline DIR-only Runtime 0.39."""
import argparse,hashlib,json,re,struct,sys,tempfile,zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/"Tools"),str(ROOT/"Software/tools")]
from build_atlas_os_boot import build_boot
from build_atlas_os_overlay_candidate import partition
SDK_SHA="49e9c195fd22e5977923624c9ddb3a8ae27a82dd79dca52c15b3fb32af53d69a"
ROM_SHA="bcb5dc82668a315e0da12729890cf588818208ca95341cbfbbe9bee3e1954caa"
FONT_SHA="0b602f2825b30f9faa772c2ca25b1ce05b6255c9bf02dd8ca088ae51f9f737bb"
NAME="Atlas16-Desktop-Runtime-0.39.html"
PREFIX="Atlas16-DIR-Update-0.39/"
def sha(b):return hashlib.sha256(b).hexdigest()
def profile_source(font,mask):
    flags=dict(desktop_font=font.resolve(),desktop_pointer=True,desktop_cursor=True,
        desktop_compact=True,cursor_compact=True,scene_compact=True,shell_compact=True,
        sound_test=True,monitor_import=True,app_text=True,app_gui=True,native_basic=True,native_editor_services=True,
        native_basic_division=True,shell_key_match=True,native_basic_compact=True,native_editor_open=True,
        native_basic_unpack_safe=True,rom_tail_merge=True,native_basic_for=True,native_basic_text=True,native_writer=True,
        desktop_launcher_history=True,source_only=True,fast_glyph=True,native_basic_arrays=True,native_basic_strings=True,
        native_basic_slices=True,native_basic_string_compare=True,native_basic_input=True,native_basic_input_prompt=True,
        native_basic_mod=True,native_basic_string_input=True,native_basic_val=True,native_basic_str=True,native_basic_concat=True,native_basic_chr=True)
    with tempfile.TemporaryDirectory() as d:
        build_boot(Path(d),**flags,native_dir_glob=mask)
        return (Path(d)/"atlas_boot.asm").read_text()
def build_profile(font,mask):
    return partition(profile_source(font,mask),extended=True,monitor_page=True,basic_expr_common=True)
def patch(sdk,font,output,candidate=None):
    assert sha(sdk.read_bytes())==SDK_SHA and sha(font.read_bytes())==FONT_SHA
    with zipfile.ZipFile(sdk) as z:
        prefix="Atlas-Native-App-SDK-0.32/"
        original=z.read(prefix+"Atlas16-Desktop-Runtime-0.38.html").decode()
        disk=z.read(prefix+"APPS32.IMG")
    previous,pm,pl,pr,pg=build_profile(font,False)
    assert sha(previous)==ROM_SHA
    new,manifest,labels,report,gates=build_profile(font,True)
    prior_words=list(struct.unpack(f"<{len(previous)//2}H",previous));words=list(struct.unpack(f"<{len(new)//2}H",new))
    def once(h,a,b):
        assert h.count(a)==1,(a[:120],h.count(a))
        return h.replace(a,b,1)
    def packed(w):return json.dumps(w,separators=(",",":"))
    html=once(original,"const ROM="+packed(prior_words[:32768])+";","const ROM="+packed(words[:32768])+";")
    html=once(html,"bankedDesktop("+packed(prior_words)+",25760,9998,"+json.dumps(pg)+");",
                   "bankedDesktop("+packed(words)+",25760,9998,"+json.dumps(gates)+");")
    def basic_profile(l):return json.dumps({"postChar":l["SHELL_POST_CHAR"][1],"basicEntry":l["SHELL_BASIC"]})
    html=once(html,"const BASIC_TEST_PROFILE="+basic_profile(pl)+";","const BASIC_TEST_PROFILE="+basic_profile(labels)+";")
    html=once(html,"const APP_PREVIEW_RENDER_OK="+str(pl["SHELL_APP_RENDER_OK"][1])+";",
                   "const APP_PREVIEW_RENDER_OK="+str(labels["SHELL_APP_RENDER_OK"][1])+";")
    html=once(html,"0.38 (SDK 0.32 banked emulator preview)","0.39 (SDK 0.32 + native DIR masks)")
    assert report["common_linked_words"]<=24576 and report["published_pages"]==3
    if candidate is not None:
        candidate.mkdir(exist_ok=False)
        (candidate/"instruction_store.rom16le").write_bytes(new)
        (candidate/"manifest.json").write_text(json.dumps(manifest,indent=2))
        (candidate/"labels.json").write_text(json.dumps(labels,indent=2))
        (candidate/"partition.json").write_text(json.dumps(report,indent=2))
        (candidate/"APPS32.IMG").write_bytes(disk)
    files={NAME:html.encode(),"START-HIER.txt":"""Atlas16 Runtime 0.39 — nativer DIR-Filter
1. HTML-Datei entpacken und im Browser öffnen.
2. Start: das bisherige APPS32.IMG ist unverändert eingebaut.
   Eigene AtlasFS-Images können wie zuvor ausgewählt werden.
3. DIR *.BAS, DIR W*.*, DIR TEST?.C, DIR *.* probieren.
   * = beliebig viele, ? = genau ein Zeichen. Groß-/Kleinschreibung
   spielt keine Rolle. Ohne Maske wie bisher. MORE behält den Filter.
   *.* umfasst auch Namen ohne Erweiterung. Keine Ordnerpfade.
   NO MATCHES = keine Treffer; INVALID MASK = ungültiges Muster.
Kein FPGA-Flash. C03.IMG und bisherige SDK32-Dateien bleiben kompatibel.
""".encode(),"ROM-SHA256.txt":(sha(new)+"\n").encode()}
    files["SHA256SUMS.txt"]="".join(f"{sha(v)}  {k}\n" for k,v in sorted(files.items())).encode()
    with zipfile.ZipFile(output,"x",compression=zipfile.ZIP_DEFLATED,compresslevel=9) as z:
        for name,val in sorted(files.items()):
            info=zipfile.ZipInfo(PREFIX+name);info.compress_type=zipfile.ZIP_DEFLATED;z.writestr(info,val)
    with zipfile.ZipFile(output) as z:assert not z.testzip() and all(z.read(PREFIX+n)==b for n,b in files.items())
    print("PASS exact SDK32 ROM reproduced; filtered native linked ROM",sha(new),"common",report["common_linked_words"],"/24576; unchanged SDK32 disk",sha(disk),"kit",sha(output.read_bytes()))
if __name__=="__main__":
    p=argparse.ArgumentParser(description=__doc__);p.add_argument("sdk",type=Path);p.add_argument("font",type=Path);p.add_argument("output",type=Path);p.add_argument("--candidate",type=Path);a=p.parse_args();patch(a.sdk,a.font,a.output,a.candidate)
