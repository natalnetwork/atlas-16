#!/usr/bin/env python3
"""Synthetic expected UART markers; no claim of real hardware."""
from review_atlas_r8_isolated_uart import review
LOG='''U-Boot SPL 2017.03+
Trying to boot from MMC1
U-Boot 2017.03+
DRAM:  1 GiB
Atlas16 R8 pinned isolation diagnostic; no command shell
Atlas16 isolation readback: bridges=00000007 ports=00000000 handoff=00000007/00000001/000001ff
Atlas16 isolation readback: bridges=00000007 ports=00000000 handoff=00000007/00000001/000001ff
Atlas16: pinned isolated Linux and disabled-provider DTB verified; no FPGA load
Starting kernel ...
Atlas16 isolation-only userspace; no device admission.
'''
def main():
    good=review(LOG);assert good['expected_uart_sequence'] and not good['physical_access_allowed'] and not good['cold_power_proven']
    for bad in [
        LOG.replace('ports=00000000','ports=00000001',1),
        LOG.replace('bridges=00000007','bridges=00000003',1),
        LOG.replace('000001ff','000003ff',1),
        LOG.replace('Starting kernel ...','Starting kernel ...\nKernel panic - not syncing: test'),
        LOG.replace('Starting kernel ...','reading menu.rbf\nStarting kernel ...'),
        LOG.replace('Starting kernel ...','Atlas16 isolated boot stopped (-9)\nStarting kernel ...'),
        LOG.replace('Starting kernel ...','U-Boot SPL 2017.03+\nStarting kernel ...'),
        LOG.replace('Atlas16 isolation-only userspace; no device admission.',''),
        LOG+LOG,
        LOG.replace('Atlas16: pinned isolated Linux','Atlas16: unpinned Linux'),
    ]:assert not review(bad)['expected_uart_sequence']
    print('PASS expected UART sequence and ten wrong/partial/duplicate logs refused')
if __name__=='__main__':main()
