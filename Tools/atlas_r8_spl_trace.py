#!/usr/bin/env python3
"""Instrument the pinned R8 SPL after its UART is initialized, file-only.
No new register actions, reset changes, bridge release or clock changes.
Only short UART markers are inserted around existing operations. A trace
build is diagnostic, not authorization to use FPGA/DDR resources.
"""
import argparse,hashlib,json,re,struct,zlib
from pathlib import Path
from prepare_atlas_isolated_uboot import SPL,SDR,replace_once
from review_atlas_uboot_source import require

def sha(b):return hashlib.sha256(b).hexdigest()
# Markers only at reachable operations after preloader_console_init();
# all original gates, errors and hardware effects remain byte-identical.
MARKS={
 SPL:[
  ('\tpreloader_console_init();\n','01 CONSOLE READY',False),
  ('\tif (sdram_mmr_init_full(0xffffffff) != 0) {','02 SDRAM MMR BEGIN',True),
  ('\tdebug("SDRAM: Calibrating PHY\\n");','08 CALIBRATION BEGIN',True),
  ('\tsdram_size = sdram_calculate_size();','09 CALIBRATION RETURNED',True),
  ('\tif (get_ram_size(0, sdram_size) != sdram_size) {','10 SIZE CHECK BEGIN',True),
  ('\t/* Configure simple malloc base pointer into RAM. */','11 FINAL BRIDGE ASSERT RETURNED',True),
  ('\tgd->malloc_base = CONFIG_SYS_TEXT_BASE + (1024 * 1024);\n','12 BOARD INIT RETURN',False)],
 SDR:[
  ('\tret = sdram_write_verify(&sdr_ctrl->fpgaport_rst, 0);\n\tif (ret || cfg->fpgaport_rst != 0x1ff)','03 FPGA PORT ASSERT BEGIN',True),
  ('\tsdr_load_regs(cfg);','04 CONTROLLER SETTINGS BEGIN',True),
  ('\t/* Publish exactly the generated candidate usage mask, never','05 CONTROLLER SETTINGS RETURNED',True),
  ('\t/* Final step - apply configuration changes */','06 APPLY CONFIG BEGIN',True),
  ('\tsdram_set_protection_config(0, sdram_calculate_size() - 1);','07 PROTECTION CONFIG BEGIN',True)]}

def marker(label):return '\tputs("Atlas16 SPL TRACE '+label+'\\n");\n'

def instrument_text(text,p):
    for anchor,label,before in MARKS[p]:
        # Anchors ending in newline allow after insertion at a full boundary.
        if before: text=replace_once(text,anchor,marker(label)+anchor)
        else: text=replace_once(text,anchor,anchor+marker(label))
    return text

def instrument(source,original_manifest):
    source=source.resolve(strict=True)
    r=json.loads(original_manifest.read_text());m=json.loads((source/'atlas-pinned-boot-source.json').read_text())
    require(r['source_sha256']==m['source_sha256'],'not the exact original boot source')
    require(all(sha((source/p).read_bytes())==h for p,h in r['source_sha256'].items()),'source drift')
    for p in MARKS:
        f=source/p;t=f.read_text();n=instrument_text(t,p)
        restored=n
        for _,label,_ in MARKS[p]:restored=replace_once(restored,marker(label),'')
        require(restored==t,'non-marker change');f.write_text(n)
    m['status']='pinned_r8_spl_trace_diagnostic_only';m['source_sha256']={p:sha((source/p).read_bytes()) for p in r['source_sha256']};m['trace_markers']=[label for p in MARKS for _,label,_ in MARKS[p]]
    (source/'atlas-pinned-boot-source.json').write_text(json.dumps(m,sort_keys=True,indent=2)+'\n');return m
def check_sfp_shape(b):
    require(262208<len(b)<2*1024*1024,'bounded SFP')
    require(all(b[i:i+65536]==b[:65536] for i in range(0,262144,65536)),'SPL copies differ')
    v,version,flags,length,zero,checksum=struct.unpack_from('<IBBHHH',b,0x40)
    require(v==0x31305341 and version==flags==zero==0 and 0<length*4<=65536 and sum(b[0x40:0x49])==checksum,'SPL header')
    h=b[262144:262208];magic,hcrc,t,size,load,entry,dcrc,os_id,arch,typ,comp,name=struct.unpack('>7I4B32s',h)
    require(magic==0x27051956 and size==len(b)-262208 and arch==2 and typ==5 and comp==0,'legacy header')
    require(zlib.crc32(h[:4]+bytes(4)+h[8:])&0xffffffff==hcrc and zlib.crc32(b[262208:])&0xffffffff==dcrc,'legacy CRC')

def replace_only_spl(raw,old,new):
    from atlas_r8_isolated_sd_image import verify_sfp,SFP_SHA,FAT_LBA,A2_LBA,BYTES
    require(sha(raw)=='c98c070ea927febe48ded01dd0142aa7338605214b8d4dee4b91ac3e03559495','exact original disk required')
    verify_sfp(old);check_sfp_shape(new)
    for rows in MARKS.values():
        for _,label,_ in rows:require(('Atlas16 SPL TRACE '+label).encode() in new[:65536],'missing compiled trace marker')
    combined=new[:262144]+old[262144:];check_sfp_shape(combined)
    a=A2_LBA*512;require(raw[a:a+len(old)]==old,'old SFP mismatch')
    out=raw[:a]+combined+raw[a+len(old):]
    require(len(raw)==len(out)==BYTES and out[:a]==raw[:a] and out[a+262144:]==raw[a+262144:] and out[a:a+262144]!=raw[a:a+262144],'non-SPL bytes changed')
    return out

def analyze(raw):
    """Find the last observed stage per attempt; never infer failure cause."""
    require(isinstance(raw,str) and 0<len(raw)<=2_000_000,'bounded trace text required')
    ordered={int(label.split()[0]):label for rows in MARKS.values() for _,label,_ in rows}
    attempts=[];invalid=[]
    for line in raw.splitlines():
        line=line.strip()
        if line.startswith('U-Boot SPL '):attempts.append([])
        elif line.startswith('Atlas16 SPL TRACE '):
            label=line.removeprefix('Atlas16 SPL TRACE ');m=re.match(r'^(\d{2}) ',label)
            if not attempts or not m or ordered.get(int(m.group(1)))!=label:
                invalid.append(line);continue
            n=int(m.group(1));a=attempts[-1]
            if n!=len(a)+1:invalid.append(line);continue
            a.append(label)
    return {'attempts':len(attempts),'stages_per_attempt':attempts,
            'last_observed_per_attempt':[a[-1] if a else None for a in attempts],
            'trace_valid':bool(attempts) and not invalid,'invalid_markers':invalid,
            'cold_power_proven':False,'physical_access_allowed':False,'root_cause_proven':False}

if __name__=='__main__':
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('source',type=Path);a.add_argument('original_manifest',type=Path);v=a.parse_args();print(json.dumps(instrument(v.source,v.original_manifest),indent=2,sort_keys=True))
