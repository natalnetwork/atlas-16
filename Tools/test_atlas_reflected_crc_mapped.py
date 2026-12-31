"""Formal binary-state equivalence and reset proof for generic LUT6 mapping.

A raw four-state Verilog LUT truth-table simulation can be X-pessimistic
on uninitialized state despite a deterministic Boolean reset. Instead,
prove mapping by induction and reset from arbitrary defined binary
initial values; the source RTL has the independent zlib simulation.
Not a physical FPGA timing/reset qualification.
"""
import argparse,json,re,subprocess
from pathlib import Path
from test_atlas_reflected_file_crc import D

def run(yosys,abc,mode):
    base=f'read_verilog -sv {D/"atlas_reflected_file_crc.sv"}; chparam -set PARALLEL {mode} atlas_reflected_file_crc; synth -noabc -top atlas_reflected_file_crc; '
    mapping=f'abc -exe {abc} -lut 6; opt_clean; '
    equiv=base+'design -stash gold; design -load gold; '+mapping+'design -stash gate; design -reset; design -copy-from gold -as gold atlas_reflected_file_crc; design -copy-from gate -as gate atlas_reflected_file_crc; equiv_make gold gate equiv; hierarchy -top equiv; equiv_simple; equiv_induct -seq 2; equiv_status -assert'
    r=subprocess.check_output([yosys,'-Q','-p',equiv],text=True)
    m=re.search(r'Of those cells (\d+) are proven and 0 are unproven',r);assert m and 'Equivalence successfully proven!' in r
    proved=int(m.group(1))
    # With all state bits arbitrary but defined, one explicit reset edge
    # must force every retained state and expose no status/old result.
    # Mode/count/control/CRC checked directly, as well as output words.
    proofs=0
    for offset in (2,4,5):
        reset='sat -seq 2 -set-def-inputs -set-init-def -set-at 1 rst 1 -set-at 2 rst 0 -set-at 2 trusted_live 1 -set-at 2 service_active 1 -set-at 2 irq_context 0 -set-at 2 select 1 -set-at 2 read_intent 1 -set-at 2 write_intent 0 -set-at 2 offset '+str(offset)+' -prove rdata 0 -prove active 0 -prove fault 0 -prove accepted 0 -prove mode 0 -prove crc 4294967295 -prove busy 0'
        if mode==0:reset+=' -prove serial_bits.data 0 -prove serial_bits.remaining 0'
        reset+=' -prove-skip 1 -verify'
        for stage in ('',mapping):
            text=subprocess.check_output([yosys,'-Q','-p',base+stage+reset],text=True)
            assert 'SAT proof finished - no model found: SUCCESS!' in text
            proofs+=1
    print('PASS',mode,'parallel:',proved,'equivalence obligations;',proofs,'arbitrary-defined-state reset proofs')
    return dict(equivalence_obligations=proved,unproven=0,reset_proofs=proofs,physical=False)

if __name__=='__main__':
 p=argparse.ArgumentParser();p.add_argument('--yosys',required=True,type=Path);p.add_argument('--abc',required=True,type=Path);p.add_argument('--report',type=Path);a=p.parse_args()
 r={str(mode):run(str(a.yosys.resolve()),str(a.abc.resolve()),mode) for mode in (0,1)}
 if a.report:a.report.write_text(json.dumps(r,indent=2)+'\n')
