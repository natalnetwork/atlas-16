REM Atlas BASIC: 0-based integer arrays
DIM A(6)
S=0
FOR I=0 TO 5
    A(I)=I*I
    S=S+A(I)
NEXT I
PRINT "Squares:"
FOR I=0 TO 5
    PRINT A(I)
NEXT I
PRINT "Sum:"
PRINT S
EXIT S
