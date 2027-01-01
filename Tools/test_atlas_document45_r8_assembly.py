#!/usr/bin/env python3
"""Audit the actual fit-bound R8 assembly, reject altered evidence."""
import json,sys
from pathlib import Path
from atlas_document45_r8_assembly import load,validate

def main(kit,fit,coverage,coverkit,assembly):
    context,rows=load(kit,fit,coverage,coverkit,assembly)
    r=validate(context,rows)
    assert r['artifact_verified'] and r['exact_xml_semantics_match'] and r['exact_sequencer_match']
    assert r['hiof_count']==1 and r['handoff_count']==15 and not r['physical_access_allowed']
    def rejects(name,value):
        try:validate(context,{**rows,name:value})
        except (ValueError,KeyError):return
        raise AssertionError('accepted mutation '+name)
    m=json.loads(rows['identity.json']);m['programming_allowed']=True
    rejects('identity.json',json.dumps(m).encode())
    rejects('asm.exit-code',b'1\n')
    rejects('NOT-FOR-PROGRAMMING/atlas_document45_hid.rbf',b'bad')
    rejects('assembly/hps_isw_handoff/atlas_file_document_hps_hps_0/hps.xml',b'<hps/>')
    rejects('accepted/gate.json',b'{}')
    print('PASS real R8 assembly and exact handoff, five evidence mutations rejected')
if __name__=='__main__':main(*map(Path,sys.argv[1:]))
