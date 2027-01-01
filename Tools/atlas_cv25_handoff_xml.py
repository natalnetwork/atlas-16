#!/usr/bin/env python3
"""Read-only exact Qsys preliminary / final Cyclone V XML comparison.
A matching XML inventory does not qualify the HIOF, sequencer C code, BSP,
bootloader, timing or physical board. Do not execute vendor inputs.
"""
import argparse, hashlib, io, json, re, tarfile, zipfile
import xml.etree.ElementTree as ET
from pathlib import Path
from atlas_cv25_handoff_requirements import ENTITY, assess
from atlas_document_v4_handoff_preflight import PIN_NAMES, REV, review
from copy_atlas_document_qsys import data_from_archive, data_from_directory
from review_atlas_document_v4_map import manifest

KIT_SHA='25ec683fec5f0449e594da21d25c50aff7f0b8c32a4d046f8c442859ad26cbe5'
KIT_ROOT='Atlas16-Document-v4-Rebuild-Fit-R3'
MAP_SHA='77eb733b90bfb7bbd40367acc33386379c1ef74e5748e5cc8e0d591cca06d5a4'
MAP_ROOT='Atlas16-Document-v4-Map-R3'
R4_KIT_SHA='1394980ab0ea9280508c3d2bc35324aa08ec0688762012504d9431d2f40be0b0'
R4_MAP_SHA='91519044b570b7adc118decfea71e21cd4453ba3672d6d83db240582d464b8d6'
QSYS_MANIFEST_SHA='875f35f319928da402392bc2e89df7854d101663bea6812a5e3485199d33a4c6'
BASE='atlas_file_document_hps/synthesis/submodules/'
XML_FILES={'hps':BASE+'hps.pre.xml','emif':BASE+'sequencer/emif.pre.xml'}
SEQUENCER_FILES={n+'.'+ext:BASE+'sequencer/'+n+'.pre.'+ext for n,ext in
                (('sequencer_auto','h'),('sequencer_defines','h'),('sequencer_auto_ac_init','c'),('sequencer_auto_inst_init','c'))}
MAX_XML=1_000_000
SCHEMA={'hps':{'system':'config','fpga_interfaces':'config','peripherals':'peripheral','pin_muxes':'pin_mux'},
        'emif':{'sequencer':'define','pll':'define','controller':'define'}}
ATTRS={'config':({'name','value'},{'name','used'}),'define':({'name','value'},),
       'peripheral':({'name','used'},),'pin_mux':({'name','value'},{'name','value','choice'})}

def require(ok,message):
    if not ok: raise ValueError(message)

def sha(raw): return hashlib.sha256(raw).hexdigest()

def bounded(path,limit):
    p=Path(path); require(p.is_file() and not p.is_symlink() and 0<p.stat().st_size<=limit,'invalid bounded input')
    with p.open('rb') as f:raw=f.read(limit+1)
    require(0<len(raw)<=limit,'invalid bounded input length'); return raw

def load_preliminary(qsys,kit):
    raw=bounded(kit,4_000_000);profile={KIT_SHA:('R3',MAP_SHA),R4_KIT_SHA:('R4',R4_MAP_SHA)}.get(sha(raw))
    require(profile is not None,'not an exact delivered R3/R4 combined kit')
    suffix,map_sha=profile;kit_root=KIT_ROOT.replace('R3',suffix);map_root=MAP_ROOT.replace('R3',suffix)
    with zipfile.ZipFile(io.BytesIO(raw)) as z:
        m=z.read(kit_root+'/source-map-'+suffix.lower()+'.zip')
    require(sha(m)==map_sha,'exact embedded map kit mismatch')
    with zipfile.ZipFile(io.BytesIO(m)) as z:
        manifest_raw=z.read(map_root+'/QSYS-SHA256SUMS')
        source_pins={n:sha(z.read(map_root+'/'+n)) for n in PIN_NAMES if not n.startswith('qsys/')}
        qsf=z.read(map_root+'/'+REV+'.qsf')
    # The previously observed Quartus R2 metadata-only append is accepted
    # only in this exact byte form; any other R3 change still requires review.
    appended_sha=sha(qsf+b'\nset_global_assignment -name LAST_QUARTUS_VERSION "25.1std.0 Lite Edition"')
    require(sha(manifest_raw)==QSYS_MANIFEST_SHA,'exact R3 Qsys manifest mismatch')
    expected=manifest(manifest_raw);require(len(expected)==133,'unexpected Qsys source inventory')
    source=Path(qsys);require(source.exists() and not source.is_symlink(),'missing or linked Qsys evidence')
    rows=data_from_directory(source,expected) if source.is_dir() else data_from_archive(source,expected)
    require(set(rows)==set(expected) and all(sha(b)==expected[n] for n,b in rows.items()),'Qsys evidence differs from exact manifest')
    source_pins.update({n:expected[n.removeprefix('qsys/')] for n in PIN_NAMES if n.startswith('qsys/')})
    xml={k:rows[v] for k,v in XML_FILES.items()};counts={k:len(parse_rows(b,k)) for k,b in xml.items()}
    sequencer={k:rows[v] for k,v in SEQUENCER_FILES.items()}
    return {'profile':suffix,'inventory_count':len(rows),'counts':counts,'xml':xml,'xml_sha256':{k:sha(b) for k,b in xml.items()},
            'sequencer':sequencer,'sequencer_sha256':{k:sha(b) for k,b in sequencer.items()},
            'qsys_manifest_sha256':QSYS_MANIFEST_SHA,'source_pins':source_pins,'observed_metadata_only_qsf_sha256':appended_sha,'review_only':True,'boot_qualified':False,'physical_access_allowed':False}

def parse_rows(raw,kind):
    require(kind in SCHEMA and isinstance(raw,bytes) and 0<len(raw)<=MAX_XML,'invalid XML input size/type')
    try:s=raw.decode('utf-8-sig',errors='strict')
    except UnicodeError as e:raise ValueError('XML must be UTF-8') from e
    require('\x00' not in s and '<!DOCTYPE' not in s.upper() and '<!ENTITY' not in s.upper(),'XML declarations/entities not allowed')
    try:root=ET.fromstring(s)
    except ET.ParseError as e:raise ValueError('malformed XML') from e
    clean=lambda t:t is None or not t.strip()
    require(root.tag==kind and not root.attrib and clean(root.text) and clean(root.tail),'unexpected XML root')
    sections=SCHEMA[kind];require(len(root)==len(sections) and {e.tag for e in root}==set(sections),'changed/ambiguous XML sections; manual review required')
    rows={}
    def add(row,expected_tag,parent):
        require(len(rows)<8192 and row.tag==expected_tag and clean(row.text) and clean(row.tail),'unexpected XML row shape')
        require(set(row.attrib) in ATTRS[row.tag],'unexpected XML row attributes')
        name=row.attrib['name'];require(re.fullmatch(r'[A-Za-z0-9_.-]{1,128}',name) is not None,'invalid setting name')
        require(all(len(v)<=4096 for v in row.attrib.values()),'oversized setting value')
        key=parent+'/'+row.tag+'/'+name;require(key not in rows,'ambiguous duplicate setting '+key)
        rows[key]=dict(row.attrib)
        if row.tag=='peripheral':
            for child in row:add(child,'config',key)
        else:require(len(row)==0,'unexpected nested setting')
    for sec in root:
        require(not sec.attrib and clean(sec.text) and clean(sec.tail),'unexpected XML section attributes/text')
        for row in sec:add(row,sections[sec.tag],sec.tag)
    require(rows,'no settings in XML');return rows

def compare(pre_hps,pre_emif,final_hps,final_emif):
    result={}
    for kind,pre,final in (('hps',pre_hps,final_hps),('emif',pre_emif,final_emif)):
        a=parse_rows(pre,kind);b=parse_rows(final,kind)
        changed=sorted(k for k in a.keys()&b.keys() if a[k]!=b[k])
        missing=sorted(a.keys()-b.keys());added=sorted(b.keys()-a.keys())
        result[kind]={'preliminary_count':len(a),'final_count':len(b),'changed':changed,'missing':missing,'added':added,
                      'preliminary_sha256':sha(pre),'final_sha256':sha(final)}
    ok=all(not r['changed'] and not r['missing'] and not r['added'] for r in result.values())
    return dict(result,exact_xml_semantics_match=ok,boot_qualified=False,physical_access_allowed=False,review_only=True)

def review_final(pre,archive,gate):
    pins=gate.get('pins'); exact=pre['source_pins']; qsf=REV+'.qsf'
    require(isinstance(pins,dict) and set(pins)==set(exact)==PIN_NAMES,'wrong exact source pin inventory')
    require(all(pins[n]==h for n,h in exact.items() if n!=qsf) and
            pins[qsf] in (exact[qsf],pre['observed_metadata_only_qsf_sha256']),'handoff gate not bound to exact delivered source')
    inv=review(archive,gate);requirements=assess(inv)
    base={'handoff_requirements':requirements,'review_only':True,'boot_qualified':False,'physical_access_allowed':False,
          'qsys_manifest_sha256':pre['qsys_manifest_sha256'],'fitted_hardware_verified':False,'hiof_semantics_verified':False}
    prefix='handoff/'+ENTITY+'/'
    keys={k:prefix+k+'.xml' for k in ('hps','emif')}
    seqkeys={k:prefix+k for k in SEQUENCER_FILES}
    seq_missing=sorted(k for k,n in seqkeys.items() if n not in inv['handoff_files'])
    seq_changed=[]; seq_present={}
    with zipfile.ZipFile(archive) as z:
        for k,n in seqkeys.items():
            if k in seq_missing:continue
            v=z.read(n);h=sha(v);row=inv['handoff_files'][n]
            require(h==row['sha256'] and len(v)==row['size'],'final sequencer source changed after archive review')
            seq_present[k]=h
            if h!=pre['sequencer_sha256'][k]:seq_changed.append(k)
    base.update(sequencer={'missing':seq_missing,'changed':sorted(seq_changed),'final_sha256':seq_present},
                exact_sequencer_match=not seq_missing and not seq_changed)
    if not all(name in inv['handoff_files'] for name in keys.values()):
        return dict(base,exact_xml_semantics_match=False,final_xml_available=False)
    with zipfile.ZipFile(archive) as z:
        values={k:z.read(n) for k,n in keys.items()}
    require(all(sha(values[k])==inv['handoff_files'][n]['sha256'] and len(values[k])==inv['handoff_files'][n]['size'] for k,n in keys.items()),'final XML changed after archive review')
    return dict(compare(pre['xml']['hps'],pre['xml']['emif'],values['hps'],values['emif']),**base,final_xml_available=True)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('qsys',type=Path);p.add_argument('r3kit',type=Path);p.add_argument('--handoff',type=Path);p.add_argument('--gate',type=Path);a=p.parse_args()
    try:
        require(bool(a.handoff)==bool(a.gate),'handoff and gate must be supplied together')
        pre=load_preliminary(a.qsys,a.r3kit)
        result={k:v for k,v in pre.items() if k not in ('xml','sequencer')}
        if a.handoff:result['final_comparison']=review_final(pre,a.handoff,json.loads(bounded(a.gate,100_000)))
        print(json.dumps(result,sort_keys=True,indent=2));return 0
    except (ValueError,OSError,zipfile.BadZipFile,tarfile.TarError,KeyError) as e:
        print('Handoff XML review refused:',e);return 2
if __name__=='__main__':raise SystemExit(main())
