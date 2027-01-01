#!/usr/bin/env python3
"""Read-only review of the exact file-only R8 assembly and HPS handoff."""
import argparse,json,re,tarfile,zipfile
from pathlib import Path,PurePosixPath
from review_atlas_afsm_fit_evidence import require
from review_atlas_document45_hid_fit import sha,kit_rows,returned_rows,REV,OUTPUT
from review_atlas_document45_r7_coverage import review
from atlas_cv25_handoff_xml import compare,XML_FILES,SEQUENCER_FILES
ENTITY='atlas_file_document_hps_hps_0'
HANDOFF='assembly/hps_isw_handoff/'+ENTITY+'/'
FIT='Atlas16-Document45-HID-Fit-R8-Seed3-Evidence.tar.gz'
COVER='Atlas16-Document45-HID-Fit-R8-Seed3-Coverage-Evidence.tar.gz'
ASM_HASH='562ea4739855b497e58efe9f2c60b775a6d1003c136216abeca7ecfd7bd8ffb9'
NAMES={'alt_types.h',ENTITY+'.hiof','emif.xml','hps.xml','id','sdram_io.h','sequencer.c','sequencer.h','sequencer_auto.h','sequencer_auto_ac_init.c','sequencer_auto_inst_init.c','sequencer_defines.h','system.h','tclrpt.c','tclrpt.h'}

def bounded_archive(path):
    require(path.is_file() and not path.is_symlink() and path.stat().st_size==8644360 and sha(path.read_bytes())==ASM_HASH,'wrong exact assembly archive')
    data={};total=0
    with tarfile.open(path,'r|gz') as t:
        for m in t:
            n=PurePosixPath(m.name)
            require(len(data)<309 and m.isfile() and not m.issym() and not m.islnk() and not n.is_absolute() and '..' not in n.parts and n.as_posix()==m.name and m.name not in data,'invalid assembly inventory')
            require(0<=m.size<=32_000_000,'assembly member size')
            total+=m.size;require(total<=90_000_000,'assembly expanded size')
            b=t.extractfile(m).read(m.size+1);require(len(b)==m.size,'truncated member');data[m.name]=b
    require(len(data)==309,'unexpected archive extent')
    return data
def load(kit,fit,coverage,coverkit,assembly):
    r=review(fit,kit,coverage,coverkit,variant='r8')
    require(r['audited_timing_scope_pass'] and not r['physical_access_allowed'],'R8 scope not accepted')
    source,_=kit_rows(kit)
    with zipfile.ZipFile(coverkit) as z:gate=z.read('Atlas16-Document45-HID-Fit-R8-Seed3-Coverage/gate.json')
    return dict(source=source,fit=fit.read_bytes(),coverage=coverage.read_bytes(),gate=gate,fit_rows=returned_rows(fit),kit_sha=sha(kit.read_bytes())),bounded_archive(assembly)

def validate(ctx,a):
    manifest={}
    for line in a['SHA256SUMS'].decode().splitlines():
        m=re.fullmatch(r'([0-9a-f]{64})  (.+)',line)
        require(m is not None and m[2] not in manifest,'duplicate/invalid assembly hash')
        manifest[m[2]]=m[1]
    require(set(manifest)==set(a)-{'SHA256SUMS'} and all(sha(a[n])==h for n,h in manifest.items()),'assembly member verification')
    require(a['accepted/'+FIT]==ctx['fit'] and a['accepted/'+COVER]==ctx['coverage'] and a['accepted/gate.json']==ctx['gate'],'wrong accepted evidence')
    gate=json.loads(ctx['gate']);files=gate['files']
    require(len(files)==271 and {n[9:] for n in a if n.startswith('original/')}==set(files),'original source/report inventory')
    for n,h in files.items():
        d=sha(a['original/'+n])
        require(d==h or (n==REV+'.qsf' and d in gate['qsf_accepted_sha256']),'changed bound input '+n)
    require(json.loads(a['fit_archive.json'])=={n:sha(b) for n,b in ctx['fit_rows'].items()},'fit inventory disagrees')
    i=json.loads(a['identity.json'])
    require(all(i.get(k) is False for k in ('physical_access_allowed','programming_allowed','release')) and i.get('qualification_only') is True and i.get('preloader_update_required') is True and i.get('warning')==11713 and i.get('entity')==ENTITY and i.get('seed')==3,'invalid authority/fit declaration')
    require(i['source_zip']==ctx['kit_sha'] and i['fit']==sha(ctx['fit']) and i['coverage']==sha(ctx['coverage']) and i['source_manifest']==sha(ctx['source']['SOURCE-SHA256SUMS']) and i['profile']==sha(ctx['source']['source-profile.json']),'assembly provenance mismatch')
    require(i['original_verified']==915 and i['db_verified']==605 and i['source_files']==250 and i['assembly_copy_gate_changes']==[OUTPUT+'/'+REV+'.flow.rpt'],'reported copy scope inconsistent')
    before=json.loads(a['before.json'])
    require(len(before)==915 and sum(n.startswith('db/') for n in before)==605 and all(re.fullmatch(r'[0-9a-f]{64}',h) for h in before.values()),'copy inventory incomplete')
    require(all(before[n]==sha(a['original/'+n]) for n in files),'copy inventory differs from exact bound inputs')
    require(i['asm_exit']==i['cpf_exit']==0 and a['asm.exit-code']==a['cpf.exit-code']==b'0\n','assembly failure')
    asm=a['asm.log'];cpf=a['cpf.log']
    require(b'Command: quartus_asm atlas_document45_hid' in asm and b'Warning (11713)' in asm and b'Assembler was successful. 0 errors, 1 warning' in asm and b'Convert_programming_file was successful. 0 errors, 0 warnings' in cpf and b'Command: quartus_cpf -c output_files_DOCUMENT45_HID/atlas_document45_hid.sof output_files_DOCUMENT45_HID/atlas_document45_hid.rbf' in cpf,'unexpected vendor run')
    rpt=a['assembly/'+OUTPUT+'/'+REV+'.asm.rpt']
    require(re.search(rb'; Assembler Status\s*; Successful',rpt) is not None and b'5CSEBA6U23I7' in rpt and REV.encode() in rpt,'wrong assembler report')
    sof=a['NOT-FOR-PROGRAMMING/'+REV+'.sof'];rbf=a['NOT-FOR-PROGRAMMING/'+REV+'.rbf']
    require(len(sof)==7411067 and len(rbf)==7007204 and sha(sof)=='d01d763ab1c2f5097473839172afb31e76d4a8e00b94c5c3ff8f4a367db39246' and sha(rbf)=='dc9f3afe2dfcb1fe830311699734a0709f2b771b807b604830dabadbc234754f' and a['sof-before.sha256'].startswith(sha(sof).encode()+b'  '),'changed bitstream')
    handoff={n[len(HANDOFF):]:b for n,b in a.items() if n.startswith(HANDOFF)}
    require(set(handoff)==NAMES and len(handoff[ENTITY+'.hiof'])==2699 and sha(handoff[ENTITY+'.hiof'])=='0b279dfea6d6dd17a72e9d33ff83bfb1be44da4df88565a7135ba851c1245e33','unexpected final handoff')
    prefix='hps_isw_handoff/'+ENTITY+'/'
    require(set(i['handoff_files'])=={prefix+n for n in NAMES},'identity handoff inventory')
    h0=json.loads(a['handoff_before.json']);h1=json.loads(a['handoff_after.json'])
    require(set(h0)==set(h1) and all(not v['exists'] and not v['files'] for v in h0.values()),'preexisting handoff')
    require(h1['hps_isw_handoff']=={'exists':True,'files':{ENTITY+'/'+n:sha(b) for n,b in handoff.items()}} and all(not v['exists'] and not v['files'] for n,v in h1.items() if n!='hps_isw_handoff'),'final handoff inventory inconsistent')
    p=ctx['source']
    c=compare(p['qsys/'+XML_FILES['hps']],p['qsys/'+XML_FILES['emif']],handoff['hps.xml'],handoff['emif.xml'])
    require(c['exact_xml_semantics_match'] and all(handoff[n]==p['qsys/'+pre] for n,pre in SEQUENCER_FILES.items()),'final handoff differs from exact Qsys')
    return dict(artifact_verified=True,exact_xml_semantics_match=True,exact_sequencer_match=True,hps_rows=c['hps']['final_count'],emif_rows=c['emif']['final_count'],handoff_count=len(handoff),hiof_count=1,sof_sha256=sha(sof),rbf_sha256=sha(rbf),handoff_sha256={n:sha(b) for n,b in handoff.items()},preloader_update_required=True,boot_qualified=False,physical_access_allowed=False,programming_allowed=False)
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('kit','fit','coverage','coverkit','assembly'):p.add_argument(n,type=Path)
    a=p.parse_args();print(json.dumps(validate(*load(*vars(a).values())),indent=2,sort_keys=True))
