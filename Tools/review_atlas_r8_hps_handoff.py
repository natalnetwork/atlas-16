#!/usr/bin/env python3
"""Read-only Qsys handoff source audit from owner-provided exact R8 inputs.
No external vendor Tcl execution or redistributed vendor source. This
proves configuration provenance, not actual boot pinmux or timing."""
import argparse,collections,hashlib,json,re,tarfile,zipfile,xml.etree.ElementTree as ET
from pathlib import Path,PurePosixPath
from review_atlas_afsm_fit_evidence import require,sha
from review_atlas_afsm_r8_sync import KIT_SHA
EXPECTED={'EMAC1_Mode':'RGMII','USB1_Mode':'SDR','SDIO_Mode':'4-bit Data','SPIM1_Mode':'Single Slave Select','I2C0_Mode':'I2C','I2C1_Mode':'I2C','UART0_Mode':'No Flow Control','F2H_AXI_CLOCK_FREQ':'50000000','F2H_SDRAM0_CLOCK_FREQ':'50000000','H2F_LW_AXI_CLOCK_FREQ':'50000000','H2F_AXI_CLOCK_FREQ':'50000000','MEM_CLK_FREQ':'400.0'}
PORTS={'EMAC1','USB1','SDIO','SPIM1','I2C0','I2C1','UART0'}
BORDER_COUNTS={'usb1':20,'emac1':15,'gpio':12,'sdio':11,'spim1':4,'i2c0':4,'i2c1':4,'uart0':2}

def files(archive,kit):
    require(sha(kit.read_bytes())==KIT_SHA,'not the exact R8 kit')
    with zipfile.ZipFile(kit) as z:
        m=z.read('Atlas16-AFSM-TimingFix-R8/QSYS-SHA256SUMS').decode()
    hashes={p:h for h,p in (l.split('  ',1) for l in m.splitlines())}
    require(len(hashes)==133,'unexpected Qsys source inventory')
    require(archive.is_file() and archive.stat().st_size<=128_000_000,'invalid Qsys archive')
    out={};seen=set();total=0
    with tarfile.open(archive,'r:gz') as t:
        for i,e in enumerate(t):
            p=PurePosixPath(e.name);k=str(p)
            require(i<1000 and not p.is_absolute() and '..' not in p.parts and not e.issym() and not e.islnk(),'unsafe Qsys archive member')
            if e.isdir():continue
            require(e.isfile() and k not in seen and 0<=e.size<=120_000_000,'invalid Qsys archive member')
            seen.add(k);total+=e.size;require(total<=256_000_000,'Qsys archive size limit')
            if k in hashes:
                b=t.extractfile(e).read();require(len(b)==e.size and sha(b)==hashes[k],'Qsys source hash mismatch '+k);out[k]=b
    require(set(out)==set(hashes),'Qsys files missing from evidence')
    return out

def audit(rows):
    def suffix(t):
        names=[n for n in rows if n.endswith(t)];require(len(names)==1,'missing/multiple source '+t);return rows[names[0]]
    q=suffix('atlas_file_admin_hps.qsys');require(b'<!DOCTYPE' not in q.upper() and b'<!ENTITY' not in q.upper(),'unexpected XML entity')
    root=ET.fromstring(q);h=[x for x in root.iter('module') if x.attrib.get('name')=='hps_0'];require(len(h)==1 and h[0].attrib.get('kind')=='altera_hps' and h[0].attrib.get('version')=='25.1','wrong hard HPS module')
    p={x.attrib['name']:x.attrib.get('value') or x.text for x in h[0].findall('parameter')}
    require(all(p.get(k)==v for k,v in EXPECTED.items()),'unexpected HPS interface mode/clock')
    enabled={k.removesuffix('_PinMuxing') for k,v in p.items() if k.endswith('_PinMuxing') and v!='Unused'}
    require(enabled==PORTS and all(p[n+'_PinMuxing']=='HPS I/O Set 0' for n in PORTS),'unexpected HPS pinmux')
    require(p['LOANIO_Enable'].split(',').count('Yes')==0,'unexpected loaned HPS IO')
    b=suffix('hps_0_hps_io_border.sdc').decode('latin1');fl=[l.strip() for l in b.splitlines() if l.strip().startswith('set_false_path')]
    routes=collections.Counter()
    for line in fl:
        # Exactly one vendor hard port per command; never an unmatched
        # bare user fabric endpoint, note that actual wildcard opposite
        # endpoints are part of vendor generated SDC, not our constraints.
        match=re.fullmatch(r'set_false_path (?:-from \* -to \[get_ports (hps_io_hps_io_\w+)\]|-from \[get_ports (hps_io_hps_io_\w+)\] -to \*)',line)
        require(match,'unexpected generated HPS IO exception')
        target=match[1] or match[2];kind=re.match(r'hps_io_hps_io_([^_]+)_inst',target);require(kind,'unrecognized hard IO');routes[kind[1]]+=1
    require(dict(routes)==BORDER_COUNTS and len(fl)==72,'vendor IO exception inventory changed')
    f=suffix('hps_0_fpga_interfaces.sdc').decode('latin1');fl=[l.strip() for l in f.splitlines() if l.strip().startswith('set_false_path')]
    require(len(fl)==93 and all(re.fullmatch(r'set_false_path -(?:from|to) \[get_registers \{\*fpga_interfaces\|f2sdram~FF_\d+\}\]',l) for l in fl),'unexpected FPGA-interface vendor exception')
    reset_sdc=suffix('altera_reset_controller.sdc').decode('latin1');require(reset_sdc.count('set_false_path')==2,'generated reset constraints changed')
    v=suffix('/atlas_file_admin_hps.v').decode('latin1');resets={}
    for m in re.finditer(r'altera_reset_controller\s*#\((.*?)\)\s+(rst_controller\w*)\s*\((.*?)\);',v,re.S):
        pars=dict(re.findall(r'\.([A-Z_0-9]+)\s*\(([^()]*)\)',m[1]));conns=dict(re.findall(r'\.(\w+)\s*\(([^()]*)\)',m[3]))
        require(pars.get('OUTPUT_RESET_SYNC_EDGES')=='"deassert"' and pars.get('SYNC_DEPTH')=='2' and pars.get('MIN_RST_ASSERTION_TIME')=='3' and conns.get('clk')=='clk_clk','unexpected vendor reset controller')
        resets[m[2]]=(pars['NUM_RESET_INPUTS'],conns['reset_in0'].strip(),conns['reset_in1'].strip())
    require(resets=={'rst_controller':('1','~reset_reset_n',"1'b0"),'rst_controller_001':('1','~hps_0_h2f_reset_reset',"1'b0"),'rst_controller_002':('2','~reset_reset_n','~hps_0_h2f_reset_reset')},'unexpected reset source/domain')
    return {'verified_qsys_input_count':len(rows),'hard_pinmux_groups':sorted(enabled),'hard_io_modes_and_bridge_clocks':EXPECTED,'vendor_hps_io_exceptions':dict(routes),'vendor_f2sdram_register_exceptions':len(fl),'vendor_reset_controller_count':len(resets),'vendor_reset_sync_depth':2,'actual_boot_pinmux_verified':False,'physical_access_allowed':False,'privileged_driver_required':True}
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('archive',type=Path);p.add_argument('kit',type=Path);a=p.parse_args();print(json.dumps(audit(files(a.archive,a.kit)),indent=2,sort_keys=True))
