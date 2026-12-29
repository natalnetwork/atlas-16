A$="Atlas"
B$=LEFT$(A$,5)
IF A$=B$ THEN
PRINT "Same"
ENDIF
IF A$<"atlas" THEN
PRINT "Case"
ENDIF
A$="a""b"
IF A$="a""b" THEN
PRINT "Quote"
ENDIF
IF "a>b"<"a?b" THEN
PRINT "Order"
ENDIF
WHILE A$<"z"
PRINT "Loop"
A$="z"
WEND
EXIT 15
