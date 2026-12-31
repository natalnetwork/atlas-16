"""Contract: cold boot parser/setup/notice are page6, clean common ABI."""
import argparse,json,struct
from pathlib import Path

def check(old,new):
    a=json.loads((old/'partition.json').read_text())
    b=json.loads((new/'partition.json').read_text())
    l=json.loads((new/'labels.json').read_text())
    assert b['common_linked_words'] <= a['common_linked_words']-300, (
        'cold boot must reclaim at least 300 common ROM words',
        a['common_linked_words'],b['common_linked_words'])
    assert b['page6_words']<=8192 and b['gate_count']==a['gate_count']+1
    assert b['published_pages']==8 and not b['physical_access_allowed']
    for n in ('BOOT_CONF_BEGIN','BOOT_CONF_PARSE','BOOT_CONF_NOTICE','BOOT_CONF_NEXT','BOOT_CONF_FATAL'):
        assert l[n][0] is None,n
    for n in ('BOOT_BANK_BEGIN_BODY','BOOT_BANK_PARSE_BODY','BOOT_BANK_NOTICE_BODY','BOOT_CONF_DESKTOP_OK','BOOT_CONF_TEXT_OK','BOOT_CONF_NOTICE_INVALID','BOOT_CONF_NOTICE_READ'):
        assert l[n][0]==6,n
    for n in ('APPS32.IMG','ALT.IMG'):
        assert (old/n).read_bytes()==(new/n).read_bytes(),n
    print('PASS cold boot ROM budget ',a['common_linked_words'],'->',b['common_linked_words'],
          'page6',b['page6_words'],'single gate',b['gate_count'])

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('old',type=Path);p.add_argument('new',type=Path);x=p.parse_args();check(x.old,x.new)
