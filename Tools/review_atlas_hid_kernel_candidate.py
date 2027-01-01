#!/usr/bin/env python3
"""Read-only review of the linked AFSM5 kernel candidate.

Requires the separately verified R7 source/build, its original baseline
config, current staged source and completed new build. No boot, device
access, installation, or authorization of a physical provider.
"""
import argparse
import json
import os
import re
import subprocess
from pathlib import Path
from build_atlas_protected_kernel_candidate import validate_stage
from prepare_atlas_protected_kernel import DRIVER_FILES, sha, regular, require
from review_atlas_seccomp_kernel_candidate import review as review_seccomp

ROOT = Path(__file__).resolve().parents[1]
DELTA = {
    'atlas_hps_resource_map.c',
    'atlas_hps_resource_map.h',
    'atlas_hps_transport_chrdev.c',
    'atlas_hps_transport_core.c',
    'atlas_hps_transport_core.h',
    'atlas_hps_continuity_policy.c',
    'atlas_hps_continuity_policy.h',
}
REQUIRED_CONFIG = (
    'CONFIG_INPUT_EVDEV=y', 'CONFIG_HID_GENERIC=y', 'CONFIG_USB_HID=y',
    'CONFIG_USB_DWC2_HOST=y', 'CONFIG_SECCOMP=y', 'CONFIG_SECCOMP_FILTER=y',
)
NEW_SYMBOL = 'atlas_continuity_bind_profile'
LINKED_SYMBOLS = (
    NEW_SYMBOL, 'atlas_continuity_bind', 'atlas_kio_map_validate_profile',
    'atlas_kio_core_init_profile', 'atlas_kio_core_dispatch',
    'atlas_kio_core_user_call', 'atlas_kio_platform_resources_validate_profile',
    'atlas_kio_chrdev_register', 'atlas_kio_kernel_program',
)

def source_delta(old, new, expected):
    require(set(old['files']) == set(new['files']) == set(expected) == set(DRIVER_FILES),
            'unexpected driver inventory')
    require({k:v for k,v in old.items() if k != 'files'} ==
            {k:v for k,v in new.items() if k != 'files'}, 'non-driver manifest changed')
    require(new['files'] == expected, 'candidate driver does not match reviewed source')
    changed = {k for k in expected if old['files'][k] != new['files'][k]}
    require(changed == DELTA, 'unexpected R7-to-AFSM5 source delta')
    return {k:[old['files'][k],new['files'][k]] for k in sorted(changed)}

def check_stage_diff(old, new):
    # Compare every source file without dereferencing links. Changes outside
    # the explicit driver list and the corresponding manifest are rejected.
    old, new = old.resolve(), new.resolve()
    paths = {'atlas16-source-manifest.json'} | {
        'drivers/fpga/atlas16/'+name for name in DELTA
    }
    wanted = {f'Files {old/p} and {new/p} differ' for p in paths}
    result = subprocess.run(['diff','-qr','--no-dereference',str(old),str(new)],
                            text=True,capture_output=True,env=dict(os.environ,LC_ALL='C'))
    require(result.returncode == 1 and not result.stderr and
            set(result.stdout.splitlines()) == wanted, 'unexpected staged source differences')
    return len(wanted)

def defined_global(info, name):
    return [l for l in info.splitlines()
            if re.search(r'\bFUNC\b\s+GLOBAL\s+\S+\s+\d+\s+' +
                         re.escape(name) + r'\s*$', l)]

def check_symbols(old, new):
    require(not defined_global(old, NEW_SYMBOL), 'unexpected AFSM5 symbol in old R7')
    for name in LINKED_SYMBOLS:
        require(len(defined_global(new, name)) == 1, 'missing or ambiguous ARM symbol '+name)

def review(old_source, old_out, baseline_config, source, out):
    require(old_source.resolve() != source.resolve() and old_out.resolve() != out.resolve(),
            'candidate must be separate')
    old = validate_stage(old_source)
    new = validate_stage(source)
    expected = {name:sha(ROOT/'Software/driver'/name) for name in DRIVER_FILES}
    delta = source_delta(old,new,expected)
    source_differences = check_stage_diff(old_source, source)
    prior = review_seccomp(old_source,old_out,baseline_config)
    candidate = review_seccomp(source,out,baseline_config)
    cfg = regular(out/'.config').read_bytes()
    require(cfg == regular(old_out/'.config').read_bytes(), 'resolved kernel config changed')
    require(all(v.encode() in cfg.splitlines() for v in REQUIRED_CONFIG),
            'HID/isolated service requirements absent')
    require(candidate['vmlinux_sha256'] != prior['vmlinux_sha256'] and
            candidate['zimage_sha256'] != prior['zimage_sha256'],
            'stale R7 kernel image')
    require(candidate['linked_initramfs_sha256'] == prior['linked_initramfs_sha256'],
            'isolated rootfs changed')
    def symbols(p):
        return subprocess.check_output(['readelf','-Ws',str(p)], text=True)
    check_symbols(symbols(old_out/'vmlinux'),symbols(out/'vmlinux'))
    hashes = {}
    for name in sorted(k for k in DELTA if k.endswith('.c')):
        obj = Path(name).with_suffix('.o')
        path = Path('drivers/fpga/atlas16')/obj
        before, after = sha(old_out/path), sha(out/path)
        require(before != after, 'stale driver object: '+name)
        hashes[name] = [before,after]
    candidate.update({
        'status':'protected_afsm5_kernel_linked_only',
        'r7_zimage_sha256':prior['zimage_sha256'],
        'driver_delta':delta, 'changed_arm_objects':hashes,
        'whole_stage_differences':source_differences,
        'afsm5_linked_symbols':list(LINKED_SYMBOLS),
        'target_usb_tested':False, 'provider_qualified':False,
        'physical_access_allowed':False, 'boot_qualified':False,
    })
    return candidate

if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    for name in ('old_source','old_out','baseline_config','source','out'):
        p.add_argument(name, type=Path)
    a = p.parse_args()
    print(json.dumps(review(a.old_source,a.old_out,a.baseline_config,a.source,a.out),
                     indent=2,sort_keys=True))
