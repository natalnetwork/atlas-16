#!/usr/bin/env python3
"""Actual R7 report inventory, plus mutations of the independently audited inputs."""
import sys
from pathlib import Path
from atlas_document45_r7_hps_io_audit import audit_inputs,load_inputs

def main(fit,kit,details,detailkit):
    data=load_inputs(fit,kit,details,detailkit)
    actual=audit_inputs(data)
    assert actual['vendor_ignored_counts']=={'hps_io_alias':72,'hps_ddr_internal':2}
    assert actual['alias_ports']==48
    assert actual['unconstrained']['input_paths']=={'fpga':10,'hps':79,'jtag':45}
    assert actual['unconstrained']['output_paths']=={'fpga':230,'hps':133,'jtag':5}
    assert all(x['calculated_controls']==26 and x['not_calculated']==6 for x in actual['mtbf'].values())
    assert actual['physical_access_allowed'] is False
    def reject(key,old,new):
        assert old in data[key]
        try:audit_inputs({**data,key:data[key].replace(old,new,1)})
        except ValueError:return
        raise AssertionError('mutant accepted '+key)
    reject('top',b'(HPS_ENET_TX_DATA[0])',b'(LED[0])')
    reject('top',b'(HPS_ENET_TX_DATA[0])',b'(HPS_ENET_TX_DATA[1])')
    reject('vendor',b'-from * -to [get_ports hps_io_hps_io_emac1_inst_TX_CLK]',b'-from [get_ports hps_io_hps_io_emac1_inst_TX_CLK] -to *')
    reject('ignored',b'hps_io_hps_io_emac1_inst_TX_CLK',b'hps_io_hps_io_emac1_inst_RX_CLK')
    reject('mtbf_slow_hot',b'Greater than 1 Billion',b'Not Calculated')
    reject('unconstrained',b'Unconstrained Input Port Paths  ; 134',b'Unconstrained Input Port Paths  ; 133')
    print('PASS actual R7 HPS I/O and MTBF audit, 6 malformed input mutations rejected')
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
