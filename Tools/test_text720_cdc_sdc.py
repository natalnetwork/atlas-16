"""Static checks for bounded CDC false paths and registered HDMI output.
Actual timing remains Quartus acceptance only; Tcl syntax/selection is a
fixture, not a replacement for the vendor timing engine.
"""
from pathlib import Path
import re
import subprocess
import unittest
ROOT=Path(__file__).resolve().parents[1]
P=ROOT/'Hardware/text720_selftest'

class TimingPatchTests(unittest.TestCase):
    def test_select_real_output_not_vco(self):
        s=(P/'atlas_text720_diag.sdc').read_text()
        self.assertIn('get_clocks {*PLL_OUTPUT_COUNTER|divclk}',s)
        self.assertIn('get_collection_size $candidates] != 1',s)
        self.assertIn('1000.0/74.25',s)
        self.assertIn('> 0.002',s)
        self.assertIn('-invert [get_ports HDMI_TX_CLK]',s)
        self.assertIn('set_output_delay -clock [get_clocks hdmi_fwd] -max 3.8',s)
        self.assertIn('set_output_delay -clock [get_clocks hdmi_fwd] -min -3.3',s)
    def test_exact_cdc_targets_not_clock_wide(self):
        s=(P/'atlas_text720_diag.sdc').read_text()
        for name in ('hdmi_ready_sync[0]','req_sync[0]','ack_sync[0]','front_valid_sync[0]',
                     'pixel_reset_pipe[0]','pixel_reset_pipe[1]','sys_qualified[3]'):
            self.assertIn(name,s)
        self.assertEqual(len(re.findall(r'^set_false_path\b',s,re.M)),6)
        self.assertNotRegex(s,r'(?m)^\s*(set_clock_groups|set_multicycle_path)\b')
        self.assertNotRegex(s,r'(?m)^set_false_path.*-to \[get_clocks')
    def test_recorded_clock_and_node_names(self):
        for mode in ('good','no_pll','two_pll','bad_period','bad_phase','no_reg','duplicate_reg'):
            with self.subTest(mode=mode):
                r=subprocess.run(['tclsh',str(P/'tb_text720_constraints.tcl'),mode,
                                  str(P/'atlas_text720_diag.sdc')],capture_output=True,text=True)
                self.assertEqual(r.returncode,0,r.stderr)
                self.assertIn('PASS' if mode=='good' else 'Rejected',r.stdout)
    def test_io_ff_and_qsf(self):
        s=(P/'atlas_text720_diag_top.sv').read_text()
        self.assertNotRegex(s,r'assign HDMI_TX_(?:HS|VS|DE|D)\s*=')
        for n in ('HDMI_TX_HS','HDMI_TX_VS','HDMI_TX_DE','HDMI_TX_D'):
            self.assertRegex(s,rf'{n}\s*<=')
        q=(P/'atlas_text720_diag.qsf').read_text()
        targets=re.findall(r'^set_instance_assignment -name FAST_OUTPUT_REGISTER ON -to (\S+)$',q,re.M)
        self.assertEqual(set(targets),{'HDMI_TX_HS','HDMI_TX_VS','HDMI_TX_DE',*(f'HDMI_TX_D[{i}]' for i in range(24))})
        self.assertEqual(len(targets),27)
        self.assertIn('OPTIMIZE_FOR_METASTABILITY ON',q)
if __name__=='__main__':unittest.main()
