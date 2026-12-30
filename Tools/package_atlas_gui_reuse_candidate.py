"""Ephemeral test HTML using exactly the SDK32 ROM, not a release kit."""
import argparse,json,struct,zipfile
from pathlib import Path
from package_atlas_dir_glob import profile_source,build_profile,sha,SDK_SHA,ROM_SHA,FONT_SHA
from atlas_gui_reuse_banked import build,ROOT

def write(sdk,font,out,*,cursor_overlay=False,writer_reuse=False,dos_owner=False,dos_cleanup=False,basic_errors=False):
    if basic_errors and not dos_cleanup:raise ValueError("BASIC error candidate requires exact DOS1f0 baseline")
    if dos_cleanup:dos_owner=True
    assert sha(sdk.read_bytes())==SDK_SHA and sha(font.read_bytes())==FONT_SHA
    with zipfile.ZipFile(sdk) as z:
        prefix='Atlas-Native-App-SDK-0.32/'
        html=z.read(prefix+'Atlas16-Desktop-Runtime-0.38.html').decode()
        disk=z.read(prefix+'APPS32.IMG')
    old,_,ol,_,og=build_profile(font,False)
    assert sha(old)==ROM_SHA
    builder=build
    if cursor_overlay:
        from atlas_cursor_overlay import build as builder
    if writer_reuse:
        from atlas_writer_reuse import build as builder
    if dos_owner:
        from atlas_dos_owner import build as builder
    if dos_cleanup:
        from atlas_dos_revoke_compact import build as builder
    if basic_errors:
        from atlas_error_basic_rom import build as builder
    img,_,l,report,g=builder(profile_source(font,True))
    def pack(b):return json.dumps(list(struct.unpack(f'<{len(b)//2}H',b)),separators=(',',':'))
    def once(a,b):
        nonlocal html
        assert html.count(a)==1,a[:80]
        html=html.replace(a,b,1)
    once('const ROM='+pack(old[:65536])+';','const ROM='+pack(img[:65536])+';')
    # The old shipped adapter allows only linker gates. Extend only
    # with the two audited common selector-restore instructions.
    start=html.index('/* Test-only banked instruction fetch adapter')
    end=html.index('globalThis.AtlasDesktopRuntime.AtlasDesktopCPU=globalThis.AtlasInstructionOverlay.bankedDesktop(',start)
    html=html[:start]+(ROOT/'Software/simulator/instruction_overlay_core.js').read_text()+'\n'+html[end:]
    returns=[l[n][1] for n in ('DOS1D_RETURN_WRITE','GFX_REUSE_RETURN_WRITE')]
    if cursor_overlay or writer_reuse or dos_owner:returns.append(l["CURSOR_OVERLAY_RETURN_WRITE"][1])
    once('bankedDesktop('+pack(old)+',25760,9998,'+json.dumps(og)+');',
         'bankedDesktop('+pack(img)+',25760,9998,'+json.dumps(g)+','+json.dumps(returns)+');')
    def basic(v):return json.dumps({'postChar':v['SHELL_POST_CHAR'][1],'basicEntry':v['SHELL_BASIC']})
    once('const BASIC_TEST_PROFILE='+basic(ol)+';','const BASIC_TEST_PROFILE='+basic(l)+';')
    once('const APP_PREVIEW_RENDER_OK='+str(ol['SHELL_APP_RENDER_OK'][1])+';',
         'const APP_PREVIEW_RENDER_OK='+str(l['SHELL_APP_RENDER_OK'][1])+';')
    once('0.38 (SDK 0.32 banked emulator preview)','ERR1 BASIC diagnostic candidate (test only)' if basic_errors else 'DOS1f0 candidate (test only)' if dos_cleanup else 'DOS1e candidate (test only)' if dos_owner else 'GFX1e candidate (test only)' if writer_reuse else 'GFX1d candidate (test only)' if cursor_overlay else 'GFX1c candidate (test only)')
    out.mkdir(exist_ok=True,parents=True)
    (out/'candidate.html').write_text(html)
    (out/'APPS32.IMG').write_bytes(disk)
    (out/'labels.json').write_text(json.dumps(l))
    print('PASS candidate built',sha(img),report)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('sdk',type=Path);p.add_argument('font',type=Path);p.add_argument('out',type=Path);p.add_argument('--cursor-overlay',action='store_true');p.add_argument('--writer-reuse',action='store_true');p.add_argument('--dos-owner',action='store_true');p.add_argument('--dos-cleanup',action='store_true');p.add_argument('--basic-errors',action='store_true');a=p.parse_args();write(a.sdk,a.font,a.out,cursor_overlay=a.cursor_overlay,writer_reuse=a.writer_reuse,dos_owner=a.dos_owner,dos_cleanup=a.dos_cleanup,basic_errors=a.basic_errors)
