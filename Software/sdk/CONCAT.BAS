INPUT "Name";A$
N$=STR$(42)
B$="Hello "+A$+"!"
PRINT B$
PRINT "Answer: "+N$
C$=B$
B$="Changed"
PRINT C$
EXIT LEN(C$)
