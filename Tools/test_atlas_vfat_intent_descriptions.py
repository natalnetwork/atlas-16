"""Clear bounded diagnostic messages for every intent/recovery result."""
import argparse,ctypes as C, subprocess,tempfile
from pathlib import Path
from test_atlas_vfat_exchange import ROOT,P,Result,OK,LOST,INVALID,IO,UNKNOWN,RECOVERY,EXISTS
from test_atlas_vfat_intent_replace import Outcome,Observation
from test_atlas_vfat_intent import UNCERTAIN, MISMATCH

def main():
 parser=argparse.ArgumentParser();parser.add_argument("--source",type=Path,default=ROOT/"Software/tools/atlas_vfat_intent_diagnostics.c");args=parser.parse_args()
 with tempfile.TemporaryDirectory() as td:
  so=Path(td)/'diag.so';base=ROOT/'Software/tools';src=[base/n for n in ('atlas_vfat_intent.c','atlas_vfat_exchange.c','atlas_vfat_mount.c','atlas_vfat_recovery_digest.c','atlas_vfat_intent_replace.c')]+[args.source]
  subprocess.run(['gcc','-std=c11','-O2','-Wall','-Wextra','-Werror','-shared','-fPIC','-I'+str(base),*[str(p) for p in src if p.exists()],'-lcrypto','-o',str(so)],check=True)
  l=C.CDLL(str(so));f=getattr(l,'atlas_vfat_intent_description',None);g=getattr(l,'atlas_vfat_recovery_state_description',None);h=getattr(l,'atlas_vfat_intent_replace_description',None);j=getattr(l,'atlas_vfat_intent_observation_description',None);assert f and g and h and j,'human-readable intent diagnostics missing'
  for fn in (f,g):fn.argtypes=[C.c_int];fn.restype=C.c_char_p
  h.argtypes=[C.POINTER(Outcome)];h.restype=C.c_char_p;j.argtypes=[C.POINTER(Observation)];j.restype=C.c_char_p
  texts=[f(i).decode() for i in range(10)];assert len(set(texts))==10 and all(15<=len(x)<200 for x in texts);assert 'uncertain' in texts[UNCERTAIN].lower() and 'do not retry' in texts[UNCERTAIN].lower();assert 'identity' in texts[MISMATCH].lower()
  states=[g(i).decode() for i in range(7)];assert len(set(states))==7 and all(15<=len(x)<200 for x in states)
  assert all('commit' not in x.lower() or 'not' in x.lower() for x in states)
  assert 'unknown' in f(999).decode().lower() and 'unknown' in g(999).decode().lower()
  o=Outcome(0,Result(OK,0,9),1,1);assert 'verified' in h(C.byref(o)).decode().lower()
  o=Outcome(UNCERTAIN,Result(RECOVERY,0,0),0,0);s=h(C.byref(o)).decode().lower();assert 'no external replacement' in s and 'do not retry' in s
  o=Outcome(0,Result(UNKNOWN,0,9),1,1);s=h(C.byref(o)).decode().lower();assert 'uncertain' in s and 'do not retry' in s
  o=Outcome(0,Result(12,0,8),1,1);s=h(C.byref(o)).decode().lower();assert 'old' in s and 'mismatch' in s
  o=Outcome(0,Result(OK,0,0),0,0);assert 'inconsistent' in h(C.byref(o)).decode().lower()
  ob=Observation();ob.exchange=Result(OK,0,0);ob.report.state=5;s=j(C.byref(ob)).decode().lower();assert 'new' in s and 'not' in s and 'commit' in s
  ob.exchange=Result(LOST,0,0);s=j(C.byref(ob)).decode().lower();assert 'no recovery conclusion' in s
  new_state=l.atlas_vfat_new_state_description;new_state.argtypes=[C.c_int];new_state.restype=C.c_char_p
  create=l.atlas_vfat_intent_create_description;create.argtypes=[C.POINTER(Outcome)];create.restype=C.c_char_p
  new_ob=l.atlas_vfat_new_observation_description;new_ob.argtypes=[C.POINTER(Observation)];new_ob.restype=C.c_char_p
  states=[new_state(i).decode().lower() for i in range(4)];assert len(set(states))==4 and 'not proof of commit' in states[3] and 'do not publish' in states[2]
  o=Outcome(0,Result(5,0,1),1,1);assert 'not overwritten' in create(C.byref(o)).decode().lower()
  o=Outcome(UNCERTAIN,Result(RECOVERY,0,0),0,0);assert 'do not retry' in create(C.byref(o)).decode().lower()
  o=Outcome(0,Result(OK,0,0),0,0);assert 'inconsistent' in create(C.byref(o)).decode().lower()
  ob=Observation();ob.exchange=Result(OK,0,0);ob.report.state=3;assert 'not proof of commit' in new_ob(C.byref(ob)).decode().lower()
  ob.exchange=Result(LOST,0,0);assert 'no creation recovery conclusion' in new_ob(C.byref(ob)).decode().lower()
  summary=getattr(l,'atlas_vfat_intent_summary_description',None);assert summary,'retained-summary diagnostics missing'
  summary.argtypes=[C.c_int];summary.restype=C.c_char_p
  descriptions=[summary(i).decode().lower() for i in [*range(10),999]]
  assert all('do not retry' in x for x in descriptions)
  assert 'outcome' in descriptions[0] and 'unknown' in descriptions[0] and 'not' in descriptions[0] and 'media' in descriptions[0]
  assert 'locked' in descriptions[2] and 'damaged' in descriptions[6]
  assert 'no' in descriptions[9] and 'proof' in descriptions[9]
  print('PASS 11 retained-summary status descriptions, no replay authority')
  print('PASS 4 creation observation descriptions and 5 outcome scenarios')
  print('PASS 17 diagnostic codes, 7 result/observation scenarios and unknowns')
if __name__=='__main__':main()
