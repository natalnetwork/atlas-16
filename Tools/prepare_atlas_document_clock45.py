#!/usr/bin/env python3
"""Derive a source-only 45 MHz Document v4 candidate from exact R8 kit.
No Qsys/PLL generation, board release, media or hardware access. Pin and
old generated HPS artifacts must not be reused to claim a 45 MHz fit.
"""
import argparse,hashlib,io,json,zipfile,xml.etree.ElementTree as ET
from pathlib import Path,PurePosixPath
from atlas_45mhz_profile import sha,need,retime_qsys,retime_rom,clock_contract
from prepare_file_document_qsys import derive,MODULE
from test_atlas_45mhz_profile import boot_words
R8_PIN='413c4a8eeae2f246ff502daa49bfa4042bce9a672583eabb21afaccc27358668'
PINS={'atlas_file_document_continuity_board_top.sv':'4d9960081fca5a41e89db789de2f003e67bcc3dc8af25192f12a109c11183edb','atlas16_top.sv':'4e11637f06a57163d36790f33aa4a5b3fcd9041a443aa1028324f4c3a6e90411','sound_chip.sv':'f2ffc4e06e542100ad518eb0feae12b07e52b10a7948954a68e8946c63ef2227','atlas_file_board_services.sv':'0242d1ed5e5ce1710960c6b412da11abdeb2fe88516080e5be55ea4ec541fbaf'}
ROOT=Path(__file__).resolve().parents[1]
OLD_PIN='e9c0523f13195fadaeb811e73c2e0c5f1cb195c0aa3604e0eff0eeed506cf1f7'
NEW_PIN='32f29bd55b1cd037c9b14248fd06665f5ac613c052350cffa9329d64f8c2d4f9'
def once(s,a,b):need(s.count(a)==1,'unexpected source anchor '+a[:60]);return s.replace(a,b,1)
def patch_core(s):
 s=once(s,'FILE_DOCUMENT_CANDIDATE=0, FILE_DOCUMENT_SECTOR_STORE=0) (','FILE_DOCUMENT_CANDIDATE=0, FILE_DOCUMENT_SECTOR_STORE=0,\n    parameter integer SYSTEM_CLOCK_HZ=50_000_000) (')
 s=once(s,'    assign clk = CLOCK_50;', '''    // Separate real vendor system and native pixel clocks. No legacy divider at 45 MHz.
    generate if(SYSTEM_CLOCK_HZ!=50_000_000 && (SYSTEM_CLOCK_HZ!=45_000_000 || NATIVE_720P!=1)) begin:unsupported_system_clock
        initial $fatal(1,"Nondefault system clock requires explicit 45 MHz native 720p profile");
    end endgenerate
    assign clk = CLOCK_50;''')
 for old,new in (('uart uart_inst (','uart #(.CLK_HZ(SYSTEM_CLOCK_HZ)) uart_inst ('),('rtc rtc_inst (','rtc #(.TICKS_PER_SEC(SYSTEM_CLOCK_HZ)) rtc_inst ('),('sound_chip snd_inst (','sound_chip #(.CLOCK_HZ(SYSTEM_CLOCK_HZ)) snd_inst (')):s=once(s,old,new)
 return s
def patch_sound(s):
 s=once(s,'module sound_chip (','module sound_chip #(parameter integer CLOCK_HZ=50_000_000) (')
 return once(s,'atlas_midi_rx midi(','atlas_midi_rx #(.CLOCKS_PER_BIT(CLOCK_HZ/31250)) midi(')
def patch_services(s):
 s=once(s,'parameter integer DOCUMENT_PROFILE=0)(','parameter integer DOCUMENT_PROFILE=0, SYSTEM_CLOCK_HZ=50_000_000)(')
 s=once(s,"256'h"+OLD_PIN+':',"(SYSTEM_CLOCK_HZ==45_000_000?256'h"+NEW_PIN+":256'h"+OLD_PIN+"):")
 return once(s,'wire profile_valid=DOCUMENT_PROFILE==0||DOCUMENT_PROFILE==1;', 'wire profile_valid=(DOCUMENT_PROFILE==0||DOCUMENT_PROFILE==1)&&(SYSTEM_CLOCK_HZ==50_000_000||(DOCUMENT_PROFILE==1&&SYSTEM_CLOCK_HZ==45_000_000));')
def patch_shell(s):
 # This is a fixed profile, not a 50-MHz fallback that can accidentally run a 45-MHz ROM.
 s=once(s,'WIDE_720=0, NATIVE_720P=0, NATIVE_POINTER=0, NATIVE_CURSOR=0, I2C_HALF=250, I2C_WAIT=4000','WIDE_720=0, NATIVE_720P=1, NATIVE_POINTER=1, NATIVE_CURSOR=1, I2C_HALF=225, I2C_WAIT=4000')
 s=once(s,'    wire qualified_key0_n;\n    atlas_board_key_reset board_key(.clk(CLOCK_50),.key_n(KEY[0]),','''    wire system_clk,system_pll_locked;
    // Real generated vendor PLL from the board oscillator; never a model in synthesis.
    atlas_system_pll system_pll(.refclk(CLOCK_50),.rst(1'b0),.outclk_0(system_clk),.locked(system_pll_locked));
    generate if(!NATIVE_720P||WIDE_720||ENABLE_HDMI_AUDIO||I2C_HALF!=225)begin:invalid_45_profile
       initial $fatal(1,"45 MHz candidate requires native 720p video-only profile");
    end endgenerate
    wire qualified_key0_n;
    atlas_board_key_reset board_key(.clk(system_clk),.key_n(KEY[0]&&system_pll_locked),''')
 # All user/system/Qsys fabric clock consumers must use the generated clock. Vendor reference clocks remain 50 MHz.
 for a,b,n in [('.clk(CLOCK_50)','.clk(system_clk)',6),('.clk_clk(CLOCK_50)','.clk_clk(system_clk)',1),('.overlay_device_clk_clk(CLOCK_50)','.overlay_device_clk_clk(system_clk)',1),('.CLOCK_50(CLOCK_50)','.CLOCK_50(system_clk)',1),('.FILE_H_CLK(CLOCK_50)','.FILE_H_CLK(system_clk)',1),('.sys_clk(CLOCK_50)','.sys_clk(system_clk)',1)]:
  need(s.count(a)==n,'clock inventory '+a+' '+str(s.count(a)));s=s.replace(a,b)
 s=once(s,'.DOCUMENT_CONTINUITY(1)) authority_provider','.DOCUMENT_CONTINUITY(1),.HEARTBEAT_TICKS(225000000)) authority_provider')
 s=once(s,'atlas_file_board_services #(.DOCUMENT_PROFILE(1))','atlas_file_board_services #(.DOCUMENT_PROFILE(1),.SYSTEM_CLOCK_HZ(45_000_000))')
 s=once(s,'.NATIVE_LITERAL_FONT(1)) core','.NATIVE_LITERAL_FONT(1),.SYSTEM_CLOCK_HZ(45_000_000)) core')
 old='''        atlas_diag_hdmi_init #(.WIDE_720(WIDE_720),.HD_720P(NATIVE_720P),.HALF_PERIOD(I2C_HALF),.WAIT_TICKS(I2C_WAIT)) hdmi(.clk(system_clk),.rst(~qualified_key0_n||(NATIVE_720P&&!pixel_clock_ready)),.scl_in(HDMI_I2C_SCL),.sda_in(HDMI_I2C_SDA),
            .scl_low(scl_low),.sda_low(sda_low),.ready(hdmi_ready),.failed(hdmi_failed));'''
 new='''        atlas_adv7513_cold_hdmi #(.HALF_PERIOD(I2C_HALF),.WAIT_TICKS(I2C_WAIT),.POWER_SETTLE_CYCLES(225000),.POLL_CYCLES(4500000)) hdmi(
            .clk(system_clk),.rst(~qualified_key0_n||(NATIVE_720P&&!pixel_clock_ready)),.scl_in(HDMI_I2C_SCL),.sda_in(HDMI_I2C_SDA),
            .scl_low(scl_low),.sda_low(sda_low),.ready(hdmi_ready),.failed(hdmi_failed),
            .hpd_detected(),.sink_detected(),.powered(),.pll_locked());'''
 return once(s,old,new)
SDC='''# Source-only 45 MHz profile. Clock targets must exist in the actual fit.
create_clock -name board_ref -period 20.000 [get_ports CLOCK_50]
derive_pll_clocks
set sys_clocks [get_clocks {*system_pll*PLL_OUTPUT_COUNTER|divclk}]
set pix_clocks [get_clocks {*native_pixel*PLL_OUTPUT_COUNTER|divclk}]
if {[get_collection_size $sys_clocks] != 1 || [get_collection_size $pix_clocks] != 1} {error "Missing/ambiguous generated Atlas16 system or pixel PLL clock"}
foreach_in_collection c $sys_clocks {
  set sys_name [get_clock_info -name $c]
  if {abs([get_clock_info -period $c]-1000.0/45.0)>0.002} {error "Actual system PLL must be 45 MHz"}
}
foreach_in_collection c $pix_clocks {
  set pix_name [get_clock_info -name $c]
  if {abs([get_clock_info -period $c]-1000.0/74.25)>0.002} {error "Actual pixel PLL must be 74.25 MHz"}
  set pix_target [get_clock_info -targets $c]
  set pix_wave [get_clock_info -waveform $c]
  if {abs([lindex $pix_wave 0])>0.10 || abs([lindex $pix_wave 1]-[lindex $pix_wave 0]-[get_clock_info -period $c]/2)>0.10} {error "Pixel PLL phase/duty mismatch"}
}
if {[get_collection_size $pix_target]!=1} {error "Ambiguous pixel clock target"}
create_generated_clock -name hdmi_fwd -source $pix_target -master_clock $pix_name -divide_by 1 -invert [get_ports HDMI_TX_CLK]
set hdmi_data [get_ports {HDMI_TX_D[*] HDMI_TX_DE HDMI_TX_HS HDMI_TX_VS}]
if {[get_collection_size $hdmi_data]!=27} {error "Incomplete HDMI pins"}
set_output_delay -clock [get_clocks hdmi_fwd] -max 3.8 $hdmi_data
set_output_delay -clock [get_clocks hdmi_fwd] -min -3.3 $hdmi_data
derive_clock_uncertainty
# No blanket clock cuts. First actual reports must identify the exact synchronizer, reset and bus paths.
'''
def extract_r8(path):
 need(sha(path.read_bytes())==R8_PIN,'not exact R8 kit')
 with zipfile.ZipFile(path) as outer:
  raw=outer.read('Atlas16-Document-v4-Rebuild-Fit-R8/source-map-r8.zip')
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  names=z.namelist();need(len(names)==len(set(names)),'duplicate R8 member');rows={}
  for n in names:
   p=PurePosixPath(n);need(not p.is_absolute() and '..' not in p.parts and len(p.parts)>=2,'unsafe R8 member');rows['/'.join(p.parts[1:])]=z.read(n)
 expected={n:h for h,n in (line.split('  ',1) for line in rows.pop('SOURCE-SHA256SUMS').decode().splitlines())}
 need(set(rows)==set(expected) and all(sha(b)==expected[n] for n,b in rows.items()),'R8 manifest mismatch')
 for n,h in PINS.items():need(sha(rows['rtl/'+n])==h,'R8 source pin mismatch '+n)
 return rows
def generate(base,out):
 need(not out.exists() and not out.is_symlink(),'refuse overwrite');rows=extract_r8(base);out.mkdir()
 # Keep archived 79 RTL inputs, never the legacy Qsys hash or old generated clock SDC.
 rtl=out/'rtl';rtl.mkdir();patches={'atlas_file_document_continuity_board_top.sv':patch_shell,'atlas16_top.sv':patch_core,'sound_chip.sv':patch_sound,'atlas_file_board_services.sv':patch_services}
 for n,b in rows.items():
  if not n.startswith('rtl/'):continue
  p=out/n;p.parent.mkdir(parents=True,exist_ok=True);p.write_bytes(patches[p.name](b.decode()).encode() if p.name in patches else b)
 for n in ('atlas_adv7513_reg_access.sv','atlas_adv7513_cold_policy.sv','atlas_adv7513_cold_hdmi.sv'):(rtl/n).write_bytes((ROOT/'Hardware/rom720_selftest'/n).read_bytes())
 for n in ('atlas_720_cell_coords.sv','atlas_720_classic_scanout.sv','atlas_720_display_mmio.sv','atlas_720_display_select.sv','atlas_720_shared_display.sv','atlas_720_text_mode.sv','atlas_854_burst_prefetch.sv','atlas_854_line_pool.sv','atlas_854_line_slot.sv','atlas_854_pipeline.sv','atlas_854_progress.sv','atlas_854_scanout.sv','atlas_854_text_mmio.sv','atlas_854_text_mode.sv'):
  need(not (rtl/n).exists(),'duplicate native dependency '+n);(rtl/n).write_bytes((ROOT/'Hardware/experimental'/n).read_bytes())
 (out/'atlas_native12x21.hex').write_bytes((ROOT/'Hardware/experimental/atlas_native12x21.hex').read_bytes())
 qsys=out/'qsys_source';derive(qsys);src=qsys/(MODULE+'.qsys');old=ET.parse(src).getroot();ET.ElementTree(retime_qsys(old)).write(src,encoding='UTF-8',xml_declaration=True)
 qmeta=qsys/(MODULE+'_source.json');qm=json.loads(qmeta.read_text());qm.update(source_sha256=sha(src.read_bytes()),source_clock_hz=45000000,clock_profile='document45_source_only');qmeta.write_text(json.dumps(qm,sort_keys=True,indent=2)+'\n')
 raw,_=boot_words();retimed=retime_rom(raw);need(sha(retimed)==NEW_PIN,'wrong patched ROM');(out/'instruction_store_45mhz.rom16le').write_bytes(retimed)
 (out/'atlas_document_v4_45.sdc').write_text(SDC)
 # Phase qualifier, HPS startup, generated Qsys and true PLL and physical fit are independent gates.
 meta=clock_contract();meta.update(system_pll_required='atlas_system_pll 50.0 MHz ref / 45.0 MHz outclk0 / phase 0 / duty 50 / locked / rst',pixel_pll_required='atlas_text_pixel_pll exact 74.242424 MHz outclk0 from 50 MHz ref',rom_sha256=NEW_PIN,qsys_sha256=sha(src.read_bytes()),board_shell_sha256=sha((rtl/'atlas_file_document_continuity_board_top.sv').read_bytes()),qsys_generated_verified=False,host_clock_build_required=45000000,full_hps_boot_qualified=False)
 (out/'source-profile.json').write_text(json.dumps(meta,sort_keys=True,indent=2)+'\n')
 print('PASS exact R8-derived source profile; NOT a Quartus fit or board image')
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__);p.add_argument('r8',type=Path);p.add_argument('out',type=Path);a=p.parse_args();generate(a.r8,a.out)
