#!/usr/bin/env python3
from test_review_atlas_r8_raw_observer_uart import S,RAW
from review_atlas_r8_manager_uart import review
M='[    3.000000] Atlas16 isolated manager sample1 stat=00000041 ctl=00000000 mon=00000800; sample2 stat=00000041 ctl=00000000 mon=00000800; scope=2; no FPGA load\n[    3.000001] Atlas16 isolated manager observation result=0; no provider admission\n'
G=S.replace('[    2.500004] Atlas16 isolated kernel observation',RAW+M+'[    2.500004] Atlas16 isolated kernel observation')
assert review(G)['manager_cold_reset_observed'] and not review(G)['provider_qualified']
for bad in (S,G.replace(M,''),G.replace('scope=2; no FPGA load','scope=3; no FPGA load'),G.replace('stat=00000041','stat=00000044',1),G.replace('mon=00000800','mon=00000808'),G.replace('result=0; no provider admission','result=-5; no provider admission'),G.replace(M,M+M),G.replace(RAW+M,M+RAW),G.replace('reg=00000007','reg=00000003',1),G.replace('Starting kernel ...','Starting kernel ...\nreading menu.rbf')):
 assert not review(bad)['manager_cold_reset_observed'],bad
print('PASS cold manager observation and ten refused/ambiguous observations')
