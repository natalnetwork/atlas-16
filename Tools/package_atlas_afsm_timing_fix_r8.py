#!/usr/bin/env python3
"""Correct only the literal QSF node spelling proven rejected in actual R7."""
import argparse,zipfile
from pathlib import Path,PurePosixPath
from package_atlas_afsm_timing_fix_r7 import NODES,sha
from review_atlas_afsm_timing_fix import review,get_rows
from review_atlas_afsm_cdc_details import details
from test_atlas_afsm_qsf_sync_targets import verify
OLD='Atlas16-AFSM-TimingFix-R7';NEW='Atlas16-AFSM-TimingFix-R8'
R7_SHA='0fdc11293a8962fffdc714a4faff0bcd1dc32fb8fcd387a71c14935a3843fb44'
FIT_SHA='4916417a6cf9f550a3ec941039062a4de97ef727442104b3bea8798cf5f094b0'
CDC_SHA='b63af9086ed766d6fd63685410983d8efa13b2638f6308b54f21f6c175ba193d'
README='''ATLAS16 AFSM TIMINGFIX R8 – NUR ANALYSE / FIT / TIMEQUEST
ZIP entpacken; im Verzeichnis Atlas16-AFSM-TimingFix-R8:
  bash refit.sh
Falls das bisherige R7-Projekt woanders liegt:
  bash refit.sh /pfad/zu/Atlas16-AFSM-TimingFix-R7/qsys

R7: 50 MHz, Setup +0,232 ns, Hold +0,076 ns, keine negativen Timing-Pfade.
Quartus meldete Fehler 136021 fuer alle 14 Synchronisierer-Zuordnungen:
Geschweifte Klammern wurden als Teil des Knotennamens betrachtet.
R8 korrigiert nur diese Namen in QSF (wie die bestehenden Bus-Pins).
Keine RTL-, SDC-, Qsys-, Pin-, Takt- oder Seed-Aenderung.
Keine pauschalen Ausnahmen, keine neuen physischen Zugriffe.
Frischer Fit + CDC-Bericht erfolgen gemeinsam; aus dem R8-Ordner senden:
  Atlas16-AFSM-TimingFix-R8-Evidence.tar.gz
  Atlas16-AFSM-TimingFix-R8-CDC-Evidence.tar.gz (falls erzeugt)
Keine FPGA-Programmierung.
'''
def package(source,fit,cdc,out):
    assert tuple(sha(p.read_bytes()) for p in (source,fit,cdc))==(R7_SHA,FIT_SHA,CDC_SHA)
    f=review(fit,source);d=details(fit,source,cdc)
    assert f['reported_timing_nonnegative'] and f['worst_setup_slack_ns']==.232
    assert all(c['not_calculated'] and c['count']==5 for c in d['corners'].values())
    rows=get_rows(fit);r=rows['atlas_afsm_map.fit.rpt'].decode('latin1')
    for node,_ in NODES:
        for assignment in ('ADV_NETLIST_OPT_METASTABLE_REGS','ANALYZE_METASTABILITY'):
            assert f'Ignored assignment {assignment} which contains an invalid node name "{{{node}}}"' in r
    with zipfile.ZipFile(source) as z:
        files={}
        for n in z.namelist():
            p=PurePosixPath(n);assert p.parts[0]==OLD and not p.is_absolute() and '..' not in p.parts
            k=str(PurePosixPath(*p.parts[1:]));assert k not in files and not n.endswith('/')
            files[k]=z.read(n)
    expected={n:h for h,n in (ln.split('  ',1) for ln in files.pop('SOURCE-SHA256SUMS').decode().splitlines())}
    assert set(expected)==set(files) and all(sha(files[n])==h for n,h in expected.items())
    qsf=files['atlas_afsm_map.qsf'];modified=qsf
    for node,_ in NODES:
        old=f'-to {{{node}}}'.encode();new=f'-to {node}'.encode()
        assert modified.count(old)==2;modified=modified.replace(old,new)
    assert len(modified)==len(qsf)-28;files['atlas_afsm_map.qsf']=modified
    files['START-HIER.txt']=README.encode()
    script=files['refit.sh'];script=script.replace(b'Atlas16-AFSM-TimingFix-R6/qsys',b'Atlas16-AFSM-TimingFix-R7/qsys').replace(b'Atlas16-AFSM-TimingFix-R7-Evidence.tar.gz',b'Atlas16-AFSM-TimingFix-R8-Evidence.tar.gz').replace(b'Atlas16-AFSM-TimingFix-R7-CDC-Evidence.tar.gz',b'Atlas16-AFSM-TimingFix-R8-CDC-Evidence.tar.gz')
    files['refit.sh']=script
    assert {n for n in files if sha(files[n])!=expected[n]}=={'atlas_afsm_map.qsf','START-HIER.txt','refit.sh'}
    files['SOURCE-SHA256SUMS']=''.join(f'{sha(b)}  {n}\n' for n,b in sorted(files.items())).encode()
    with zipfile.ZipFile(out,'x',zipfile.ZIP_DEFLATED) as z:
        for n,b in sorted(files.items()):z.writestr(NEW+'/'+n,b)
    with zipfile.ZipFile(out) as z:
        assert z.testzip() is None and all(z.read(NEW+'/'+n)==b for n,b in files.items())
    verify(out)
    print(out,out.stat().st_size,sha(out.read_bytes()))
if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    for n in ('source','fit','cdc','output'):p.add_argument(n,type=Path)
    a=p.parse_args();package(a.source,a.fit,a.cdc,a.output)
