#!/usr/bin/env python3
from test_review_atlas_r8_manager_uart import G,M,RAW
from review_atlas_r8_first_config_uart import review
M0=M.replace('stat=00000041 ctl=00000000 mon=00000800','stat=00000050 ctl=00000200 mon=00000b01').replace('scope=2','scope=5')
C0='[    3.100000] Atlas16 isolated first-config guard=0 stat=00000050 ctl=00000200 mon=00000b01; all bridges isolated\n'
C1='[    3.200000] Atlas16 isolated first-config guard=1 stat=00000054 ctl=000002c0 mon=00000f07; all bridges isolated\n'
R='[    3.200001] Atlas16 isolated first-config result=0 checks=2 image_witness=1; no provider admission\n'
X=G.replace(M,M0).replace('[    3.000001] Atlas16 isolated manager observation',RAW+C0+RAW+C1+R+'[    3.000001] Atlas16 isolated manager observation')
assert review(X)['isolated_first_config_observed'] and not review(X)['provider_qualified']
for bad in [G,X.replace('guard=0','guard=1',1),X.replace('mon=00000f07','mon=00000f05'),X.replace('ctl=000002c0','ctl=000003c0'),X.replace('checks=2','checks=1'),X.replace('image_witness=1','image_witness=0'),X.replace('result=0 checks','result=-5 checks'),X.replace(RAW+C1,C1+RAW),X.replace(R,R+R),X.replace('reg=00000007','reg=00000003',1),X.replace('Starting kernel ...','Starting kernel ...\nreading menu.rbf')]:assert not review(bad)['isolated_first_config_observed']
print('PASS first configuration marker sequence and 11 refused variants')
