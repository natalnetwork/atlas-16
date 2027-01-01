#!/usr/bin/env python3
"""Review fixture tests, not vendor timing qualification."""
import copy
from review_atlas_document45_r7_coverage import reset_pair_review,report_summary,CORNERS,RESET_NAMES
def fixture():
 rows=[]
 for c in CORNERS:
  for name in RESET_NAMES:
   for clock in ('sys','pix'):
    for kind in ('setup','hold','recovery','removal'):
     present=(clock=='sys' and kind=='removal') or (clock=='pix' and name.endswith('[1]') and kind in ('setup','hold'))
     rows.append(dict(corner=c,register=name,domain=clock,kind=kind,count='1' if present else '0',slack='0.3' if present else '-',**{'from':'test' if present else '-','to':name if present else '-'}))
  for kind in ('recovery','removal'):
   rows.append(dict(corner=c,register='local',domain='pix',kind=kind,count='1',slack='0.3',**{'from':'test','to':'test'}))
 return rows
def main():
 r=fixture();assert reset_pair_review(r)['scope_pass']
 for mutate in [
  lambda r:r.pop(),
  lambda r:r[0].update(count='1',slack='0.1',**{'from':'x','to':'y'}),
  lambda r:next(x for x in r if x['domain']=='sys' and x['kind']=='removal').update(slack='-0.1'),
  lambda r:next(x for x in r if x['domain']=='pix' and x['kind']=='setup' and x['register'].endswith('[1]')).update(count='0',slack='-',**{'from':'-','to':'-'}),
  lambda r:next(x for x in r if x['register']=='local').update(count='0',slack='-',**{'from':'-','to':'-'}),
  lambda r:r.append(copy.deepcopy(r[0])),
 ]:
  m=copy.deepcopy(r);mutate(m)
  try:good=reset_pair_review(m)['scope_pass']
  except ValueError:continue
  assert not good
 assert report_summary('Report Timing: Found 5 setup paths (0 violated).  Worst case slack is 0.128')['ok']
 assert not report_summary('Report Timing: Found 5 setup paths (1 violated).  Worst case slack is -0.128')['ok']
 assert not report_summary('Report Max Skew: Found 18 paths (2 violated). Worst case slack is -0.040')['ok']
 assert not report_summary('Report Timing: No paths were found')['ok']
 print('PASS R7 reset and timing report gate fixtures, six mutations refused')
if __name__=='__main__':main()
