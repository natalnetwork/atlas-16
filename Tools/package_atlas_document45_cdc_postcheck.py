#!/usr/bin/env python3
"""Independent read-only check after a literal vendor QSF version append."""
import argparse,json,zipfile
from pathlib import Path
from review_atlas_document45_cdc import archive_rows
from review_atlas_document45_hid_fit import returned_rows,kit_rows,sha,REV
from package_atlas_document45_cdc import NAME as CDC
from review_atlas_afsm_fit_evidence import require
NAME='Atlas16-Document45-HID-CDC-Postcheck'
RESULT=NAME+'-Evidence.json'
QSF=REV+'.qsf'
SUFFIX=b'\nset_global_assignment -name LAST_QUARTUS_VERSION "25.1std.0 Lite Edition"'
RUN=r'''#!/usr/bin/env python3
import hashlib,json,sys
from pathlib import Path,PurePosixPath
here=Path(__file__).resolve().parent;project=Path(sys.argv[1]).resolve(strict=True)
g=json.loads((here/'postcheck-gate.json').read_text())
result=here/'@RESULT@'
if result.exists() or result.is_symlink():raise SystemExit('Vorhandenes Ergebnis nicht ueberschreiben')
errors=[]
for n,h in g['files'].items():
 p=PurePosixPath(n);f=project/n
 if p.is_absolute() or '..' in p.parts or not f.is_file() or f.is_symlink() or not f.resolve().is_relative_to(project):
  errors.append(n);continue
 dig=hashlib.sha256()
 with f.open('rb') as r:
  for b in iter(lambda:r.read(1048576),b''):dig.update(b)
 if dig.hexdigest()!=h:errors.append(n)
summary={'gate_sha256':hashlib.sha256((here/'postcheck-gate.json').read_bytes()).hexdigest(),'verified':not errors,'file_count':len(g['files']),'errors':errors,'physical_access_allowed':False}
with result.open('x') as f:json.dump(summary,f,sort_keys=True,indent=2);f.write('\n')
print('Ergebnis:',result)
if errors:raise SystemExit(3)
print('PASS unveraenderte Quellen, Fit- und CDC-Berichte; nur gepruefter QSF-Metadatenanhang')
'''.replace('@RESULT@',RESULT)
def build_gate(fit_ev,fit_kit,cdc_ev,cdc_kit,observed):
 prior=returned_rows(fit_ev);kit,manifest=kit_rows(fit_kit);rows=archive_rows(cdc_ev)
 with zipfile.ZipFile(cdc_kit) as z:raw=z.read(CDC+'/gate.json')
 require(raw==rows['gate.json'],'CDC gate mismatch')
 g=json.loads(raw);files=dict(manifest);files.update({n:sha(b) for n,b in prior.items()})
 require(g['files']==files and g['fit_evidence_sha256']==sha(fit_ev.read_bytes()) and g['source_kit_sha256']==sha(fit_kit.read_bytes()),'wrong Fit gate')
 require(rows['cdc.exit-code']==b'0\n' and rows['postcheck.exit-code']==b'1\n' and rows['postcheck.log']==('source/report changed: '+QSF+'\n').encode(),'not known postcheck failure')
 n=observed.read_bytes();require(prior[QSF]==kit[QSF] and n in (prior[QSF]+SUFFIX,prior[QSF]+SUFFIX+b'\n'),'QSF differs beyond exact metadata')
 files[QSF]=sha(n);files.update({'document45_cdc_evidence/'+n:sha(b) for n,b in rows.items()})
 files['Atlas16-Document45-HID-Fit-CDC-Evidence.tar.gz']=sha(cdc_ev.read_bytes())
 gate=dict(status='read_only_exact_metadata_postcheck',prior_gate_sha256=sha(raw),cdc_evidence_sha256=sha(cdc_ev.read_bytes()),original_qsf_sha256=sha(prior[QSF]),observed_qsf_sha256=sha(n),files=files,physical_access_allowed=False)
 return gate
def package(fit_ev,fit_kit,cdc_ev,cdc_kit,observed,out):
 require(not out.exists(),'refuse overwrite')
 gate=build_gate(fit_ev,fit_kit,cdc_ev,cdc_kit,observed)
 entries={'postcheck-gate.json':json.dumps(gate,sort_keys=True,indent=2)+'\n','check.py':RUN,'START-HIER.txt':'Aus entpacktem Ordner: python3 check.py ~/Downloads/Atlas16-Document45-HID-Fit\nNur Hash-Pruefung; bitte JSON Ergebnis im Postcheck-Ordner hochladen.\n'}
 with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
  for k,v in sorted(entries.items()):z.writestr(NAME+'/'+k,v)
 with zipfile.ZipFile(out) as z:require(z.testzip() is None,'invalid postcheck archive')
 print('PASS exact QSF metadata correction; independent hash recheck kit',len(gate['files']),sha(out.read_bytes()))
def verify_postcheck(fit_ev,fit_kit,cdc_ev,cdc_kit,observed,postkit,postresult):
 gate=build_gate(fit_ev,fit_kit,cdc_ev,cdc_kit,observed)
 expected=(json.dumps(gate,sort_keys=True,indent=2)+'\n').encode()
 with zipfile.ZipFile(postkit) as z:require(z.namelist().count(NAME+'/postcheck-gate.json')==1 and z.read(NAME+'/postcheck-gate.json')==expected,'postcheck gate mismatch')
 require(postresult.is_file() and not postresult.is_symlink() and 0<postresult.stat().st_size<=100000,'invalid postcheck result')
 r=json.loads(postresult.read_text())
 require(r==dict(gate_sha256=sha(expected),verified=True,file_count=len(gate['files']),errors=[],physical_access_allowed=False),'independent source/report postcheck FAILED')
 return True
if __name__=='__main__':
 p=argparse.ArgumentParser(description=__doc__)
 for n in ('fit_ev','fit_kit','cdc_ev','cdc_kit','observed','out'):p.add_argument(n,type=Path)
 a=p.parse_args();package(a.fit_ev,a.fit_kit,a.cdc_ev,a.cdc_kit,a.observed,a.out)
