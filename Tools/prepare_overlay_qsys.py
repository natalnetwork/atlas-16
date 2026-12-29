#!/usr/bin/env python3
"""Separate, ungenerated LW ATB1 Qsys source. No physical access."""
import argparse,hashlib,json,shutil,tempfile,xml.etree.ElementTree as ET
from pathlib import Path
from prepare_hps_ddr import derive as derive_ddr
from verify_extended_hps import require

ROOT=Path(__file__).resolve().parents[1]
MODULE='atlas_overlay_hps'
INSTANCE='overlay_ingress'
COMPONENT='atlas_overlay_register_cdc'
OFFSET=0x40000
SPAN=256
SOURCE_FILES=('atlas_overlay_register_cdc.sv','atlas_ne2000_cdc_mailbox.sv')
COMPONENT_TCL=COMPONENT+'_hw.tcl'
EXPORTS={
    'overlay_device_clk':('device_clock','clock'),
    'overlay_device':('device_link','conduit'),
    'overlay_supervisor':('supervisor','conduit'),
    'overlay_host':('host_status','conduit')
}
STAGE_A=ROOT/'Hardware/stage_a/hack_hps_sys.sopcinfo'
def sha(path):return hashlib.sha256(path.read_bytes()).hexdigest()

def stage_a_aperture():
    """Derive available relative range from checked-in Stage A evidence."""
    root=ET.parse(STAGE_A).getroot()
    require(OFFSET%SPAN==0 and SPAN==4*64,'unaligned proposed relative map')
    def blocks(mod,iface):
        xs=root.findall(f".//module[@name='{mod}']/interface[@name='{iface}']")
        require(len(xs)==1,'ambiguous Stage A metadata '+mod+'.'+iface)
        return xs[0].findall('memoryBlock')
    for mod,iface in (('hps_0','h2f_lw_axi_master'),('hps_0_bridges','h2f_lw')):
        bs=blocks(mod,iface)
        bridge=[b for b in bs if b.findtext('name')=='mm_bridge_0.s0']
        require(len(bridge)==1 and int(bridge[0].findtext('baseAddress'),0)+int(bridge[0].findtext('span'),0)==OFFSET,
                'proposed direct endpoint is not immediately outside verified Stage A bridge')
        for b in bs:
            base=int(b.findtext('baseAddress'),0);size=int(b.findtext('span'),0)
            require(size>0 and (base+size<=OFFSET or base>=OFFSET+SPAN),'Stage A relative collision '+str(b.findtext('name')))
    for mod in ('hps_0_arm_a9_0','hps_0_arm_a9_1'):
        bs=blocks(mod,'altera_axi_master')
        container=[b for b in bs if b.findtext('name')=='hps_0_bridges.axi_h2f_lw']
        require(len(container)==1 and int(container[0].findtext('span'),0)>=OFFSET+SPAN,'proposed extent outside LW container')
        base=int(container[0].findtext('baseAddress'),0)+OFFSET
        for b in bs:
            if b is container[0]:continue
            start=int(b.findtext('baseAddress'),0);size=int(b.findtext('span'),0)
            require(size>0 and (start+size<=base or start>=base+SPAN),'Stage A ARM map collision '+str(b.findtext('name')))
    return sha(STAGE_A)

def derive(destination:Path):
    destination=destination.absolute()
    if destination.exists():raise FileExistsError(destination)
    evidence=stage_a_aperture()
    destination.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='atlas-overlay-source-',dir=destination.parent) as tmp:
        work=Path(tmp)/'profile';derive_ddr(work,True)
        old=work/'atlas_ddr_hps.qsys';tree=ET.parse(old);q=tree.getroot()
        before={m.get('name'):ET.tostring(m) for m in q.findall('module')}
        require(INSTANCE not in before and not any(m.get('kind')==COMPONENT for m in q.findall('module')),'overlay component already present')
        q.insert(list(q).index(q.find('connection')),ET.Element('module',{'name':INSTANCE,'kind':COMPONENT,'version':'1.0','enabled':'1'}))
        for name,(internal,kind) in EXPORTS.items():
            require(not any(i.get('name')==name for i in q.findall('interface')),'export collision')
            q.insert(list(q).index(q.find('module')),ET.Element('interface',{'name':name,'internal':INSTANCE+'.'+internal,'type':kind,'dir':'end'}))
        def connect(kind,start,end):
            c=ET.Element('connection',{'kind':kind,'version':'25.1','start':start,'end':end})
            q.insert(list(q).index(q.find('interconnectRequirement')),c)
            return c
        slave=connect('avalon','hps_0.h2f_lw_axi_master',INSTANCE+'.slave')
        for name,value in [('arbitrationPriority','1'),('baseAddress',f'0x{OFFSET:08x}'),('defaultConnection','false')]:
            ET.SubElement(slave,'parameter',{'name':name,'value':value})
        connect('clock','clk_0.clk',INSTANCE+'.clock_sink')
        connect('reset','clk_0.clk_reset',INSTANCE+'.reset_sink')
        connect('reset','hps_0.h2f_reset',INSTANCE+'.reset_sink')
        for p in q.findall('parameter'):
            if p.get('name')=='projectName':p.text=MODULE+'.qpf'
        require(all(ET.tostring(q.find(f'module[@name="{name}"]'))==data for name,data in before.items()),'base module changed')
        tree.write(work/(MODULE+'.qsys'),encoding='UTF-8',xml_declaration=True);old.unlink()
        (work/'atlas_ddr_hps.qpf').unlink();(work/'atlas_ddr_hps.qsf').unlink()
        ip=work/'ip'/COMPONENT;ip.mkdir()
        for name in SOURCE_FILES:shutil.copyfile(ROOT/'Hardware'/name,ip/name)
        shutil.copyfile(ROOT/'Hardware/hps_extended'/COMPONENT_TCL,ip/COMPONENT_TCL)
        (work/(MODULE+'.qpf')).write_text('QUARTUS_VERSION = "25.1"\nPROJECT_REVISION = "'+MODULE+'"\n')
        (work/(MODULE+'.qsf')).write_text('set_global_assignment -name FAMILY "Cyclone V"\nset_global_assignment -name DEVICE 5CSEBA6U23I7\nset_global_assignment -name IP_SEARCH_PATHS "./ip/**/*"\nset_global_assignment -name QSYS_FILE '+MODULE+'.qsys\n')
        manifest={'status':'proposed_source_only_not_generated','system':MODULE,'component':COMPONENT,'instance':INSTANCE,
          'relative_offset_bytes':OFFSET,'span_bytes':SPAN,'word_bytes':4,'address_units':'WORDS','physical_access_allowed':False,
          'stage_a_metadata_sha256':evidence,'qsys_source_sha256':sha(work/(MODULE+'.qsys')),
          'component_source_sha256':{n:sha(ip/n) for n in (*SOURCE_FILES,COMPONENT_TCL)},
          'trusted_supervisor':'external_device_clock_only','generated_review_required':True}
        (work/(MODULE+'_source.json')).write_text(json.dumps(manifest,indent=2,sort_keys=True)+'\n')
        destination.mkdir(exist_ok=False)
        for p in work.iterdir():
            if p.is_dir():shutil.copytree(p,destination/p.name)
            else:shutil.copyfile(p,destination/p.name)
    print('PASS source-only relative ATB1 Qsys profile; no generated or physical access')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('destination',type=Path);a=p.parse_args()
    derive(a.destination)
