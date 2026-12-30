"""Actual linked native BASIC error queue, bounded and cold path only."""
import argparse,json,struct
from pathlib import Path
from package_atlas_dir_glob import profile_source
from atlas_error_basic_rom import build,patch
from atlas_dos_revoke_compact import components
from build_atlas_os_overlay_candidate import partition
HEADLINES={2:"SYNTAX",3:"NUMBER RANGE",4:"UNDEFINED VAR",5:"STACK FULL",6:"CAPACITY",7:"BUDGET LIMIT",8:"DIVIDE BY ZERO",9:"FOR STEP ZERO",10:"BAD BOUNDS",11:"INPUT CANCEL"}
from atlas_dos_revoke_compact import build as prior
from hack_ref import Hack
from atlas_error_catalog import Catalog,Observation,inventory
from atlas_instruction_image import sha

class Native(Hack):
    def __init__(self,img,labels,status,line):
        super().__init__();self.words=struct.unpack(f'<{len(img)//2}H',img)
        self.pc=labels['SB_ERROR'][1];self.sel=1;self.labels=labels
        self.ram=[0xa55a]*32768
        self.ram[4482]=status;self.ram[4485]=line
        self.writes=[]
    def write(self,a,v):
        assert a==188 or a==159 or 192<=a<=232 or 4674<=a<=4702,(self.pc,a)
        self.writes.append(a);super().write(a,v)
    def run(self):
        for i in range(5000):
            self.step(self.words[self.pc+(8192*self.sel if self.pc>=24576 else 0)])
            if self.pc==self.labels['SHELL_START_OUTPUT'][1]:break
        else:raise AssertionError('formatter exceeded budget')
        q=self.ram[192:233];end=q.index(0)
        return ''.join(chr(c) for c in q[:end]),i+1

def main(font):
    src=profile_source(font,True)
    base,_,bl,br,_=prior(src);img,_,l,r,_=build(src)
    assert r['common_linked_words']==br['common_linked_words']
    assert r['page0_words']==br['page0_words'] and r['page2_words']==br['page2_words'] and r['page3_words']==br['page3_words']
    assert r['page1_words']<=7300 and r['page1_words']>br['page1_words']
    assert l['SB_ERROR'][0]==1 and l['SB_SUCCESS']==bl['SB_SUCCESS']
    assert l['SB_ERROR']==bl['SB_ERROR']
    root=Path(__file__).resolve().parents[1]
    old=Catalog.load(root/'Spec/atlas_error_catalog_v1.json',root/'Spec/atlas_error_shell_sites_v1.json')
    new=Catalog.load(root/'Spec/atlas_error_catalog_v1.json',root/'Spec/atlas_error_shell_sites_basic_candidate_v1.json')
    assert old.pin==sha(base) and new.pin==sha(img)
    assert inventory(struct.unpack(f'<{len(img)//2}H',img),l)==new.sites==old.sites
    for site in new.sites:
        assert new.shell(Observation(new.pin,site['page'],site['pc'],site['raw'],True)).kind!='unknown'
        assert old.shell(Observation(new.pin,site['page'],site['pc'],site['raw'],True)).kind=='unknown'
    # Unchanged common and other overlays except relocated code addresses
    # to page1 (gates); the real full runtime comparison checks behavior.
    maxn=0;tests=0;normal=[]
    for status in list(range(0,14))+[32767,32768,65534,65535]:
        for line in (0,1,2,9,10,99,100,255,256,257,32768,65535):
            c=Native(img,l,status,line);expected=(f'BAS-{status:03d} {HEADLINES[status]}' if status in HEADLINES else 'SYS-000 BASIC ERROR')
            expected+=' LINE '+(str(line) if 1<=line<=256 else '?')
            got,n=c.run();assert got=='\n'+expected+'\nATLAS> ',(status,line,got,expected)
            assert c.ram[188]==74 and c.ram[4482]==status and c.ram[4485]==line
            assert c.ram[191]==c.ram[233]==0xa55a and c.sel==1
            maxn=max(maxn,n);tests+=1
            if line in (1,256) and status in HEADLINES:
                old=Native(base,bl,status,line);oq,on=old.run();assert oq==f'\nBASIC ERROR {status} LINE {line}\nATLAS> '
                normal.append((status,line,on,n))
    assert maxn<=900,maxn
    print('PASS native BASIC diagnostic queue',tests,'cases max',maxn,'retired instructions, code words old/new',br['page1_words'],r['page1_words'])
    print('Paired cold formatting',normal)
    print('Candidate',r)
    h,c,p,m=components(src);changed=patch(h)
    # Compiling targeted mutants must be caught by the same queue oracle.
    mutants=[
        ('@9\nD=D-A\n@ERR_BAS_UNKNOWN','@10\nD=D-A\n@ERR_BAS_UNKNOWN',12,3),
        ('@ERR_BAS_8\n0;JMP','@ERR_BAS_9\n0;JMP',8,3),
        ('@256\nD=D-A\n@ERR_BAS_LINE_UNKNOWN','@257\nD=D-A\n@ERR_BAS_LINE_UNKNOWN',8,257),
        ('@63\nD=A\n@4685','@48\nD=A\n@4685',8,0),
        ('@74\nD=A\n@188\nM=D\n@4482','@73\nD=A\n@188\nM=D\n@4482',8,3)]
    for old,new,status,line_num in mutants:
        assert changed.count(old)==1,old
        mi,_,ml,_,_=partition(changed.replace(old,new,1),extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=p,extra_monitor=m)
        mm=Native(mi,ml,status,line_num)
        expected=(f'BAS-{status:03d} {HEADLINES[status]}' if status in HEADLINES else 'SYS-000 BASIC ERROR')+' LINE '+(str(line_num) if 1<=line_num<=256 else '?')
        try:
            actual,_=mm.run()
            assert actual=='\n'+expected+'\nATLAS> ' and mm.ram[188]==74
        except (AssertionError,ValueError):pass
        else:raise AssertionError(('mutant survived',old))
    print('PASS five compiling native diagnostic mutants rejected')

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('font',type=Path);main(p.parse_args().font)
