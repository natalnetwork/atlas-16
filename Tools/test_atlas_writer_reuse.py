"""Static dependency proof and deliberate source drift rejection."""
import argparse
from pathlib import Path
from package_atlas_dir_glob import profile_source
from atlas_cursor_overlay import components as old,build as baseline
from atlas_writer_reuse import build,components,verify_dependencies,PINNED_SCOPES
from atlas_instruction_image import sha
from atlas_dos_metadata import check_ne,replace_once
from build_atlas_os_overlay_candidate import partition
from test_atlas_gui_reuse_banked import Banked

def main(font):
    src=profile_source(font,True)
    h,_,_,_=old(src);verify_dependencies(h)
    for (a,b) in PINNED_SCOPES:
        changed=h.replace('('+a+')\n','('+a+')\n@0\n',1)
        try:verify_dependencies(changed)
        except ValueError as e:assert a in str(e) or 'dependency' in str(e)
        else:raise AssertionError(('unreviewed render dependency accepted',a))
    try:components(src+'\n@3603\nM=0\n@FAIL\n0;JMP\n')
    except ValueError as e:assert 'scratch collision' in str(e)
    else:raise AssertionError('receipt scratch conflict accepted')
    prior,_,_,pr,_=baseline(src);assert sha(prior)=='9922449649ecec54c180559df3ba4226296d9c1efa248027bfac258a5c5e999f'
    raw,_,l,r,_=build(src)
    assert l['EDITOR_LEX_VIEW'][0]==0 and l['ATX3_GUI_DRAW'][0] is None
    assert r['common_linked_words']==pr['common_linked_words']+2
    print('PASS pinned Writer dependency drift',len(PINNED_SCOPES),'plus scratch collision, old baseline exact',sha(raw),r)
    h,c,page,monitor=components(src)
    # Actual native comparator/guard and protected frame, only the one
    # targeted policy term is removed in each mutant. A real valid
    # plain view is present and equal. The fixture never renders.
    frame=[0]*4096;frame[:4]=[1,2,1,2]
    frame[4:12]=[37,31,62,792,382,1,0,2];frame[260:262]=[65,66]
    class Observe(Banked):
        def read(self,a):
            v=super().read(a)
            if getattr(self,'withdraw',False) and self.compare_reads:
                self.withdraw=False;self.ram[9905]=0
            return v
    def outcome(image,labels,kind):
        m=Observe(image,labels)
        m.mode=True;m.front=0;m.sel=0
        for address,value in {20:2,155:13,2785:1,2801:1,2802:2,2804:1,2805:2,2806:1,13722:0,3000:1,3001:0,3034:14,3035:17,3590:2,3591:0,3592:0,3593:0,3594:14,3595:17,3603:2,9905:2}.items():m.ram[address]=value
        m.banks[210]=frame.copy();m.banks[211]=frame.copy()
        if kind=='identity':m.ram[9905]=0
        elif kind=='selector':m.sel=1
        elif kind=='font-pending':m.ram[14460]=1
        elif kind=='syntax':m.ram[9909]=1
        elif kind=='font-bank':m.ram[3001]=1
        elif kind=='generic-view':m.ram[9905]=m.ram[3603]=0
        elif kind=='recheck':m.withdraw=True
        sel=m.sel;b=m.bank
        m.run('GFX_REUSE_CALL_TRY','REUSE_AFTER_TRY')
        assert m.sel==sel and m.bank==b and m.ram[3590]==0
        return m.ram[3589]
    assert outcome(raw,l,'valid')==1
    mutations={
     'identity':(f'@3603\nD=M\n@9905\nD=D-M\n@GR_RETURN\nD;JNE\n',''),
     'selector':(check_ne(3597,0,'GR_RETURN'),''),
     'font-pending':(check_ne(14460,0,'GR_RETURN'),''),
     'syntax':(check_ne(9909,0,'GR_RETURN'),''),
     'font-bank':('@3001\nD=M\n@3593\nD=D-M\n@GR_RETURN\nD;JNE\n',''),
     'generic-view':('@28674\nD=M\n@AFC_RESTORE\nD;JNE\n@WR_COMPARE_VIEW_OK','@WR_COMPARE_VIEW_OK'),
     'recheck':('@GR_RECHECK_OK\nD=A\n@3596\nM=D\n@GR_CONTEXT\n0;JMP\n','@GR_RECHECK_OK\n0;JMP\n'),
    }
    for k,(a,b) in mutations.items():
        assert outcome(raw,l,k)==0,k
        mutant=replace_once(page,a,b)
        img,_,ll,_,_=partition(h,extended=True,monitor_page=True,basic_expr_common=True,extra_common=c,extra_page=mutant,extra_monitor=monitor)
        assert outcome(img,ll,k)==1,'mutation did not expose unsafe reuse '+k
    print('PASS 7 targeted native context mutations rejected by unmutated guard')
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('font',type=Path);main(p.parse_args().font)
