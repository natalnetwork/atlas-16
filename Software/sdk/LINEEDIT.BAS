REM One field, a zero-based caret, two native presentations.
APP BOTH
DIM S$(24)
DIM T$(24)
DIM P
DIM K
ON START
 S$="Atlas16"
 P=LEN(S$)
ENDON
ON KEY
 K=EVENTVALUE()
 IF K=256 THEN
  IF P>0 THEN
   P=P-1
  ENDIF
 ENDIF
 IF K=257 THEN
  IF P<LEN(S$) THEN
   P=P+1
  ENDIF
 ENDIF
 IF K=8 THEN
  IF P>0 THEN
   T$=MID$(S$,P+1,LEN(S$)-P)
   P=P-1
   S$=LEFT$(S$,P)
   S$=S$+T$
  ENDIF
 ENDIF
 IF K>=32 THEN
  IF K<=126 THEN
   IF LEN(S$)<24 THEN
    T$=MID$(S$,P+1,LEN(S$)-P)
    S$=LEFT$(S$,P)
    S$=S$+CHR$(K)
    S$=S$+T$
    P=P+1
   ENDIF
  ENDIF
 ENDIF
ENDON
DRAW TEXT
 LABEL 1,1,"Type / Left / Right / Backspace / F1"
 TEXTVIEW 1,3,40,4,S$,P
ENDDRAW
DRAW GUI
 LABEL 12,8,"Type / Left / Right / Backspace / F1"
 TEXTVIEW 12,35,360,85,S$,P
ENDDRAW
