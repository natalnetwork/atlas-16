"""Compile a separate, read-only-qualified Device Tree source candidate.
No boot image assembly, device access, or bridge traffic change.
"""
import argparse,json,subprocess
from pathlib import Path
from prepare_atlas_protected_kernel import COMMIT,ARCHIVE_SHA,sha,regular,require
from review_hps_boot_evidence import BRIDGE_ROLES

DTS_PINS={
    'socfpga_cyclone5_de10_nano.dts':'36d7f660df55253a9ba11ebce615f304b91c3d7c99be94173af443574ad28a95',
    'socfpga.dtsi':'5401053b3a48944bf0fbb3152533b83aa8adfc37150709e470833166cc2a8ec6',
    'socfpga_cyclone5.dtsi':'f63581b243ddcf015c54338aebe1cce64b346e9d3f3c8eeaf600064506e66e99',
}
BRIDGES={
    'lwhps2fpga':'/soc/fpga_bridge@ff400000',
    'hps2fpga':'/soc/fpga_bridge@ff500000',
    'fpga2hps':'/soc/fpga-bridge@ff600000',
    'fpga2sdram':'/soc/fpga-bridge@ffc25080',
}
MANAGER='/soc/fpgamgr@ff706000'
DISABLED=('/MiSTer_fb','/soc/spi@fff00000','/soc/spi@fff00000/spiusb@0',
          '/soc/spi@fff01000','/soc/spi@fff01000/spibri@0','/soc/base_fpga_region')
RES='/reserved-memory'
WIN=RES+'/atlas16@30000000'
OWNER='/atlas16-ddr-owner'
MARKER='protected-source-candidate-v1'
CANDIDATE='''// Atlas16 protected SOURCE candidate only; not a boot image.
#include "socfpga_cyclone5_de10_nano.dts"

/ {
    chosen {
        atlas16,protected-candidate = "protected-source-candidate-v1";
    };
    reserved-memory {
        #address-cells = <1>;
        #size-cells = <1>;
        ranges;
        atlas16_window: atlas16@30000000 {
            compatible = "natalnetwork,atlas16-ddr-window";
            reg = <0x30000000 0x08000000>;
            phandle = <0x100>;
            no-map;
        };
    };
    atlas16-ddr-owner {
        compatible = "natalnetwork,atlas16-ddr-owner";
        memory-region = <&atlas16_window>;
        status = "disabled";
    };
    MiSTer_fb {
        status = "disabled";
    };
};

&spi0 {
    status = "disabled";
    spiusb@0 {
        status = "disabled";
    };
};
&spi1 {
    status = "disabled";
    spibri@0 {
        status = "disabled";
    };
};
&{/soc/base_fpga_region} {
    status = "disabled";
};

&fpga_bridge0 {
    status = "okay";
    /delete-property/ bridge-enable;
};
&fpga_bridge1 {
    status = "okay";
    /delete-property/ bridge-enable;
};
&fpga_bridge2 {
    status = "okay";
    /delete-property/ bridge-enable;
};
&fpga_bridge3 {
    status = "okay";
    /delete-property/ bridge-enable;
};
&fpgamgr0 {
    status = "okay";
};
'''
def fdt_tree(dtb,fdtget):
    """Read compiled data only; type bx preserves arbitrary base bytes."""
    require(0<regular(dtb).stat().st_size<=2*1024*1024,'unexpected DTB size')
    def get(*args):
        return subprocess.check_output([fdtget,*map(str,args)],text=True).strip()
    out={};todo=['/']
    while todo:
        n=todo.pop();require(n not in out and len(out)<4096,'duplicate or excessive DT node')
        props=get('-p',dtb,n).splitlines()
        require(len(set(props))==len(props) and len(props)<=256,'duplicate/excessive property')
        out[n]={k:bytes(int(v,16) for v in get('-t','bx',dtb,n,k).split()) for k in props}
        for c in get('-l',dtb,n).splitlines():todo.append(n.rstrip('/')+'/'+c)
    return out
def string(s):return s.encode()+b'\0'
def words(*v):return b''.join(x.to_bytes(4,'big') for x in v)
def expected_tree(base):
    t={k:dict(v) for k,v in base.items()}
    require(t['/']['model']==string('Terasic DE10-nano'),'unexpected board')
    require(t['/memory']['reg']==words(0,0x40000000),'unexpected memory geometry')
    require(RES not in t and OWNER not in t,'source already has a reservation/owner')
    require(all(v.get(k)!=words(0x100) for v in t.values() for k in ('phandle','linux,phandle')),'phandle 0x100 already assigned')
    for role,node in BRIDGES.items():
        require(t[node]['compatible']==BRIDGE_ROLES[role]+b'\0','unexpected bridge node')
        require('bridge-enable' not in t[node],'unexpected automatic bridge action in base')
        t[node]['status']=string('okay')
    require(t[MANAGER]['compatible']==BRIDGE_ROLES['manager']+b'\0','unexpected manager node')
    t[MANAGER]['status']=string('okay')
    for node in DISABLED:t[node]['status']=string('disabled')
    t['/chosen']['atlas16,protected-candidate']=string(MARKER)
    t[RES]={'#address-cells':words(1),'#size-cells':words(1),'ranges':b''}
    t[WIN]={'compatible':string('natalnetwork,atlas16-ddr-window'),'reg':words(0x30000000,0x08000000),'phandle':words(0x100),'no-map':b''}
    t[OWNER]={'compatible':string('natalnetwork,atlas16-ddr-owner'),'memory-region':words(0x100),'status':string('disabled')}
    return t
def verify(base,actual):
    expected=expected_tree(base)
    require(expected.keys()==actual.keys(),'unexpected DT nodes')
    for node in expected:
        require(expected[node].keys()==actual[node].keys(),'unexpected DT properties: '+node)
        for k,v in expected[node].items():
            require(v==actual[node][k],'unexpected compiled DT value: '+node+':'+k)
    return {'status':'protected_dtb_source_candidate_only','candidate_marker':MARKER,
            'bridge_nodes_declared_available':list(BRIDGES),'manager_declared_available':True,
            'owner_disabled':True,'reservation_base':0x30000000,'reservation_size':0x08000000,
            'protected_handoff_mask_verified':False,'runtime_state_verified':False,
            'physical_access_allowed':False,'boot_qualified':False}
def compile_dtb(src,out,cc,dtc,fdtget):
    m=json.loads(regular(src/'atlas16-source-manifest.json').read_text())
    require(m.get('commit')==COMMIT and m.get('archive_sha256')==ARCHIVE_SHA,'wrong source stage')
    require('bridge_patch' in m,'requires checked target bridge source patch')
    d=src/'arch/arm/boot/dts'
    for name,pin in DTS_PINS.items():require(sha(d/name)==pin,'target DTS source drift: '+name)
    require(not out.exists() and not out.is_symlink(),'output already exists')
    out.mkdir()
    cand=out/'atlas16-protected-candidate.dts';cand.write_text(CANDIDATE)
    for name,path in (('baseline',d/'socfpga_cyclone5_de10_nano.dts'),('candidate',cand)):
        pp=out/(name+'.pp.dts')
        with pp.open('wb') as f:
            subprocess.run([cc,'-E','-nostdinc','-I',str(src/'include'),'-I',str(d),
                            '-undef','-D__DTS__','-x','assembler-with-cpp',str(path)],stdout=f,check=True)
        subprocess.run([dtc,'-I','dts','-O','dtb','-o',str(out/(name+'.dtb')),str(pp)],check=True)
    r=verify(fdt_tree(out/'baseline.dtb',fdtget),fdt_tree(out/'candidate.dtb',fdtget))
    r.update(candidate_sha256=sha(out/'candidate.dtb'),baseline_sha256=sha(out/'baseline.dtb'))
    (out/'atlas16-dtb-review.json').write_text(json.dumps(r,indent=2,sort_keys=True)+'\n')
    print(json.dumps(r,indent=2,sort_keys=True))
def main():
    q=argparse.ArgumentParser(description=__doc__);q.add_argument('source',type=Path);q.add_argument('new_output',type=Path)
    q.add_argument('--cc',required=True);q.add_argument('--dtc',required=True);q.add_argument('--fdtget',required=True)
    a=q.parse_args();compile_dtb(a.source.absolute(),a.new_output.absolute(),a.cc,a.dtc,a.fdtget)
if __name__=='__main__':main()
