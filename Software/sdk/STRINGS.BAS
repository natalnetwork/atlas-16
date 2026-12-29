REM Atlas BASIC immutable string variables
A$="Atlas16"
B$=A$
A$="Hello World"
PRINT A$
PRINT B$
PRINT LEN(A$)
DIM X(LEN(B$))
X(0)=42
PRINT X(0)
EXIT LEN(B$)
