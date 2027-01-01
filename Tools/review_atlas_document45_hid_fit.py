#!/usr/bin/env python3
"""Read-only evidence review for the actual Document45/AFSM5 fit-only kit.

No device access, programmer, assembler or execution of returned content.
Positive reported results are not a CDC, HPS provider or boot qualification.
"""
import argparse, hashlib, json, re, struct, tarfile, zipfile
from pathlib import Path, PurePosixPath
from package_atlas_document45_hid_fit import NAME, REV, OUTPUT
from prepare_atlas_document45_hid import TOP, HID_BOOT_PIN
from review_atlas_afsm_fit_evidence import analyze_fit_rows, exit_code, field, require
from atlas_hps_lifetime_map import PORTS, canon

ROOT_REQUIRED={'SOURCE-SHA256SUMS',REV+'.qsf','source-profile.json','map-review.json',
               'qmr3.bin','map.log','map.exit-code','final-source.log','final-source.exit-code'}
STAGES={'post-map-source.log','post-map-source.exit-code','retention.json','retention.exit-code',
        'fit.log','fit.exit-code','sta.log','sta.exit-code'}
REPORT_SUFFIXES=('map.rpt','map.summary','fit.rpt','fit.summary','sta.rpt','sta.summary','pin',
                 'flow.rpt','map.smsg','fit.smsg','sta.smsg')
REPORTS={OUTPUT+'/'+REV+'.'+s for s in REPORT_SUFFIXES}
KIT_NAMES={NAME,NAME+'-R2',NAME+'-R3',NAME+'-R4',NAME+'-R5',NAME+'-R6',NAME+'-R7',NAME+'-R8-Seed3'}

def sha(data):return hashlib.sha256(data).hexdigest()

def returned_rows(path):
    require(path.is_file() and not path.is_symlink() and 0<path.stat().st_size<=128_000_000,
            'invalid evidence archive')
    rows={}; total=0
    with tarfile.open(path,'r|gz') as t:
        for i,m in enumerate(t):
            require(i<48 and m.isfile() and not m.issym() and not m.islnk(), 'unexpected archive member type/count')
            n=PurePosixPath(m.name)
            require(not n.is_absolute() and '..' not in n.parts and n.as_posix() in ROOT_REQUIRED|STAGES|REPORTS,
                    'unexpected archive member '+m.name)
            key=n.as_posix()
            require(key not in rows and 0<=m.size<=120_000_000,'duplicate/oversize archive member')
            total+=m.size;require(total<=256_000_000,'expanded evidence budget')
            f=t.extractfile(m);require(f is not None,'missing evidence data')
            with f:b=f.read(m.size+1)
            require(len(b)==m.size,'truncated evidence')
            rows[key]=b
    require(ROOT_REQUIRED<=set(rows),'missing required evidence')
    return rows

def kit_rows(path):
    require(path.is_file() and not path.is_symlink() and 0<path.stat().st_size<=64_000_000,
            'invalid exact issued fit kit')
    with zipfile.ZipFile(path) as z:
        names=z.namelist()
        require(len(names)==len(set(names)) and len(names)<=1200,'duplicate/oversize kit inventory')
        total=0;rows={};roots=set()
        for i in z.infolist():
            p=PurePosixPath(i.filename)
            require(not p.is_absolute() and '..' not in p.parts and len(p.parts)>1 and
                    p.parts[0] in KIT_NAMES and not i.is_dir() and i.file_size<=64_000_000 and
                    ((i.external_attr>>16)&0o170000) in (0,0o100000),
                    'unsafe fit kit file')
            roots.add(p.parts[0]);require(len(roots)==1,'mixed fit kit roots')
            total+=i.file_size;require(total<=192_000_000,'expanded kit budget')
            rows['/'.join(p.parts[1:])]=z.read(i)
    require('SOURCE-SHA256SUMS' in rows,'kit manifest absent')
    manifest={}
    for line in rows['SOURCE-SHA256SUMS'].decode('ascii').splitlines():
        m=re.fullmatch(r'([0-9a-f]{64})  (.+)',line)
        require(m is not None and m[2] not in manifest,'invalid kit manifest')
        manifest[m[2]]=m[1]
    require(set(rows)-{'SOURCE-SHA256SUMS'}==set(manifest) and
            all(sha(rows[n])==h for n,h in manifest.items()),'fit kit integrity')
    if roots in ({NAME+'-R2'},{NAME+'-R3'},{NAME+'-R4'},{NAME+'-R5'},{NAME+'-R6'},{NAME+'-R7'}):
        d=json.loads(rows['map-review.json']).get('cdc_r2_candidate',{})
        require(d.get('physical_access_allowed') is False and d.get('staged_sprite_sha256')==sha(rows['rtl/atlas_sprite_cache.sv']) and (roots in ({NAME+'-R4'},{NAME+'-R5'},{NAME+'-R6'},{NAME+'-R7'}) or d.get('sdc_sha256')==sha(rows[REV+'.sdc'])) and d.get('synchronizer_assignments')==104,'R2 timing source identity mismatch')
    if roots in ({NAME+'-R3'},{NAME+'-R4'},{NAME+'-R5'},{NAME+'-R6'},{NAME+'-R7'}):
        d=json.loads(rows['map-review.json']).get('cdc_r3_candidate',{})
        require(d.get('physical_access_allowed') is False and d.get('qsf_sha256')==sha(rows[REV+'.qsf']) and d.get('synchronizer_assignments')==52 and d.get('first_stage_count')==26,'R3 QSF correction identity mismatch')
    if roots=={NAME+'-R4'}:
        d=json.loads(rows['map-review.json']).get('cdc_r4_candidate',{})
        require(d.get('physical_access_allowed') is False and d.get('sdc_sha256')==sha(rows[REV+'.sdc']) and d.get('r3_kit_sha256')=='1a1dec00c1d3a218bfb348df7f7348fc7cbddfddca1a7e44905410b12e73fb63' and d.get('r3_failed_fit_sha256')=='1f1a254b3da4f785bbe04456740f5692b528a8d0dbeb8cb3585d4d17acc1a94c','R4 SDC identity mismatch')
    if roots=={NAME+'-R5'}:
        d=json.loads(rows['map-review.json']).get('cdc_r5_candidate',{})
        require(d.get('physical_access_allowed') is False and d.get('sdc_sha256')==sha(rows[REV+'.sdc']) and d.get('r4_kit_sha256')=='f4376cb9788b415118dd1c69b34720222af96311880511c5f3f6f9fc0e07e7c9' and d.get('r4_failed_fit_sha256')=='b1218e76648dae272371357dcc42431dbb41ecfe46fc1ac92bdfc172f176e736' and d.get('clock_trace_sha256')=='89e1d037ca5cbba0d49167b70084502200097c6439f54bc3d80f9ffb8352ff34' and d.get('strict_postfit_required') is True,'R5 SDC identity mismatch')
    if roots=={NAME+'-R6'}:
        d=json.loads(rows['map-review.json']).get('cdc_r6_candidate',{})
        require(d.get('physical_access_allowed') is False and d.get('strict_postfit_required') is True and
                d.get('r5_kit_sha256')=='8fa6cbfe09108c488f1a166210927f91c9ac7cdf302ec7279a88ec775a4f4239' and
                d.get('r5_fit_sha256')=='4c7bc9368965e6dd3e37971579d0344b3ca3f44dfaa6e34c163d610816aa8efd' and
                d.get('r5_coverage_sha256')=='d41a83db745e2630509559a0eba9739d762f0b4a17df653cfee3bb01c4a1a25a' and
                d.get('sdc_sha256')==sha(rows[REV+'.sdc']) and
                d.get('row_pool_sha256')==sha(rows['rtl/atlas_854_line_pool.sv']) and
                d.get('control_groups')==30 and d.get('bundle_groups')==9,'R6 exact diagnostic source identity mismatch')
    if roots=={NAME+'-R7'}:
        d=json.loads(rows['map-review.json']).get('cdc_r7_candidate',{})
        require(d.get('physical_access_allowed') is False and d.get('strict_postfit_required') is True and
                d.get('r6_kit_sha256')=='b8339ba53264990e1c430e04905edffd801efad8c03ae4223dd2edd8745a9584' and
                d.get('r6_fit_sha256')=='d6d5dec1d84c97ab259b882a7ea8d95aede8e59fde0838a0dd5eef28180a74c5' and
                d.get('r6_reset_experiment_sha256')=='1d597ed938699e610003ba94e022c401a69f7d8f1ae48afb40df4b6e15bbe30e' and
                d.get('sdc_sha256')==sha(rows[REV+'.sdc']) and d.get('scanout_sha256')==sha(rows['rtl/atlas_854_scanout.sv']) and
                d.get('control_groups')==26 and d.get('reset_pins')==4 and d.get('bundle_groups')==9 and d.get('setup_only') is True,
                'R7 exact diagnostic source identity mismatch')
    if roots=={NAME+'-R8-Seed3'}:
        # Invert only the explicitly authorized placement experiment. This
        # binds every unchanged file to the exact R7 source manifest.
        meta=json.loads(rows['map-review.json'])
        d=meta.pop('placement_r8_experiment',None)
        require(d==dict(r7_kit_sha256='885a5add266fc56a5ccaae1de7fc9d0a85ecc295ec670cbb82afe00c6f641203',
            r7_fit_sha256='2bf1dafcf9f24ff104ee59ecb1bc57d12b18b6269a0cbf86e7be9a5fb33f0684',
            seed_from=2,seed_to=3,rtl_sdc_clock_unchanged=True,physical_access_allowed=False),'R8 placement identity mismatch')
        reverted=dict(rows);reverted.pop('SOURCE-SHA256SUMS')
        q=REV+'.qsf';new_seed=b'set_global_assignment -name SEED 3\n';old_seed=b'set_global_assignment -name SEED 2\n'
        require(rows[q].count(new_seed)==1 and old_seed not in rows[q],'R8 exactly one seed required')
        reverted[q]=rows[q].replace(new_seed,old_seed)
        new_result=(NAME+'-R8-Seed3-Evidence.tar.gz').encode();old_result=(NAME+'-R7-Evidence.tar.gz').encode()
        require(rows['build.sh'].count(new_result)==1 and old_result not in rows['build.sh'],'R8 result name mismatch')
        reverted['build.sh']=rows['build.sh'].replace(new_result,old_result)
        r8_start=(f'ATLAS16 Document45 Fit R8 – ausschliesslich Placement Seed 3 statt 2. Takt, RTL, SDC, Pinbelegung unveraendert.\nIm frischen Projektordner: bash build.sh\nErgebnis: {NAME}-R8-Seed3-Evidence.tar.gz\nKeine Assembler-/Programmer-Ausfuehrung. Unabhaengige strikte CDC-Pruefung zwingend.\n').encode()
        require(rows['START-HIER.txt']==r8_start,'R8 instructions changed')
        reverted['START-HIER.txt']=(f'ATLAS16 Document45 Fit R7 – Pixel-Tag-Register, exakte CLRN-Pins (nur Setup), unveränderte Takte/Bündel\nTerminal im separaten Ordner: bash build.sh\nErgebnis: {NAME}-R7-Evidence.tar.gz\nKeine Assembler-/Programmer-Ausführung; unabhängige strikte Prüfung zwingend.\n').encode()
        reverted['map-review.json']=(json.dumps(meta,sort_keys=True,indent=2)+'\n').encode()
        old_manifest=''.join(f'{sha(b)}  {n}\n' for n,b in sorted(reverted.items())).encode()
        require(sha(old_manifest)=='83a6a866a439e88201ce1b5af84d7637ef6c24dc72cf642b1f72cc6aae6b1bc1','R8 non-placement source change')
    return rows,manifest

def verify_inputs(rows,kit,manifest):
    for n in ('SOURCE-SHA256SUMS','map-review.json','source-profile.json','qmr3.bin'):
        require(rows[n]==kit[n],'returned input changed '+n)
    qsf=rows[REV+'.qsf']; original=kit[REV+'.qsf']
    suffix=b'\nset_global_assignment -name LAST_QUARTUS_VERSION "25.1std.0 Lite Edition"'
    require(qsf in (original,original+suffix,original+suffix+b'\n'),'QSF changed beyond exact version annotation')
    profile=json.loads(kit['source-profile.json'])
    info=json.loads(kit['map-review.json'])
    require(profile.get('admin_profile')==5 and profile.get('rom_sha256')==HID_BOOT_PIN and
            profile.get('hid_source_only') is True and profile.get('physical_access_allowed') is False and
            profile.get('full_hps_boot_qualified') is False,'wrong protected ROM profile')
    require(info.get('revision')==REV and info.get('top')==TOP[:-3] and info.get('profile')==5 and
            info.get('status')=='fit_only_source_pinned' and
            info.get('system_mhz')==45 and info.get('pixel_mhz')==74.242424 and
            info.get('physical_access_allowed') is False and info.get('boot_qualified') is False,
            'wrong fit-only review scope')
    require('rtl/'+TOP in kit,'missing exact reviewed board shell')
    q=kit['qmr3.bin']; require(len(q)==160 and q[:8]==b'QMR3\x03\x05\x05\0' and
        sha(q)==info.get('qmr3_sha256') and struct.unpack_from('<II',q,8)==(0xff200000,0x200000),
        'wrong QMR3 header/aperture')
    for i,(port,name,endpoint,offset,size) in enumerate(PORTS):
        require(struct.unpack_from('<IIII',q,16+i*16)==(port,offset,0xff200000+offset,size),
                'wrong QMR3 window')
    qr=info.get('qsys_review',{});pr=info.get('pll_review',{})
    require(qr.get('generated_profile_metadata_reviewed') is True and
            pr.get('system_pll_source_checked') is True and
            qr.get('physical_access_allowed') is False and pr.get('physical_access_allowed') is False,
            'unreviewed vendor generation')
    require(q[96:128]==bytes.fromhex(sha(canon(qr))) and
            q[128:160]==bytes.fromhex(sha(kit['rtl/'+TOP])) and
            profile.get('board_shell_sha256')==sha(kit['rtl/'+TOP]),'QMR3 source binding')
    return info

def completion(log,tool,success):
    m=re.findall(r'^(Info|Error): Quartus Prime '+re.escape(tool)+
        r' was (successful|unsuccessful)\.\s*(\d+) errors?,\s*(\d+) warnings?\s*$',
        log.decode('utf-8'),re.M)
    if success or m:
        require(len(m)==1,'missing/ambiguous completion '+tool)
        kind,status,err,warn=m[0]
        require((kind=='Info')==success and (status=='successful')==success and (int(err)==0)==success,
                'inconsistent completion '+tool)
    return bool(m)

def retention(report,log):
    marks={'|atlas_instruction_overlay:instruction_overlay_candidate.store|':'overlay',
           '|hack_cpu:cpu_inst|':'cpu','|atlas_overlay_register_bridge_v2:bridge|':'bridge'}
    found={};hid={}
    for line in report.decode('utf-8').splitlines():
        if not line.startswith(';'):continue
        row=[x.strip() for x in line.split(';')]
        if len(row)<7:continue
        n=marks.get(row[1]);h=None
        if row[1]=='|atlas_hid_mmio:typed_hid.hid|' and len(row)>=10 and row[8].endswith('|atlas_file_supervisor_mmio:authority_provider|atlas_hid_mmio:typed_hid.hid') and row[9]=='atlas_hid_mmio':h='hid_mmio'
        elif row[1]=='|atlas_hid_gate:input_gate|' and len(row)>=10 and row[8].endswith('|atlas_file_supervisor_mmio:authority_provider|atlas_hid_mmio:typed_hid.hid|atlas_hid_gate:input_gate') and row[9]=='atlas_hid_gate':h='hid_gate'
        if n is None and h is None:continue
        regs=re.fullmatch(r'([0-9,]+)\s*\([0-9,]+\)',row[3])
        mem=re.fullmatch(r'[0-9,]+',row[4])
        if not regs or not mem:continue
        dest,key=(found,n) if n is not None else (hid,h)
        require(key not in dest,'ambiguous map retention entity')
        dest[key]=[int(regs[1].replace(',','')),int(row[4].replace(',',''))]
    ok=not re.search(rb'^\s*Critical Warning \((18010|18061)\):',log,re.M) and (
        found.get('overlay',[0,0])[1]>=90112*16 and
        found.get('cpu',[0,0])[0]>0 and found.get('bridge',[0,0])[0]>0)
    return {'structural_retention_ok':bool(ok),'entities':found,'physical_access_allowed':False},hid

def review(archive,issued_kit):
    rows=returned_rows(archive);kit,manifest=kit_rows(issued_kit)
    info=verify_inputs(rows,kit,manifest)
    result={'status':'document45_hid_fit_evidence_only','physical_access_allowed':False,
        'boot_qualified':False,'provider_qualified':False,'fit_candidate':False,
        'qmr3_sha256':info['qmr3_sha256']}
    check=('PASS exact source manifest (canonical version metadata only) '+str(len(manifest))+'\n').encode()
    m=exit_code(rows['map.exit-code']);fcheck=exit_code(rows['final-source.exit-code'])
    completion(rows['map.log'],'Analysis & Synthesis',m==0)
    result.update(map_exit_code=m,map_success=m==0,integrity_ok=fcheck==0)
    if fcheck==0:require(rows['final-source.log']==check,'final source check does not match')
    stage=set(rows)&STAGES
    post={'post-map-source.log','post-map-source.exit-code','retention.json','retention.exit-code'}
    require((post<=stage if m==0 else not(stage&post)),'Map evidence sequencing')
    if m:
        require(not(stage-post) and not any('/'+REV+'.fit.' in n or '/'+REV+'.sta.' in n for n in rows),
                'Fit/STA after failed map')
        return result
    require({OUTPUT+'/'+REV+'.map.summary',OUTPUT+'/'+REV+'.map.rpt'}<=set(rows),
            'missing successful Map reports')
    summary=rows[OUTPUT+'/'+REV+'.map.summary'].decode('utf-8')
    require(field(summary,'Analysis & Synthesis Status').startswith('Successful') and
            field(summary,'Revision Name')==REV and field(summary,'Top-level Entity Name')==TOP[:-3],
            'wrong Map source/status')
    pc=exit_code(rows['post-map-source.exit-code']);rc=exit_code(rows['retention.exit-code'])
    if pc==0:require(rows['post-map-source.log']==check,'post-Map source check mismatch')
    computed,hid=retention(rows[OUTPUT+'/'+REV+'.map.rpt'],rows['map.log'])
    if rc==0:require(json.loads(rows['retention.json'])==computed and computed['structural_retention_ok'],
                     'retention evidence mismatch')
    result.update(structural_retention_ok=rc==0 and computed['structural_retention_ok'],
                  hid_entities=hid,hid_structure_observed=all(hid.get(n,[0,0])[0]>0 for n in ('hid_mmio','hid_gate')))
    fitran=pc==0 and rc==0
    require(('fit.log' in stage)==fitran and ('fit.exit-code' in stage)==fitran,'Fit sequencing')
    if not fitran:
        require(not(stage-post) and not any('/'+REV+'.fit.' in n or '/'+REV+'.sta.' in n for n in rows),
                'unexpected Fit/STA report')
        result['integrity_ok']=fcheck==0 and pc==0
        return result
    fc=exit_code(rows['fit.exit-code'])
    require(('sta.log' in stage)==(fc==0) and ('sta.exit-code' in stage)==(fc==0),'STA sequencing')
    if fc:require(not any('/'+REV+'.sta.' in n for n in rows),'STA report after failed Fit')
    parsed={n.removeprefix(OUTPUT+'/'):v for n,v in rows.items()}
    if fc:parsed.update({'sta.log':b'Not run.\n','sta.exit-code':b'not-run\n'})
    result.update(analyze_fit_rows(parsed,rev=REV,top=TOP[:-3],native45=True))
    result['integrity_ok']=pc==0 and fcheck==0
    # This gate never authorizes programming or claims CDC is closed.
    result['fit_candidate']=all(result.get(k) is True for k in (
        'integrity_ok','fit_success','structural_retention_ok','hid_structure_observed',
        'pins_match','clock_periods_match','timing_complete','reported_timing_nonnegative',
        'hps_margin_table_complete')) and result['hps_negative_margin_count']==0
    if any(k in info for k in ('cdc_r5_candidate','cdc_r6_candidate','cdc_r7_candidate')):
        result['strict_postfit_clock_proof_required']=True
        result['deferred_clock_proof_messages_fit']=rows['fit.log'].count(b'ATLAS16 CLOCK PROOF DEFERRED')
        result['deferred_clock_proof_messages_sta']=rows.get('sta.log',b'').count(b'ATLAS16 CLOCK PROOF DEFERRED')
        # Even nonnegative slack only qualifies an analysis candidate.
        result['fit_candidate']=False
    return result

if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('archive',type=Path);p.add_argument('issued_kit',type=Path)
    a=p.parse_args();print(json.dumps(review(a.archive,a.issued_kit),indent=2,sort_keys=True))
