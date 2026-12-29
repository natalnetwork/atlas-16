REM Shared text field: type, Backspace, F1, clear button.
APP BOTH
DIM NAME$(24)
ON START
  NAME$ = "Atlas"
ENDON
ON KEY
  IF EVENTVALUE() = 8 THEN
    IF LEN(NAME$) > 0 THEN
      NAME$ = LEFT$(NAME$, LEN(NAME$)-1)
    ENDIF
  ELSE
    IF EVENTVALUE() >= 32 THEN
      IF EVENTVALUE() <= 126 THEN
        IF LEN(NAME$) < 24 THEN
          NAME$ = NAME$ + CHR$(EVENTVALUE())
        ENDIF
      ENDIF
    ENDIF
  ENDIF
ENDON
ON ACTION
  IF EVENTVALUE() = 1 THEN
    NAME$ = ""
  ENDIF
ENDON
DRAW TEXT
  LABEL 1, 1, "Type / Backspace / F1"
  LABEL 1, 3, NAME$
  LABEL 1, 5, LEN(NAME$)
ENDDRAW
DRAW GUI
  LABEL 12, 8, "Type / Backspace / F1"
  TEXTVIEW 12, 35, 360, 85, NAME$, LEN(NAME$)
  BUTTON 12, 140, 90, 30, 1, "Clear"
ENDDRAW
