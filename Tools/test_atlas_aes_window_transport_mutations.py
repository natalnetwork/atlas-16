"""Runnable native snapshot transport mutations against proof oracle."""
from atlas_aes_window_transport import source,rd,j
from test_atlas_aes_window_transport import main as verify
def main():
    s=source()
    mutations=[
       ('authoritative bank overwritten','@149\nD=M\n@1\nD=A-D\n@157\nM=D','@149\nD=M\n@1\nD=D\n@157\nM=D'),
       ('source checksum not compared','@152\nA=M\nD=M\n@155\nD=D-M\n@AWT_FAIL\nD;JNE','@152\nA=M\nD=M\n@155\nD=D-M\n@AWT_FAIL\nD=D'),
       ('inactive readback not compared','(AWT_VERIFY_LOOP)\n@153\nA=M\nD=M\n@152\nA=M\nD=D-M\n@AWT_FAIL\nD;JNE','(AWT_VERIFY_LOOP)\n@153\nA=M\nD=M\n@152\nA=M\nD=D-M\n@AWT_FAIL\nD=D'),
    ]
    for name,a,b in mutations:
        assert s.count(a)==1,(name,s.count(a))
        try:verify(src=s.replace(a,b,1))
        except AssertionError:print('REJECT executable transport mutant',name)
        else:raise AssertionError('undetected '+name)
    print('PASS 3 native bank transport mutants rejected')
if __name__=='__main__':main()
