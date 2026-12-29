"""Opt-in native glyph optimization: identical row masks form rectangles.
All existing validation, back-surface ownership, clipping, RMW and
error handling remain in the guarded FILL. No new hardware instruction.
"""
def enable_vertical_merge(source):
    def once(old,new):
        nonlocal source
        if source.count(old)!=1:raise ValueError("glyph merge anchor drift")
        source=source.replace(old,new,1)
    once("@14011\nM=D\n@14013\nM=0\n@14014\nM=1\n@14016\nM=0\n(GFX_GLYPH_SCAN)",
         """@14011
M=D
@14025
M=1
(GFX_GLYPH_MERGE_NEXT)
@14012
D=M
@14025
D=D+M
@14026
M=D
@14003
D=D-M
@GFX_GLYPH_MERGE_DONE
D;JGE
@14026
D=M
@14032
A=D+A
D=M
@14011
D=D-M
@GFX_GLYPH_MERGE_DONE
D;JNE
@14025
M=M+1
@GFX_GLYPH_MERGE_NEXT
0;JMP
(GFX_GLYPH_MERGE_DONE)
@14011
D=M
@GFX_GLYPH_ROW_DONE
D;JEQ
@14013
M=0
@14014
M=1
@14016
M=0
(GFX_GLYPH_SCAN)""")
    once("(GFX_GLYPH_ROW_DONE)\n@14012\nM=M+1\nD=M\n",
         "(GFX_GLYPH_ROW_DONE)\n@14025\nD=M\n@14012\nMD=D+M\n")
    once("@13703\nM=1\n@14004\nD=M\n","@14025\nD=M\n@13703\nM=D\n@14004\nD=M\n")
    return source
