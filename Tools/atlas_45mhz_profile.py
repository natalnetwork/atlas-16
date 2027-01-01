#!/usr/bin/env python3
"""Exact source-only 45 MHz experiment; not generated Qsys or trusted ROM."""
import argparse,copy,hashlib,json,struct,xml.etree.ElementTree as ET
from pathlib import Path
HZ=45_000_000
ORIGINAL_HZ=50_000_000
QSYS_XML_PIN='30aa092cfddfa976624ac6c77230a480514dd9c43d32683beef575fb84f9f7f2'
ROM_PIN='e9c0523f13195fadaeb811e73c2e0c5f1cb195c0aa3604e0eff0eeed506cf1f7'
FIELDS=frozenset({('ILC','CLOCK_RATE'),('button_pio','clockRate'),('clk_0','clockFrequency'),('dipsw_pio','clockRate'),('hps_0','F2H_AXI_CLOCK_FREQ'),('hps_0','F2H_SDRAM0_CLOCK_FREQ'),('hps_0','H2F_AXI_CLOCK_FREQ'),('hps_0','H2F_LW_AXI_CLOCK_FREQ'),('jtag_uart','clkFreq'),('led_pio','clockRate')})
ROM_SITES={1170:(15536,20536,(15536,60496,25633,58120,25635,61384,4)),6011:(25000,22500,(25000,60432,25344,58120,11)),65877:(15536,20536,(15536,60496,25633,62672,26601,58117,3617)),68270:(15536,20536,(15536,60496,25633,62672,26607,58117,4501))}
def sha(data):return hashlib.sha256(data).hexdigest()
def need(ok,why):
 if not ok:raise ValueError(why)
def xml(r):return ET.tostring(r,encoding='utf-8')
def retime_qsys(old):
 need(sha(xml(old))==QSYS_XML_PIN,'not exact original Document Qsys')
 new=copy.deepcopy(old);seen=set()
 for module in new.findall('module'):
  for p in module.findall('parameter'):
   k=module.get('name'),p.get('name')
   if p.get('value')==str(ORIGINAL_HZ):
    need(k in FIELDS and k not in seen,'unexpected 50 MHz Qsys parameter');seen.add(k);p.set('value',str(HZ))
 need(seen==FIELDS,'missing clock fields');return new
def review_qsys(old,new):
 need(xml(new)==xml(retime_qsys(old)),'unexpected Qsys delta');return True
def retime_rom(raw):
 need(len(raw)==180224 and sha(raw)==ROM_PIN,'not exact previously pinned Document ROM');words=list(struct.unpack('<90112H',raw))
 for pos,(original,new,context) in ROM_SITES.items():
  need(tuple(words[pos:pos+len(context)])==context and words[pos]==original,'clock instruction context drift');need(0<=new<=32767,'not a valid A instruction');words[pos]=new
 return struct.pack('<90112H',*words)
# The emulator-only boot marker was never initialized by the physical
# loader. Native AFSM5 must deterministically boot TEXT until a trusted
# startup configuration service supplies a real policy. Do not alter the
# legacy emulator image or read a stale RAM14463 value on physical boot.
HID_BASE_PIN='32f29bd55b1cd037c9b14248fd06665f5ac613c052350cffa9329d64f8c2d4f9'
HID_MARKER_PIN='7a2ee90a2462482ecc29dd419a48a503e6c63f569d26b4d0990019ade4864b43'
HID_BOOT_PIN='5198f57db730df8a700f79b8fb3eda2deac31c92f6114fda6e546e4dbeb02a5a'
HID_MARKER_SITE=29682
def physical_hid_marker_rom(raw):
 need(len(raw)==180224 and sha(raw)==HID_BASE_PIN,'not exact 45 MHz pre-HID boot ROM')
 words=list(struct.unpack('<90112H',raw))
 need(tuple(words[HID_MARKER_SITE-1:HID_MARKER_SITE+9])==(14463,0xfc10,0xea88,23130,0xe4d0,1194,0xe305,25729,0xfc10,1),'boot marker context drift')
 words[HID_MARKER_SITE]=0xea90 # D=0 rather than D=M; subsequent M=0 still clears marker.
 result=struct.pack('<90112H',*words);need(sha(result)==HID_MARKER_PIN,'physical marker-only pin drift');return result
def physical_hid_rom(raw):
 # Native-only cold reset has no implicit browser RAM initialization.
 # Preserve the old marker fix and extend the exact early internal RAM
 # clear (RAM16..16383); subsequent SP=256 code remains untouched.
 marked=physical_hid_marker_rom(raw);words=list(struct.unpack('<90112H',marked))
 context=(0x0010,0xec10,0x000d,0xe308,0x000d,0xfc20,0xea88,0x000d,
          0xfdd8,0x0100,0xe4d0,0x0004,0xe304,0x0100,0xec10,0x0000,0xe308)
 need(tuple(words[:len(context)])==context,'cold RAM clear context drift')
 words[9]=16384
 result=struct.pack('<90112H',*words)
 need(sha(result)==HID_BOOT_PIN,'physical HID cold-clear pin drift')
 return result
def clock_contract():
 return dict(system_hz=HZ,reference_hz=ORIGINAL_HZ,timer_reload=HZ//1000-1,uart_clocks_per_bit=HZ//115200,actual_uart_baud=HZ/(HZ//115200),midi_clocks_per_bit=HZ//31250,rtc_ticks_per_sec=HZ,beep_halfperiod_ticks=HZ//2000,heartbeat_ticks=5*HZ,ddr_reference_mhz=25,ddr_memory_mhz=400,separate_native_pixel_target_mhz=74.25,pll_generated_verified=False,qsys_generated_verified=False,rom_trust_release=False,board_fit_verified=False,physical_access_allowed=False)
def main():
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('qsys',type=Path);p.add_argument('rom',type=Path);p.add_argument('out',type=Path);a=p.parse_args()
 need(not a.out.exists() and not a.out.is_symlink(),'refuse overwrite');old=ET.parse(a.qsys).getroot();new=retime_qsys(old);review_qsys(old,new);rom=retime_rom(a.rom.read_bytes());a.out.mkdir()
 ET.ElementTree(new).write(a.out/'atlas_file_document_hps.qsys',encoding='UTF-8',xml_declaration=True);(a.out/'instruction_store_45mhz.rom16le').write_bytes(rom)
 data=clock_contract();data.update(original_rom_sha256=ROM_PIN,candidate_rom_sha256=sha(rom),candidate_qsys_sha256=sha((a.out/'atlas_file_document_hps.qsys').read_bytes()),qsys_changed_fields=sorted(FIELDS),rom_delta=[dict(index=i,old=v[0],new=v[1]) for i,v in ROM_SITES.items()]);(a.out/'clock-profile.json').write_text(json.dumps(data,sort_keys=True,indent=2)+'\n');print(json.dumps(data,sort_keys=True,indent=2))
if __name__=='__main__':main()
