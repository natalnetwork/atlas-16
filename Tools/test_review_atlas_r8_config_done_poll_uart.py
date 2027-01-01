#!/usr/bin/env python3
from test_review_atlas_r8_first_config_uart import X,C0
from review_atlas_r8_config_done_poll_uart import review
P='Atlas16 isolated completion phase=data_written rc=0 stat=00000052 ctl=000003c1 mon=00000b01 dclkstat=00000000\nAtlas16 isolated completion phase=conf_done rc=0 mon=00000f03 samples=2\nAtlas16 isolated completion phase=dclk rc=0 stat=00000053 ctl=000002c1 mon=00000f03 dclkstat=00000000\nAtlas16 isolated completion phase=user_mode rc=0 stat=00000054 ctl=000002c1 mon=00000f07 dclkstat=00000000\n'
Y=X.replace(C0,C0+P);assert review(Y)['isolated_first_config_observed'] and not review(Y)['provider_qualified']
for bad in [X,Y.replace('samples=2','samples=101'),Y.replace('conf_done rc=0','conf_done rc=-5'),Y.replace('mon=00000f03 samples','mon=0000080b samples'),Y.replace('user_mode rc=0 stat=00000054','user_mode rc=0 stat=00000053'),Y.replace(P,P+P),Y.replace(C0+P,P+C0)]:assert not review(bad)['isolated_first_config_observed']
print('PASS exact completion phases plus 7 negative variants')
