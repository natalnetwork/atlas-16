"""Opt-in fix: packed AtlasFS bytes must remain immutable until unpacked."""
import re
def safe_unpack(source):
    # Packed 2048-byte source occupies 4096..5119. Previous scratch
    # 4481 and 4703..4707 were inside that exact staging span.
    # Delay source length publication until all packed bytes are read;
    # use exclusive native BASIC/editor scratch 9921..9925 meanwhile.
    anchor="@131\nD=M\n@4481\nM=D\n@4703\nM=D"
    assert source.count(anchor)==1
    source=source.replace(anchor,"@131\nD=M\n@4703\nM=D",1)
    anchor="(SB_EXECUTE)\n"
    assert source.count(anchor)==1
    source=source.replace(anchor,anchor+"@131\nD=M\n@4481\nM=D\n",1)
    return re.sub(r"(?m)^@(470[3-7])$",lambda m:"@"+str(9921+int(m[1])-4703),source)
