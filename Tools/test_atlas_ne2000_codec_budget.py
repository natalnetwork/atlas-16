"""Regression gate rejects count, result and toolchain drift."""
import copy,json,tempfile
from pathlib import Path
from profile_atlas_ne2000_codec import check_budget
ROOT=Path(__file__).resolve().parents[1]
budget=ROOT/'Spec/atlas_hps_codec_arm_budget_v1.json'
profile=json.loads((ROOT/'Spec/atlas_hps_codec_arm_pairs_v1.json').read_text())
check_budget(budget,profile)
for field,value in [('compiler','different compiler'),('qemu','different QEMU'),('measurement','physical cycles'),('flags',[])]:
    altered=copy.deepcopy(profile);altered[field]=value
    try:check_budget(budget,altered)
    except AssertionError:pass
    else:raise AssertionError('accepted profile drift '+field)
for field,value in [('operation','unknown'),('input',999),('status',1),('result','bad'),('traced_guest_instruction_units',55)]:
    altered=copy.deepcopy(profile);altered['rows'][0]['candidate'][field]=value
    try:check_budget(budget,altered)
    except AssertionError:pass
    else:raise AssertionError('accepted case drift '+field)
with tempfile.TemporaryDirectory() as td:
    path=Path(td)/'budget.json';data=json.loads(budget.read_text());data['rows'].pop()
    path.write_text(json.dumps(data))
    try:check_budget(path,profile)
    except AssertionError:pass
    else:raise AssertionError('accepted truncated budget')
print('PASS pinned codec budget and 10 incompatible/regression negatives')
