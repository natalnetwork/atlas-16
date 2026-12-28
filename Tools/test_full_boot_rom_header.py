import re,tempfile,subprocess,sys
from pathlib import Path
from build_full_boot_rom_header import build_header
from build_atlas_os_boot import build_boot
with tempfile.TemporaryDirectory() as td:
    p=Path(td);a=p/'one.h';b=p/'two.h'
    n,sha=build_header(a);assert build_header(b)==(n,sha)
    assert a.read_bytes()==b.read_bytes()
    build_boot(p/'native',shell_run=True)
    words=[int(x,16) for x in (p/'native/atlas_boot.hex').read_text().splitlines()]
    output=[int(x,16) for x in re.findall(r'0x[0-9a-f]{4}',a.read_text())]
    assert output==words and len(output)==n
    font=Path(__file__).resolve().parents[1]/'Software/fonts/liberation-mono-2.1.5-bold.ttf'
    opts=dict(desktop_font=font,desktop_pointer=True,desktop_cursor=True)
    c=p/'cursor.h';d=p/'cursor2.h';count,digest=build_header(c,**opts)
    assert build_header(d,**opts)==(count,digest) and c.read_bytes()==d.read_bytes()
    build_boot(p/'cursor',**opts)
    actual=[int(x,16) for x in re.findall(r'0x[0-9a-f]{4}',c.read_text())]
    assert actual==[int(x,16) for x in (p/'cursor/atlas_boot.hex').read_text().splitlines()] and count<32768
    opts.update(desktop_compact=True,sound_test=True,monitor=True)
    e=p/"monitor.h";f=p/"monitor2.h"
    count,digest=build_header(e,**opts)
    assert build_header(f,**opts)==(count,digest) and e.read_bytes()==f.read_bytes()
    build_boot(p/"monitor",**opts)
    assert [int(x,16) for x in re.findall(r"0x[0-9a-f]{4}",e.read_text())]==[int(x,16) for x in (p/"monitor/atlas_boot.hex").read_text().splitlines()] and count<32768
    print(f"Monitor+desktop+cursor+BEEP: {count} ROM words, SHA256 {digest}")
    script=Path(__file__).with_name("build_full_boot_rom_header.py")
    default_cli=p/"default-cli.h"
    subprocess.run([sys.executable,str(script),str(default_cli)],check=True)
    assert default_cli.read_bytes()==a.read_bytes()
    monitor_cli=p/"monitor-cli.h"
    subprocess.run([sys.executable,str(script),str(monitor_cli),"--desktop-font",str(font),"--desktop-pointer","--desktop-cursor","--desktop-compact","--sound-test","--monitor"],check=True)
    assert monitor_cli.read_bytes()==e.read_bytes()
    opts["monitor_symbols"]=True
    syms=p/"symbols.h";syms2=p/"symbols2.h"
    count,digest=build_header(syms,**opts)
    assert build_header(syms2,**opts)==(count,digest) and syms2.read_bytes()==syms.read_bytes()
    build_boot(p/"symbols",**opts)
    assert [int(x,16) for x in re.findall(r"0x[0-9a-f]{4}",syms.read_text())]==[int(x,16) for x in (p/"symbols/atlas_boot.hex").read_text().splitlines()] and count<32768
    symcli=p/"symbols-cli.h"
    subprocess.run([sys.executable,str(script),str(symcli),"--desktop-font",str(font),"--desktop-pointer","--desktop-cursor","--desktop-compact","--sound-test","--monitor-symbols"],check=True)
    assert symcli.read_bytes()==syms.read_bytes()
    print(f"Monitor symbols+desktop+cursor+BEEP: {count} ROM words, SHA256 {digest}")
    opts["monitor_import"]=True
    imported=p/"import.h"
    count,digest=build_header(imported,**opts)
    importcli=p/"import-cli.h"
    subprocess.run([sys.executable,str(script),str(importcli),"--desktop-font",str(font),"--desktop-pointer","--desktop-cursor","--desktop-compact","--sound-test","--monitor-import"],check=True)
    assert importcli.read_bytes()==imported.read_bytes() and count<32768
    print(f"Monitor import+desktop+cursor+BEEP: {count} ROM words, SHA256 {digest}")
    try:build_header(a)
    except ValueError:pass
    else:raise AssertionError('overwrote ROM')
print('PASS exact deterministic native ROM header, no overwrite')
