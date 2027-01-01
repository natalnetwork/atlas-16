#!/usr/bin/env python3
"""Classify a verified inventory for the pinned Cyclone V 25.1 converter.
Inventory/requirements only; never execute the converter, qualify boot or program.
"""
from pathlib import PurePosixPath

ENTITY = 'atlas_file_document_hps_hps_0'
REQUIRED = frozenset(('hps.xml', 'emif.xml', 'sequencer_auto.h',
                      'sequencer_defines.h', 'sequencer_auto_ac_init.c',
                      'sequencer_auto_inst_init.c'))


def assess(inventory):
    if inventory.get('status') != 'handoff_inventory_only' or inventory.get('physical_access_allowed') is not False:
        raise ValueError('not a read-only handoff inventory')
    files = inventory.get('handoff_files')
    if not isinstance(files, dict):
        raise ValueError('missing inventory files')
    prefix = PurePosixPath('handoff') / ENTITY
    names = {p.name for n in files for p in (PurePosixPath(n),) if p.parent == prefix}
    hiof = sorted(n for n in names if n.endswith('.hiof'))
    missing = sorted(REQUIRED - names)
    return {'entity': ENTITY, 'missing': missing, 'hiof_count': len(hiof),
            'ready_for_converter_review': not missing and len(hiof) == 1,
            'boot_qualified': False, 'physical_access_allowed': False}
