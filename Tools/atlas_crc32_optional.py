"""Research-only optional 19-word local CRC driver; candidate aperture.

The actual original CRC routine remains the fallback. No production
MMIO address or OS public capability is allocated by this module.
"""
from atlas_dos_snapshot import crc_routine
CAP,CTRL,STATUS,DATA,HI,LO=range(0x6600,0x6606)
MAGIC=0xc319
# Reuse private existing CRC scratch 280..286; 450..468 input immutable.
# Never touch bank select, owner/lease, requests or state outside routine.
def optional_crc_routine():
    return f'''(SNAP_CRC)
@{CAP}
D=M
@{65536-MAGIC}
D=D+A
@SNAP_CRC_SOFTWARE
D;JNE
// Acquiring this arithmetic engine is not acquiring a file/owner lease.
@{CTRL}
M=0
@{STATUS}
D=M
@SNAP_CRC_HW_FALLBACK
D;JNE
@{CTRL}
M=1
@{STATUS}
D=M
D=D-1
@SNAP_CRC_HW_FALLBACK
D;JNE
@450
D=A
@280
M=D
@283
M=1
(SNAP_CRC_HW_WORD)
@280
A=M
D=M
@{DATA}
M=D
@280
MD=M+1
@469
D=D-A
@SNAP_CRC_HW_LAST
D;JEQ
// Maintain full expected status (accepted count and READY/BUSY).
@283
D=M
@256
D=D+A
@283
M=D
D=D+1
@284
M=D
@SNAP_CRC_HW_POLL
0;JMP
(SNAP_CRC_HW_LAST)
// Last word changes READY to DONE; BUSY remains accepted count | 2.
@283
D=M
@259
D=D+A
@283
M=D
D=D-1
D=D-1
@284
M=D
(SNAP_CRC_HW_POLL)
@32
D=A
@285
M=D
(SNAP_CRC_HW_WAIT)
// Compare both alternatives against the same status sample;
// BUSY may end between two CPU loads.
@{STATUS}
D=M
@286
M=D
@283
D=D-M
@SNAP_CRC_HW_ACCEPTED
D;JEQ
@286
D=M
@284
D=D-M
@SNAP_CRC_HW_FALLBACK
D;JNE
@285
MD=M-1
@SNAP_CRC_HW_WAIT
D;JGT
@SNAP_CRC_HW_FALLBACK
0;JMP
(SNAP_CRC_HW_ACCEPTED)
@280
D=M
@469
D=D-A
@SNAP_CRC_HW_WORD
D;JLT
@{HI}
D=M
@281
M=D
@{LO}
D=M
@282
M=D
@{STATUS}
D=M
@283
D=D-M
@SNAP_CRC_HW_FALLBACK
D;JNE
@{CTRL}
M=0
@{STATUS}
D=M
@SNAP_CRC_HW_FALLBACK
D;JNE
@299
A=M
0;JMP
(SNAP_CRC_HW_FALLBACK)
// Hardware could be absent only after matching capability, or faulted;
// abort best-effort, calculate from immutable original input.
@{CTRL}
M=0
@SNAP_CRC_SOFTWARE
0;JMP
'''+crc_routine().replace('(SNAP_CRC)','(SNAP_CRC_SOFTWARE)',1)
