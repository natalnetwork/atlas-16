"""Read-only DT bridge inventory must never be treated as hardware authority."""
from pathlib import Path
import tempfile
from review_hps_boot_evidence import review_bridge_nodes

ROLES={
    'lwhps2fpga':'altr,socfpga-lwhps2fpga-bridge',
    'hps2fpga':'altr,socfpga-hps2fpga-bridge',
    'fpga2hps':'altr,socfpga-fpga2hps-bridge',
    'fpga2sdram':'altr,socfpga-fpga2sdram-bridge',
    'manager':'altr,socfpga-fpga-mgr',
}
def seq(p,*names):
    p.write_bytes(b'\0'.join(x.encode() for x in names)+b'\0')
def fixture(root,case):
    (root/'soc').mkdir(parents=True)
    for role,compatible in ROLES.items():
        if case=='missing' and role=='fpga2sdram':continue
        n=root/'soc'/role;n.mkdir()
        seq(n/'compatible',compatible)
        if role!='manager':seq(n/'status','okay')
    d=root/'soc'/'fpga2sdram'
    if case=='disabled':seq(d/'status','disabled')
    if case=='default':(d/'status').unlink()
    if case=='invalid':(d/'status').write_bytes(b'okay') # missing NUL
    if case=='multiple-status':seq(d/'status','okay','disabled')
    if case=='malformed-compatible':(d/'compatible').write_bytes(ROLES['fpga2sdram'].encode())
    if case=='trailing-zeros':(d/'compatible').write_bytes(ROLES['fpga2sdram'].encode()+b'\0\0')
    if case=='duplicate-compatible':seq(d/'compatible',ROLES['fpga2sdram'],ROLES['fpga2sdram'])
    if case=='okay-alias':seq(d/'status','ok')
    if case=='root-disabled':seq(root/'status','disabled')
    if case=='parent-disabled':seq(root/'soc'/'status','disabled')
    if case=='wrong-role':seq(d/'compatible','altr,socfpga-hps2fpga-bridge')
    if case=='duplicate':
        n=root/'soc'/'duplicate';n.mkdir();seq(n/'compatible',ROLES['fpga2sdram']);seq(n/'status','okay')
    if case=='combined':seq(d/'compatible',ROLES['fpga2sdram'],ROLES['manager'])
    if case=='manager-disabled':seq(root/'soc'/'manager'/'status','disabled')
    if case=='no-soc':(root/'soc').rename(root/'other')
def main():
    cases=('good','disabled','missing','default','invalid','multiple-status','malformed-compatible','trailing-zeros','duplicate-compatible','okay-alias','root-disabled','parent-disabled','wrong-role','duplicate','combined','manager-disabled','no-soc')
    with tempfile.TemporaryDirectory() as td:
        for i,case in enumerate(cases):
            d=Path(td)/str(i);fixture(d,case)
            r=review_bridge_nodes(d)
            assert r['physical_access_allowed'] is False and r['runtime_state_verified'] is False,case
            assert set(r['nodes'])==set(ROLES),case
            assert r['declared_topology_ready']==(case in ('good','okay-alias')),(case,r)
            assert bool(r['blockers'])==(case not in ('good','okay-alias')),case
            if case=='disabled':assert r['nodes']['fpga2sdram']['status']=='disabled'
            if case=='missing':assert r['nodes']['fpga2sdram']['status']=='missing'
            if case=='default':assert r['nodes']['fpga2sdram']['status']=='default-okay'
            if case=='duplicate':assert r['nodes']['fpga2sdram']['status']=='ambiguous'
    print('PASS',len(cases),'read-only bridge topology cases (never physical access)')
if __name__=='__main__':main()
