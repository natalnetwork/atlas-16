REM Atlas BASIC native source program (BASIC COUNT.BAS)
LET A = 0
WHILE A < 5
  IF A = 3 THEN
    PRINT A * 10
  ELSE
    PRINT A
  ENDIF
  A = A + 1
WEND
EXIT 42
