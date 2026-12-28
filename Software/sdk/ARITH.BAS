REM Arithmetic and structured control.
APP TEXT
DIM X
DIM I
DIM J
DIM S
ON START
  X = 32768
  S = 0
  FOR I = -2 TO 2
    FOR J = 1 TO 3
      S = S + I * J
    NEXT J
  NEXT I
  WHILE S < 5
    S = S + 1
  WEND
ENDON
DRAW TEXT
  LABEL 0, 0, X
  LABELU 0, 1, 65535
  LABEL 0, 2, S
  LABEL 0, 3, -2 * 3 + 1
  LABELU 0, 4, (65535 * 65535)
  LABELU 0, 5, NOT 0 AND 3 XOR 1 OR 8
ENDDRAW
