REM Array-backed text view: press letters to replace the second character.
APP BOTH
DIM BUF(8)
DIM N
DIM I
ON START
  N = 4
  FOR I = 0 TO N - 1
    BUF(I) = 65 + I
  NEXT I
ENDON
ON KEY
  IF EVENTVALUE() >= 32 THEN
    IF EVENTVALUE() <= 126 THEN
      BUF(1) = EVENTVALUE()
    ENDIF
  ENDIF
ENDON
DRAW TEXT
  LABEL 1, 1, "Press a letter"
  TEXTVIEW 1, 3, 30, 5, BUF, N, 0
ENDDRAW
DRAW GUI
  LABEL 12, 8, "Array-backed document: press a letter"
  TEXTVIEW 12, 32, 400, 180, BUF, N, 0
ENDDRAW
