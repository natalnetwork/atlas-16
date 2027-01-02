REM AtlasDB 0.2 - numeric parent and child tables, fixed keys 1..3.
REM T table, N/P row, E value, R child relation, D delete, J related row, Q cancel.
APP BOTH
DIM V(3)
DIM W(3)
DIM F(3)
DIM B
DIM S
DIM K
DIM PH
DIM OLD
DIM T
DIM NEG
DIM ER
DIM I
DIM U
DIM G
DIM SY
DIM SX
DIM Y
DIM Y0
DIM A
ON KEY
 K=EVENTVALUE()
 IF K>=97 THEN
  K=K-32
 ENDIF
 OLD=PH
 IF K=81 THEN
  PH=0
  ER=0
 ELSE
  IF OLD=0 THEN
   ER=0
   IF K=84 THEN
    B=1-B
    S=0
   ENDIF
   IF K=78 THEN
    IF S<2 THEN
     S=S+1
    ENDIF
   ENDIF
   IF K=80 THEN
    IF S>0 THEN
     S=S-1
    ENDIF
   ENDIF
   IF K=69 THEN
    IF B THEN
     IF F(S)=0 THEN
      ER=2
     ENDIF
    ENDIF
    IF ER=0 THEN
     PH=1
     T=0
     NEG=0
    ENDIF
   ENDIF
   IF K=82 THEN
    IF B THEN
     PH=2
     T=0
    ENDIF
   ENDIF
   IF K=74 THEN
    U=S+1
    I=0
    IF B THEN
     U=F(S)
     I=S+1
    ENDIF
    ER=5
    IF U THEN
     WHILE I<3
      IF F(I)=U THEN
       B=1
       S=I
       ER=0
       I=3
      ENDIF
      I=I+1
     WEND
    ENDIF
   ENDIF
   IF K=68 THEN
    IF B THEN
     W(S)=0
     F(S)=0
    ELSE
     U=0
     FOR I=0 TO 2
      IF F(I)=S+1 THEN
       U=1
      ENDIF
     NEXT I
     IF U THEN
      ER=1
     ELSE
      V(S)=0
     ENDIF
    ENDIF
   ENDIF
  ENDIF
  IF OLD=1 THEN
   IF K=45 THEN
    NEG=1
   ENDIF
   IF K>=48 THEN
    IF K<=57 THEN
     IF T<=99 THEN
      T=T+T
      T=T+T+T+T+T+K-48
     ELSE
      PH=3
      ER=4
     ENDIF
    ENDIF
   ENDIF
   IF K=10 THEN
    IF NEG THEN
     T=-T
    ENDIF
    IF B THEN
     W(S)=T
    ELSE
     V(S)=T+1000
    ENDIF
    PH=0
   ENDIF
  ENDIF
  IF OLD=2 THEN
   IF K>=49 THEN
    IF K<=51 THEN
     T=K-48
    ENDIF
   ENDIF
   IF K=10 THEN
    ER=3
    IF T>0 THEN
     IF V(T-1) THEN
      F(S)=T
      ER=0
     ENDIF
    ENDIF
    PH=0
   ENDIF
  ENDIF
 ENDIF
ENDON
ON ACTION
 IF PH=0 THEN
  B=1-B
  S=0
  ER=0
 ENDIF
ENDON
DRAW BOTH
 IF DISPLAYMODE()=GUI THEN
  G=1
  SX=85
  SY=30
  Y0=120
 ELSE
  G=0
  SX=12
  SY=1
  Y0=5
 ENDIF
 LABEL 1,0,"AtlasDB V FK JOIN"
 Y=SY
 IF B THEN
  LABEL 1,Y,"Child"
 ELSE
  LABEL 1,Y,"Parent"
 ENDIF
 LABEL SX,Y,S+1
 Y=Y+SY+SY
 IF ER=1 THEN
  LABEL 1,Y,"IN USE"
 ENDIF
 IF ER=2 THEN
  LABEL 1,Y,"EMPTY"
 ENDIF
 IF ER=3 THEN
  LABEL 1,Y,"NO PARENT"
 ENDIF
 IF ER=4 THEN
  LABEL 1,Y,"RANGE"
 ENDIF
 IF ER=5 THEN
  LABEL 1,Y,"NO MATCH"
 ENDIF
 IF G THEN
  BUTTON 10,Y0,200,35,1,"Table"
 ENDIF
 IF B THEN
  U=F(S)
  A=W(S)
 ELSE
  U=V(S)
  A=U-1000
 ENDIF
 Y=Y0+SY+SY
 IF PH THEN
  LABEL 1,Y,"EDIT"
  A=T
 ELSE
  IF U=0 THEN
   LABEL 1,Y,"EMPTY"
   A=0
  ENDIF
 ENDIF
 LABEL SX,Y,A
 IF B THEN
  IF F(S) THEN
   LABEL SX+SX,Y,F(S)
   LABEL SX+SX+SX,Y,V(F(S)-1)-1000
  ENDIF
 ENDIF
ENDDRAW
