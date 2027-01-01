#!/usr/bin/env python3
"""Compare reviewed real Qsys preliminary XML to synthetic final handoff XML.
Synthetic final documents are deliberately NOT physical HPS evidence.
"""
import argparse, hashlib, io, json, tempfile, zipfile
from pathlib import Path
from atlas_cv25_handoff_requirements import ENTITY, REQUIRED
from atlas_document_v4_handoff_preflight import PIN_NAMES, REV, collect
try:
    from atlas_cv25_handoff_xml import load_preliminary, review_final, compare, parse_rows
except ImportError as e:
    raise AssertionError('missing exact preliminary/final XML audit') from e

def refuse(call):
    try: call()
    except (ValueError, OSError): return
    raise AssertionError('invalid input admitted')

def main():
    p=argparse.ArgumentParser(); p.add_argument('qsys',type=Path); p.add_argument('r3kit',type=Path); p.add_argument('--r4kit',type=Path); a=p.parse_args()
    pre=load_preliminary(a.qsys,a.r3kit)
    assert pre['inventory_count']==133 and len(pre['sequencer'])==4
    assert pre['counts']=={'hps':230,'emif':179},pre['counts']
    assert pre['review_only'] and not pre['physical_access_allowed']
    h,e=pre['xml']['hps'],pre['xml']['emif']
    r=compare(h,e,h,e); assert r['exact_xml_semantics_match'] and not r['boot_qualified']
    # Formatting and reordering are semantically irrelevant.
    s=h.replace(b"name='DEVICE_FAMILY' value='Cyclone V'",b"value=\"Cyclone V\" name=\"DEVICE_FAMILY\"")
    assert s!=h and compare(h,e,s,e)['exact_xml_semantics_match']
    # A bridge mask and DDR PLL change must never be treated as equal.
    s=h.replace(b"name='F2SDRAM_READ_PORT_USED' value='0xF'",b"name='F2SDRAM_READ_PORT_USED' value='0x7'")
    assert s!=h
    r=compare(h,e,s,e); assert not r['exact_xml_semantics_match'] and r['hps']['changed']==['fpga_interfaces/config/F2SDRAM_READ_PORT_USED'],r
    s=e.replace(b'name="PLL_MEM_CLK_MULT" value="31"',b'name="PLL_MEM_CLK_MULT" value="30"')
    assert s!=e and compare(h,e,h,s)['emif']['changed']==['pll/define/PLL_MEM_CLK_MULT']
    s=h.replace(b"    <config name='DEVICE_FAMILY' value='Cyclone V' />\n",b''); assert s!=h and compare(h,e,s,e)['hps']['missing']==['system/config/DEVICE_FAMILY']
    s=h.replace(b'</system>',b"<config name='NEW_FINAL_SETTING' value='1'/></system>")
    assert compare(h,e,s,e)['hps']['added']==['system/config/NEW_FINAL_SETTING'] and not compare(h,e,s,e)['exact_xml_semantics_match']
    s=h.replace(b'</system>',b"<config name='DEVICE_FAMILY' value='Cyclone V'/></system>")
    refuse(lambda: compare(h,e,s,e)); refuse(lambda: parse_rows(b'<!DOCTYPE hps [<!ENTITY fail "no">]><hps/>','hps'))
    refuse(lambda: parse_rows(h.decode().encode('utf-16'),'hps'))
    refuse(lambda: compare(h,e,h.replace(b'</hps>',b'<unknown/></hps>'),e))
    with tempfile.TemporaryDirectory() as td:
        d=Path(td); root=d/'project'; root.mkdir(); pins={}
        # A self-consistent synthetic gate for unrelated source must not bind to R3.
        for n in PIN_NAMES:
            f=root/n; f.parent.mkdir(parents=True,exist_ok=True); f.write_bytes(b'fixture'); pins[n]=hashlib.sha256(b'fixture').hexdigest()
        gate=dict(revision=REV,fit_success=True,physical_access_allowed=False,pins=pins)
        z=d/'unrelated.zip'; collect(root,gate,z,False); refuse(lambda: review_final(pre,z,gate))
        # Construct only the actual pinned source files, without running any vendor tool.
        with zipfile.ZipFile(a.r3kit) as kit: raw=kit.read('Atlas16-Document-v4-Rebuild-Fit-R3/source-map-r3.zip')
        with zipfile.ZipFile(io.BytesIO(raw)) as source:
            for n in PIN_NAMES:
                if not n.startswith('qsys/'):(root/n).write_bytes(source.read('Atlas16-Document-v4-Map-R3/'+n))
        import tarfile
        with tarfile.open(a.qsys) as tar:
            for member in tar:
                n='qsys/'+member.name.removeprefix('./')
                if n in PIN_NAMES:(root/n).write_bytes(tar.extractfile(member).read())
        pins={n:hashlib.sha256((root/n).read_bytes()).hexdigest() for n in PIN_NAMES}
        gate=dict(revision=REV,fit_success=True,physical_access_allowed=False,pins=pins)
        z=d/'absent.zip'; collect(root,gate,z,False); r=review_final(pre,z,gate); assert not r['exact_xml_semantics_match'] and not r['handoff_requirements']['ready_for_converter_review']
        f=root/'hps_isw_handoff'/ENTITY; f.mkdir(parents=True)
        for n in REQUIRED: (f/n).write_bytes(h if n=='hps.xml' else e if n=='emif.xml' else pre['sequencer'][n])
        (f/'device.hiof').write_bytes(b'synthetic fixture'); z=d/'full.zip'; collect(root,gate,z,False)
        r=review_final(pre,z,gate); assert r['exact_xml_semantics_match'] and r['exact_sequencer_match'] and r['handoff_requirements']['ready_for_converter_review'] and not r['hiof_semantics_verified'] and not r['boot_qualified'] and not r['physical_access_allowed']
        # A sequencer source difference must be surfaced, even when XML matches.
        (f/'sequencer_auto.h').write_bytes(pre['sequencer']['sequencer_auto.h']+b'\n/* changed */\n')
        diffz=d/'sequencer-diff.zip'; collect(root,gate,diffz,False); diff=review_final(pre,diffz,gate)
        assert diff['exact_xml_semantics_match'] and not diff['exact_sequencer_match'] and diff['sequencer']['changed']==['sequencer_auto.h'] and not diff['boot_qualified']
        (f/'sequencer_auto.h').unlink(); missz=d/'sequencer-missing.zip'; collect(root,gate,missz,False); miss=review_final(pre,missz,gate)
        assert miss['sequencer']['missing']==['sequencer_auto.h'] and not miss['exact_sequencer_match'] and not miss['handoff_requirements']['ready_for_converter_review']
        # A ZIP with modified final bytes and old manifest refused.
        bad=d/'drift.zip'
        with zipfile.ZipFile(z) as zin, zipfile.ZipFile(bad,'w') as zout:
            for i in zin.infolist(): zout.writestr(i,b'<hps/>' if i.filename.endswith('/hps.xml') else zin.read(i))
        refuse(lambda: review_final(pre,bad,gate))
        # Exact source archive/kit cannot be replaced with random file.
        wrong=d/'wrong.zip'; wrong.write_bytes(b'not the R3 kit'); refuse(lambda: load_preliminary(a.qsys,wrong))
        # A re-created valid archive with one modified pinned Qsys XML must also be refused.
        changed=d/'changed-qsys.tar.gz'
        with tarfile.open(a.qsys) as old,tarfile.open(changed,'w:gz') as new:
            for member in old:
                if member.isfile():
                    raw=old.extractfile(member).read()
                    if member.name.endswith('/hps.pre.xml'):
                        raw+=b'\n'; member.size=len(raw)
                    new.addfile(member,io.BytesIO(raw))
                else:new.addfile(member)
        refuse(lambda: load_preliminary(changed,a.r3kit))
    if a.r4kit:
        r4=load_preliminary(a.qsys,a.r4kit);assert r4['profile']=='R4' and r4['source_pins']!=pre['source_pins'] and r4['xml_sha256']==pre['xml_sha256'] and r4['sequencer_sha256']==pre['sequencer_sha256']
    print('PASS 18 CV25 XML/sequencer audit groups: real preliminary source, synthetic final only; no boot permission')
if __name__=='__main__':main()
