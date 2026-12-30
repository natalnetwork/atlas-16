"""The pinned RTL budget must reject each counter drift and missing/duplicate reports."""
import json,re
from test_atlas_overlay_transport import ROOT,FIELDS,check_budget

def main():
    budget=json.loads((ROOT/"Spec/atlas_overlay_transport_cycle_budget_v1.json").read_text())
    negatives=0
    for profile in (4,8):
        nums=tuple(budget["profiles"][str(profile)][f] for f in FIELDS)
        line="PASS typed overlay transport: %d checks, %d completed responses, %d verified words, %d held/%d run cycles"%nums
        check_budget(profile,line)
        variants=["",line+"\n"+line]
        for n in re.finditer(r"\d+",line):
            variants.append(line[:n.start()]+str(int(n.group())+1)+line[n.end():])
        for bad in variants:
            try:check_budget(profile,bad)
            except AssertionError:negatives+=1
            else:raise AssertionError("budget drift accepted")
    print(f"PASS {negatives} budget counter/report mutations rejected")
if __name__=="__main__":main()
