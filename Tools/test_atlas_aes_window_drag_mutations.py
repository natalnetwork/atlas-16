"""Runnable native Window drag mutations, exact independent oracle."""
from atlas_aes_window_drag import source,rd,r,st,cv,j
from test_atlas_aes_window_drag import verify
def main():
    s=source()
    changes=[
      ('creation minimum ignored','@38\nD=M\n@62\nD=D-M\n@AW_BAD\nD;JLT','@38\nD=M\n@62\nD=D-M\n@AW_BAD\nD=D'),
      ('programmatic resize ignores flag', '(AWB_RECT_RESIZE)\n'+r(3)+'@8\nD=D&A\n'+j('AW_PHASE','D;JEQ'),
       '(AWB_RECT_RESIZE)\n'+r(3)+'@8\nD=D&A\n'+j('AW_PHASE','D;JLT')),
      ('sequence gap accepted','@79\nD=M\nD=D+1\n@16383\nD=D&A\n@110\nD=D-M\n@AWB_STALE_CAPTURE\nD;JNE','@79\nD=M\nD=D+1\n@16383\nD=D&A\n@110\nD=D-M\n@AWB_STALE_CAPTURE\nD;JGT'),
      ('preview commits immediately','@32\nD=M\n@10\nD=D-A\n@AWB_RELEASE\nD;JNE','@32\nD=M\n@10\nD=D-A\n@AWB_RELEASE\nD;JEQ'),
      ('horizontal minimum uses vertical',rd(92)+'@98\nD=D-M\n'+st(111)+rd(71),rd(92)+'@99\nD=D-M\n'+st(111)+rd(71)),
      ('edge excludes fifth pixel','@AWB_EDGE_RIGHT_DONE\nD;JGT','@AWB_EDGE_RIGHT_DONE\nD;JGE'),
      ('capture not fully cleared',cv(86,16)+'(AWB_CLEAR_LOOP)\n',cv(86,15)+'(AWB_CLEAR_LOOP)\n'),
      ('foreign handle aborts own capture',rd(65)+'@34\nD=D-M\n'+j('AW_STALE','D;JNE'),rd(65)+'@34\nD=D-M\n'+j('AWB_STALE_CAPTURE','D;JNE')),
      ('hover capture mutates instead of probe','@14\nD=D-A\n@AWB_CAPTURE_MUTATE\nD;JNE','@14\nD=D-A\n@AWB_CAPTURE_MUTATE\nD;JEQ')
    ]
    for name,a,b in changes:
        assert s.count(a)==1,(name,s.count(a))
        try:verify(s.replace(a,b,1))
        except AssertionError:print('REJECT executable drag mutant',name)
        else:raise AssertionError('undetected '+name)
    print('PASS',len(changes),'native Window drag mutants rejected')
if __name__=='__main__':main()
