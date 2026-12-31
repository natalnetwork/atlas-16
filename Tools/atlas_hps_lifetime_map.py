#!/usr/bin/env python3
"""Canonical generated v3/v4 resource-map review data. No mapping/permission.
Only after full source/metadata/named HDL/QIP review. The CPU aperture
must also match the independent checked-in Stage A board evidence.
The output hash binds the entire reviewed generated inventory and shell.
"""
import argparse,hashlib,json,shutil,struct,sys,tempfile,xml.etree.ElementTree as ET
from pathlib import Path
from prepare_file_document_lifetime_board import MODULE,TOP,render,derive
from prepare_overlay_qsys import INSTANCE as ATB,OFFSET as ATB_OFF,SPAN as ATB_SPAN,STAGE_A
from prepare_file_admin_profile import INSTANCE as AFSM,OFFSET as AFSM_OFF,SPAN as AFSM_SPAN
from prepare_file_qsys import INSTANCE as FILE,AFSB,AFGE,SPAN_AFSB,SPAN_AFGE
from prepare_file_document_qsys import INSTANCE as ADW,OFFSET as ADW_OFF,SPAN as ADW_SPAN
from review_overlay_qsys_files import MAPS,iface,map_block,bounds
from review_full_file_qsys import review
from verify_extended_hps import require
PORTS=((1,'atb2',ATB+'.slave',ATB_OFF,ATB_SPAN),
       (2,'afsm',AFSM+'.slave',AFSM_OFF,AFSM_SPAN),
       (3,'afsb',FILE+'.afsb',AFSB,SPAN_AFSB),
       (4,'afge',FILE+'.afge',AFGE,SPAN_AFGE),
       (5,'adw1',ADW+'.slave',ADW_OFF,ADW_SPAN))
def sha(raw):return hashlib.sha256(raw).hexdigest()
def canon(data):return json.dumps(data,sort_keys=True,separators=(',',':'),ensure_ascii=True).encode('ascii')
def containers(r):return tuple(bounds(map_block(iface(r,m,i),'hps_0_bridges.axi_h2f_lw')) for m,i in MAPS[2:])
def protected_aperture(r):
    expected=containers(ET.parse(STAGE_A).getroot());actual=containers(r)
    require(len(expected)==2 and expected[0]==expected[1] and actual==expected,'generated absolute CPU LW aperture differs from independent Stage A evidence')
    base,span=actual[0];require(base%4096==0 and span>0 and base+span<=2**32,'invalid CPU LW aperture')
    return base,span
def build_map(root:Path,continuity=False):
    # Full generated review rejects wrong profile/source or unrecognized
    # generated serialization. No execution of vendor Tcl or source.
    if continuity:
        from prepare_file_document_continuity_board import TOP as profile_top,render as profile_render
        expected_status='full_document_continuity_generated_inventory_review_only'
    else:
        profile_top,profile_render=TOP,render
        expected_status='full_document_lifetime_generated_inventory_review_only'
    checked=review(root,lifetime=not continuity,continuity=continuity)
    require(checked['status']==expected_status and
        checked['physical_access_allowed'] is False and checked['authority_proven'] is False,'unexpected review status')
    root=root.resolve(strict=True);meta=root/(MODULE+'.sopcinfo');raw=meta.read_bytes()
    require(checked['referenced_file_sha256'].get(meta.name)==sha(raw),'metadata changed since review')
    r=ET.fromstring(raw);base,span=protected_aperture(r)
    shell=(root/(profile_top+'.sv')).read_bytes();require(shell==profile_render().encode(),'profile board shell changed since review')
    shell_sha=sha(shell);inventory_sha=sha(canon(checked));entries=[]
    prefix=b'QMR2\x02\x05\x04\0' if continuity else b'QMR1\x01\x05\0\0'
    payload=bytearray(prefix+struct.pack('<II',base,span))
    for port,name,endpoint,offset,size in PORTS:
        require(offset%size==0 and offset+size<=span and size%4==0,'invalid window extent')
        for idx,(module,interface) in enumerate(MAPS):
            target=bounds(map_block(iface(r,module,interface),endpoint))
            require(target==(offset+(base if idx>=2 else 0),size),'inconsistent map view '+name)
        entries.append({'port_id':port,'name':name,'endpoint':endpoint,'relative_offset_bytes':offset,'cpu_base_bytes':base+offset,'span_bytes':size})
        payload+=struct.pack('<IIII',port,offset,base+offset,size)
    for i,a in enumerate(entries):
        for b in entries[i+1:]:
            require(a['relative_offset_bytes']+a['span_bytes']<=b['relative_offset_bytes'] or b['relative_offset_bytes']+b['span_bytes']<=a['relative_offset_bytes'],'overlapping protected windows')
    payload+=bytes.fromhex(inventory_sha)+bytes.fromhex(shell_sha);require(len(payload)==160,'invalid QMR extent')
    # Explicitly not an authorization artifact. Actual loaded bitstream,
    # exact kernel resources, fit/timing/CDC and independent reset owner
    # remain separately required and pinned by the protected provider.
    info={'schema':'QMR2' if continuity else 'QMR1','profile':'document-afsm4' if continuity else 'document-afsm3','status':'generated_inventory_review_only',
          'cpu_lw_base_bytes':base,'cpu_lw_span_bytes':span,'windows':entries,
          'stage_a_sha256':sha(STAGE_A.read_bytes()),'metadata_sha256':sha(raw),'inventory_sha256':inventory_sha,
          'board_shell_sha256':shell_sha,'map_sha256':sha(payload),'physical_access_allowed':False,'authority_proven':False,
          'generated_axi_completion_proven':False,'fit_and_cdc_review_required':True,'exact_loaded_bitstream_required':True}
    return bytes(payload),info

def promote_generation(prior:Path,destination:Path,continuity=False):
    """Reuse a fully reviewed v2-generated Qsys inventory in a newly
    derived v3/v4 shell. Source Qsys and IP must be byte-identical; only
    independently hashed generated references are copied. This is not
    v2 fit/bitstream reuse and does not qualify physical access."""
    prior_report=review(prior,document=True)
    require(prior_report['status']=='full_document_generated_inventory_review_only' and
        prior_report['physical_access_allowed'] is False,'unexpected prior review')
    prior=prior.resolve(strict=True);destination=destination.absolute()
    require(not destination.exists() and not destination.is_symlink(),'destination already exists')
    destination.parent.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='atlas-v3-generated-review-',dir=destination.parent) as td:
        out=Path(td)/'source'
        if continuity:
            from prepare_file_document_continuity_board import derive as profile_derive
        else:profile_derive=derive
        profile_derive(out)
        qsys=MODULE+'.qsys'
        require((prior/qsys).read_bytes()==(out/qsys).read_bytes(),'generated/profile Qsys source mismatch')
        ip={p.relative_to(out) for p in (out/'ip').rglob('*') if p.is_file()}
        require(ip=={p.relative_to(prior) for p in (prior/'ip').rglob('*') if p.is_file()},'generated/profile IP inventory mismatch')
        require(all((prior/p).read_bytes()==(out/p).read_bytes() for p in ip),'generated/profile IP source mismatch')
        refs=dict(prior_report['referenced_file_sha256'])
        qip=MODULE+'/synthesis/'+MODULE+'.qip';refs[qip]=prior_report['reviewed_qip_sha256']
        for rel,want in sorted(refs.items()):
            p=prior/rel;target=out/rel
            require(not p.is_symlink() and p.is_file() and p.resolve().is_relative_to(prior),'unsafe generated reference')
            data=p.read_bytes();require(sha(data)==want,'generated reference changed since v2 review')
            if target.exists():require(target.read_bytes()==data,'generated reference conflicts with canonical profile source')
            else:target.parent.mkdir(parents=True,exist_ok=True);target.write_bytes(data)
        # Every copied file must independently pass the profile full review.
        checked=review(out,lifetime=not continuity,continuity=continuity)
        require(checked['referenced_file_sha256']==prior_report['referenced_file_sha256'] and
            checked['reviewed_qip_sha256']==prior_report['reviewed_qip_sha256'],'profile generated inventory differs')
        # Destination is created only after both full reviews pass. The
        # old shell, bitstream, user files and unrelated generated files
        # never cross this narrow generation boundary.
        shutil.copytree(out,destination)
    return checked

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('qsys_root',type=Path);p.add_argument('destination',type=Path);p.add_argument('--reuse-v2-generation',action='store_true');p.add_argument('--continuity',action='store_true');a=p.parse_args()
    try:
        if a.reuse_v2_generation:
            promote_generation(a.qsys_root,a.destination,continuity=a.continuity)
            print('PASS v2 generated inventory reused in separate canonical profile shell; no fit or permission');return
        raw,info=build_map(a.qsys_root,continuity=a.continuity);a.destination.mkdir(exist_ok=False)
        stem='Atlas16-Document-v4' if a.continuity else 'Atlas16-Document-v3'
        (a.destination/(stem+'.qmr')).write_bytes(raw)
        (a.destination/(stem+'.json')).write_text(json.dumps(info,indent=2,sort_keys=True)+'\n')
        print(json.dumps(info,indent=2,sort_keys=True))
    except (ValueError,OSError,TypeError,ET.ParseError) as e:sys.exit('FAIL: '+str(e))
if __name__=='__main__':main()
