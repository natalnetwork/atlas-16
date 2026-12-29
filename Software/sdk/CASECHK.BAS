REM Case-insensitive input with one state and two ROM presentations.
APP BOTH
DIM S$(8)
DIM N$(8)
DIM R$(8)
DIM K
ON START
 S$="yes"
 R$=""
ENDON
ON KEY
 K=EVENTVALUE()
 IF K=8 THEN
  IF LEN(S$)>0 THEN
   S$=LEFT$(S$,LEN(S$)-1)
  ENDIF
 ENDIF
 IF K>=32 THEN
  IF K<=126 THEN
   IF LEN(S$)<8 THEN
    S$=S$+CHR$(K)
   ENDIF
  ENDIF
 ENDIF
 IF K=10 THEN
  N$=UCASE$(S$)
  IF N$="YES" THEN
   R$="Accepted"
  ELSE
   R$="Type YES"
  ENDIF
 ENDIF
ENDON
ON ACTION
 IF EVENTVALUE()=1 THEN
  N$=UCASE$(S$)
  IF N$="YES" THEN
   R$="Accepted"
  ELSE
   R$="Type YES"
  ENDIF
 ENDIF
ENDON
DRAW TEXT
 LABEL 1,1,"Type YES (any case) / Enter / F1"
 TEXTVIEW 1,3,20,3,S$,LEN(S$)
 LABEL 1,7,R$
ENDDRAW
DRAW GUI
 LABEL 12,8,"Type YES (any case)"
 TEXTVIEW 12,35,180,60,S$,LEN(S$)
 BUTTON 12,110,110,30,1,"Check"
 LABEL 12,160,R$
ENDDRAW
