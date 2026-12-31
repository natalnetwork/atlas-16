"""Compile real Window instruction mutants and demand oracle rejection."""
from test_atlas_aes_window import SOURCE,verify
def once(s,a,b):
    if s.count(a)!=1:raise ValueError(('mutation anchor drift',a,s.count(a)))
    return s.replace(a,b,1)
def main():
    s=SOURCE.read_text()
    changes=[
    ('wrong owner accepted','@33\nD=D-M\n@AW_STALE\nD;JNE','@33\nD=D-M\n@AW_STALE\nD;JGT'),
    ('stale revision accepted','@40\nD=D-M\n@AW_STALE\nD;JNE','@40\nD=D-M\n@AW_STALE\nD;JLT'),
    ('close excludes left edge','@AW_CLICK_CLOSE\nD;JGE','@AW_CLICK_CLOSE\nD;JGT'),
    ('disabled maximize accepted','@2\nD=D&A\n@AW_IGNORE\nD;JEQ','@2\nD=D&A\n@AW_IGNORE\nD=D'),
    ('restore copies current rect','@10\nD=D+A\n@85\nM=D\n@85\nD=M\n@88\nM=D','@6\nD=D+A\n@85\nM=D\n@85\nD=M\n@88\nM=D'),
    ]
    for name,a,b in changes:
        try:verify(once(s,a,b))
        except AssertionError:print('REJECT executable Window mutant',name)
        else:raise AssertionError('undetected '+name)
    print('PASS',len(changes),'native Window mutants rejected')
if __name__=='__main__':main()
