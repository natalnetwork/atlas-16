#!/usr/bin/env python3
"""Attribute CRC retirements in the actual pinned native owner publication."""
import argparse,hashlib,json,statistics,struct,subprocess,tempfile
from pathlib import Path
from atlas_dos_snapshot import LOW_RELOCATION,crc_routine
from atlas_dos_snapshot_integration import relocate
from hackasm import first_pass,second_pass
from hack_ref import Hack
from test_atlas_codesign_crc import assemble,oracle
ROOT=Path(__file__).resolve().parents[1]
def sha(b):return hashlib.sha256(b).hexdigest()
def main(args):
    candidate=args.candidate
    rom=(candidate/'instruction_store.rom16le').read_bytes()
    base_html=(args.base/'candidate.html').read_bytes()
    html=(candidate/'candidate.html').read_bytes()
    assert sha(rom)=='c8606ad25417408de255ee12075201dfd529b78e902848942f1b7724ea930f40'
    assert sha(html)=='544e10abfe2db133b88084c58fa7c4134fa8f989e0c915ee48ffdc169bd378aa'
    assert sha(base_html)=='abbf1bb02c17689e701842786b946a31dd5fc466613cc7ea4ddc2cc8600f4135'
    labels=json.loads((candidate/'labels.json').read_text())
    page,start=labels['WIDE_CHECK_CRC'];assert page==4
    routine=relocate(crc_routine()).replace('SNAP_CRC','WIDE_CHECK_CRC')
    lines=['@0']*start+routine.splitlines()
    symbols=first_pass(lines); n=len(symbols);words=[int(x,2) for x in second_pass(lines,symbols)][start:]
    assert len(symbols)==n
    actual=struct.unpack_from(f'<{len(words)}H',rom,2*(start+8192*page))
    assert tuple(words)==actual,'linked CRC differs from exact relocated source'
    end=start+len(words)
    assert all(labels[k]==[page,symbols[k]] for k in ('WIDE_CHECK_CRC','WIDE_CHECK_CRC_WORD','WIDE_CHECK_CRC_BIT','WIDE_CHECK_CRC_LO','WIDE_CHECK_CRC_NOXOR'))
    p=dict(page=page,start=start,end=end,buf=LOW_RELOCATION[450],hi=LOW_RELOCATION[281],lo=LOW_RELOCATION[282],return_addr=LOW_RELOCATION[299])
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'params';path.write_text(json.dumps(p));tmp=Path(d)/'trace.json'
        subprocess.run(['node',str(ROOT/'Software/simulator/profile_atlas_codesign_owner_crc.cjs'),str(args.base/'candidate.html'),str(candidate/'candidate.html'),str(args.vectors),str(tmp),str(path)],check=True,timeout=240)
        ledger=json.loads(tmp.read_text())
    # Same exact unrelocated source verified by the independent functional
    # instruction interpreter for every real, captured canonical buffer.
    native,stop=assemble(crc_routine())
    for pair in ledger['pairs']:
        assert 0<pair['crcRetirements']<pair['extra']
        assert len(pair['records'])==84
        for record in pair['records']:
            c=Hack();c.ram[450:469]=record['words'];c.ram[299]=stop;n=0
            while c.pc!=stop:
                c.step(native[c.pc]);n+=1
                assert n<20000
            assert n==record['retirements'],(n,record['retirements'])
            assert ((c.ram[281]<<16)|c.ram[282])==oracle(record['words'])==int(record['crc'],16)
        # Keep no record bytes in public report (not required for reproduction).
        counts=[r['retirements'] for r in pair.pop('records')]
        pair['retirement_profile']={'min':min(counts),'median':statistics.median(counts),'max':max(counts),'count':len(counts)}
    ledger.update(schema='atlas-codesign-native-owner-crc-v1',measurement='actual linked ROM native CRC retirements in functional SDK fixture (not physical clocks), exact source and independently executed captured buffers; otherDelta includes all remaining changes and IRQ/background differences',rom_sha256=sha(rom),candidate_html_sha256=sha(html),baseline_html_sha256=sha(base_html),crc_region=p,crc_rom_words=len(words))
    args.report.write_text(json.dumps(ledger,indent=2)+'\n')

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('base',type=Path);p.add_argument('candidate',type=Path);p.add_argument('vectors',type=Path);p.add_argument('--report',type=Path,required=True);main(p.parse_args())
