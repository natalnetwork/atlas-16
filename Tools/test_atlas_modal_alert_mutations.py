"""Reject compiling defects in native alert validation and lifecycle."""
from test_atlas_modal_alert import SOURCE, assembled, verify

def change(s,old,new):
    assert s.count(old)==1,old
    return s.replace(old,new,1)

def main():
    s=SOURCE.read_text()
    mutants={
      'length':('@20\nD=D-A\n@AES_RETURN\nD;JGT','@21\nD=D-A\n@AES_RETURN\nD;JGT'),
      'printable':('@94\nD=D-A\n@AES_RETURN\nD;JGT','@95\nD=D-A\n@AES_RETURN\nD;JGT'),
      'tail':('@129\nA=M\nD=M\n@AES_RETURN\nD;JNE\n@129\nM=M+1','@129\nA=M\nD=M\n@AES_RETURN\nD;JLT\n@129\nM=M+1'),
      'stale_event':('(AES_EVENT)\n@122\nD=M\n@2\nD=D-A\n@AES_STATE\nD;JNE\n@34\nD=M\n@123\nD=D-M\n@AES_STALE\nD;JNE','(AES_EVENT)\n@122\nD=M\n@2\nD=D-A\n@AES_STATE\nD;JNE\n@34\nD=M\n@123\nD=D-M\n@AES_STALE\nD;JGT'),
      'early_input':('(AES_EVENT)\n@122\nD=M\n@2\nD=D-A\n@AES_STATE\nD;JNE','(AES_EVENT)\n@122\nD=M\n@2\nD=D-A\n@AES_STATE\nD;JGT'),
      'unsafe_default':('(AES_DEFAULT)\n@125\nD=M\n@2\nD=D-A\n@AES_CANCEL\nD;JEQ','(AES_DEFAULT)\n@125\nD=M\n@2\nD=D-A\n@AES_CANCEL\nD;JGT'),
      'generation_wrap':('@32767\nD=D-A\n@AES_EXHAUST\nD;JGE','@32767\nD=D-A\n@AES_EXHAUST\nD;JGT'),
      'forged_cancel':('@125\nD=M\n@2\nD=D-A\n@AES_IGNORED\nD;JNE','@125\nD=M\n@2\nD=D-A\n@AES_IGNORED\nD;JGT'),
      'corrupt_descriptor':('@28674\nD=A\n@139\nM=D','@28673\nD=A\n@139\nM=D'),
    }
    for name,(old,new) in mutants.items():
        candidate=change(s,old,new);assembled(candidate)
        try:verify(candidate)
        except AssertionError:print('REJECT',name)
        else:raise AssertionError(f'undetected compiling mutant {name}')
    print(f'PASS {len(mutants)} compiling native modal mutants rejected')
if __name__=='__main__':main()
