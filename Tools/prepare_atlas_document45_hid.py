#!/usr/bin/env python3
"""Derive AFSM5 typed HID candidate from exact already issued 45MHz source-only kit.
The Qsys source and PLL requirements remain immutable; physical AFSM5 has
a separate one-word boot-marker corrected ROM and corresponding authority pin.
"""
import argparse,json,zipfile
from pathlib import Path,PurePosixPath
from prepare_atlas_document_clock45 import sha,need,once,ROOT
from package_atlas_document_clock45 import NAME
from atlas_45mhz_profile import physical_hid_rom,HID_BASE_PIN,HID_MARKER_PIN,HID_BOOT_PIN
KIT_PIN='262572042b55fdee318f8dc53192a65526a79e817ebae977d048cb588f5f6c11'
AFSM_PIN='ea17f19ba3092e7434966cc88140ac37438bff25921ce2606a2869fef456ced9'
SERVICE_PIN='1ebb738324c49970b4da4d6f13867e909dac5416618a3a1863cf18fb75476ff0'
TOP='atlas_file_document_continuity_board_top.sv'
def core(s):
 s=once(s,'parameter integer SYSTEM_CLOCK_HZ=50_000_000) (','parameter integer SYSTEM_CLOCK_HZ=50_000_000, TYPED_HID=0) (')
 s=once(s,'    output wire FILE_ACTUAL_SERVICE_RESET,FILE_ACTUAL_CPU_RESET\n);','    output wire FILE_ACTUAL_SERVICE_RESET,FILE_ACTUAL_CPU_RESET,\n    input logic [15:0] HID_KEY,\n    input logic [31:0] HID_MOUSE_PACKED,\n    input logic [13:0] HID_MOUSE_SEQUENCE,\n    input logic HID_MOUSE_VALID\n);')
 s=once(s,'    assign clk = CLOCK_50;', '''    generate if(TYPED_HID!=0 && (TYPED_HID!=1 || !NATIVE_720P || !NATIVE_POINTER_MMIO || FILE_DOCUMENT_CANDIDATE!=1)) begin:unsupported_hid
        initial $fatal(1,"Typed HID requires protected document and native pointer profile");
    end endgenerate
    assign clk = CLOCK_50;''')
 s=once(s,'    hps_mailbox #(.RESET_HALT','    wire [15:0] legacy_kbd_key,legacy_mouse_x,legacy_mouse_y,legacy_mouse_btn,legacy_mouse_meta;\n    hps_mailbox #(.RESET_HALT')
 import re
 for n in ('kbd_key','mouse_x','mouse_y','mouse_btn','mouse_meta'):
    s,c=re.subn(r'(\.'+n+r'\s*\()hps_'+n+r'\)',r'\1legacy_'+n+')',s);need(c==1,'input anchor '+n)
 anchor="        .cmd_done   (1'b1)  // vereinfacht: sofort quittieren\n    );"
 return once(s,anchor,anchor+'''
    generate if(TYPED_HID==1)begin:protected_hid_source
    atlas_hid_guest_mux #(.TYPED_HID(1)) select_hid(
        .cpu_reset(cpu_rst_combined||ext_rst),.legacy_key(legacy_kbd_key),.legacy_x(legacy_mouse_x),.legacy_y(legacy_mouse_y),
        .legacy_buttons(legacy_mouse_btn),.legacy_meta(legacy_mouse_meta),.typed_key(HID_KEY),.typed_mouse_packed(HID_MOUSE_PACKED),
        .typed_mouse_sequence(HID_MOUSE_SEQUENCE),.typed_mouse_valid(HID_MOUSE_VALID),.key(hps_kbd_key),.x(hps_mouse_x),.y(hps_mouse_y),
        .buttons(hps_mouse_btn),.meta(hps_mouse_meta));
    end else begin:legacy_hid_source
        assign {hps_kbd_key,hps_mouse_x,hps_mouse_y,hps_mouse_btn,hps_mouse_meta}=
          {legacy_kbd_key,legacy_mouse_x,legacy_mouse_y,legacy_mouse_btn,legacy_mouse_meta};
    end endgenerate''')
def shell(s):
 s=once(s,'atlas_file_board_services #(.DOCUMENT_PROFILE(1),.SYSTEM_CLOCK_HZ(45_000_000)) file_services(', 'atlas_file_board_services #(.DOCUMENT_PROFILE(1),.SYSTEM_CLOCK_HZ(45_000_000),.HID_BOOT_PROFILE(1)) file_services(')
 s=once(s,'    atlas_file_supervisor_mmio #(.DOCUMENT_PROFILE(1),.DOCUMENT_LIFETIME(1),.DOCUMENT_CONTINUITY(1),.HEARTBEAT_TICKS(225000000)) authority_provider(','''    wire [15:0] typed_hid_key;
    wire [31:0] typed_hid_mouse;
    wire [13:0] typed_hid_sequence;
    wire typed_hid_valid;
    atlas_file_supervisor_mmio #(.DOCUMENT_PROFILE(1),.DOCUMENT_LIFETIME(1),.DOCUMENT_CONTINUITY(1),.DOCUMENT_HID(1),.HEARTBEAT_TICKS(225000000)) authority_provider(
        .hid_key(typed_hid_key),.hid_mouse_packed(typed_hid_mouse),.hid_mouse_sequence(typed_hid_sequence),.hid_mouse_valid(typed_hid_valid),''')
 s=once(s,'.SYSTEM_CLOCK_HZ(45_000_000)) core(','.SYSTEM_CLOCK_HZ(45_000_000),.TYPED_HID(1)) core(.HID_KEY(typed_hid_key),.HID_MOUSE_PACKED(typed_hid_mouse),.HID_MOUSE_SEQUENCE(typed_hid_sequence),.HID_MOUSE_VALID(typed_hid_valid),')
 return s

def kit_rows(kit):
 need(sha(kit.read_bytes())==KIT_PIN,'not exact issued 45MHz source kit');rows={}
 with zipfile.ZipFile(kit) as z:
  need(z.testzip() is None and len(z.namelist())==126,'bad kit inventory')
  for n in z.namelist():
   p=PurePosixPath(n);need(not p.is_absolute() and '..' not in p.parts and p.parts[0]==NAME and len(p.parts)>1,'unsafe kit member');n='/'.join(p.parts[1:]);need(n not in rows,'duplicate kit member');rows[n]=z.read(NAME+'/'+n)
 for mf,prefix in [('SOURCE-SHA256SUMS','source/'),('CANDIDATE-SHA256SUMS','')]:
  expected={prefix+n:h for h,n in (line.split('  ',1) for line in rows[mf].decode().splitlines())}
  for n,h in expected.items():need(n in rows and sha(rows[n])==h,'kit hash '+n)
 return rows

def generate(kit,dest):
 need(not dest.exists() and not dest.is_symlink(),'refuse overwrite');rows=kit_rows(kit);dest.mkdir()
 candidate={n[len('candidate/'):]:v for n,v in rows.items() if n.startswith('candidate/')}
 need(sha(candidate['rtl/atlas_file_supervisor_mmio.sv'])==AFSM_PIN,'unexpected archived AFSM baseline')
 candidate['rtl/atlas_file_supervisor_mmio.sv']=(ROOT/'Hardware/atlas_file_supervisor_mmio.sv').read_bytes()
 need(sha(candidate['rtl/atlas_file_board_services.sv'])==SERVICE_PIN,'unexpected archived service baseline')
 candidate['rtl/atlas_file_board_services.sv']=(ROOT/'Hardware/atlas_file_board_services.sv').read_bytes()
 candidate['instruction_store_45mhz.rom16le']=physical_hid_rom(candidate['instruction_store_45mhz.rom16le'])
 candidate['rtl/atlas16_top.sv']=core(candidate['rtl/atlas16_top.sv'].decode()).encode()
 candidate['rtl/'+TOP]=shell(candidate['rtl/'+TOP].decode()).encode()
 for n in ('atlas_hid_gate.sv','atlas_hid_mmio.sv','atlas_hid_guest_mux.sv'):candidate['rtl/'+n]=(ROOT/'Hardware'/n).read_bytes()
 meta=json.loads(candidate['source-profile.json']);meta.update(admin_profile=5,hid_source_only=True,rom_sha256=HID_BOOT_PIN,pre_hid_boot_rom_sha256=HID_BASE_PIN,marker_only_rom_sha256=HID_MARKER_PIN,physical_boot_default="TEXT; deterministic RAM16-16383 clear; emulator-only marker ignored",board_shell_sha256=sha(candidate['rtl/'+TOP]),physical_access_allowed=False,full_hps_boot_qualified=False)
 candidate['source-profile.json']=(json.dumps(meta,sort_keys=True,indent=2)+'\n').encode()
 for n,v in candidate.items():p=dest/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(v)
 # Preserve exact delivered Qsys and prior generated pixel PLL evidence as data; no generated system PLL or QSF in this source-only stage.
 for n,v in rows.items():
  if n.startswith(('source/','pll/')):p=dest/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(v)
 print('PASS source-only Document45 AFSM5/HID candidate, exact Qsys source unchanged; two-word physical boot ROM delta; no physical access')
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('kit',type=Path);p.add_argument('out',type=Path);a=p.parse_args();generate(a.kit,a.out)
