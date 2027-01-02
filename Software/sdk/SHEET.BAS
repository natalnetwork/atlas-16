REM Atlas Sheet: prototype numeric spreadsheet, A..I in a 3x3 grid.
REM N/P select; E number, =A+B or =A-B formula; Enter commits; Q cancels.
APP BOTH
DIM V(9)
DIM F(9)
DIM L(9)
DIM R(9)
DIM S
DIM P
DIM K
DIM PH
DIM T
DIM NEG
DIM A
DIM B
DIM OP
DIM I
DIM J
DIM X
DIM Y
DIM Z
DIM CX
DIM CY
DIM C
DIM CH
DIM G
DIM GX
DIM DX
DIM DY
DIM SY
DIM SX
DIM OFF
ON KEY
 K=EVENTVALUE()
 IF K>=97 THEN
  IF K<=122 THEN
   K=K-32
  ENDIF
 ENDIF
 CH=0
 P=PH
 IF K=81 THEN
  PH=0
 ELSE
  IF P=0 THEN
   IF K=78 THEN
    IF S<8 THEN
     S=S+1
    ENDIF
   ENDIF
   IF K=80 THEN
    IF S>0 THEN
     S=S-1
    ENDIF
   ENDIF
   IF K=69 THEN
    PH=1
    T=0
    NEG=0
   ENDIF
   IF K=61 THEN
    PH=2
   ENDIF
  ENDIF
  IF P=1 THEN
   IF K=45 THEN
    NEG=1
   ENDIF
   IF K>=48 THEN
    IF K<=57 THEN
     IF T<=99 THEN
      T=T+T
      T=T+T+T+T+T+K-48
     ELSE
      PH=6
     ENDIF
    ENDIF
   ENDIF
   IF K=10 THEN
    IF NEG THEN
     T=-T
    ENDIF
    V(S)=T
    F(S)=0
    CH=1
    PH=0
   ENDIF
  ENDIF
  IF P>=2 THEN
   IF P<=4 THEN
    IF P=3 THEN
     IF K=43 THEN
      OP=1
      PH=4
     ENDIF
     IF K=45 THEN
      OP=2
      PH=4
     ENDIF
    ELSE
     IF K>=65 THEN
      IF K<=73 THEN
       IF P=2 THEN
        A=K-65
       ELSE
        B=K-65
       ENDIF
       PH=P+1
      ENDIF
     ENDIF
    ENDIF
   ENDIF
  ENDIF
  IF P=5 THEN
   IF K=10 THEN
    F(S)=OP
    L(S)=A
    R(S)=B
    CH=1
    PH=0
   ENDIF
  ENDIF
 ENDIF
 IF CH THEN
  FOR I=0 TO 8
   P=F(I)
   IF P<0 THEN
    F(I)=-P
   ENDIF
  NEXT I
  FOR J=0 TO 8
   FOR I=0 TO 8
    P=F(I)
    IF P>0 THEN
     A=L(I)
     B=R(I)
     IF F(A)<=0 THEN
      IF F(B)<=0 THEN
       X=V(A)
       Y=V(B)
       IF P=1 THEN
        Z=X+Y
       ELSE
        Z=X-Y
       ENDIF
       IF Z>=-9999 THEN
        IF Z<=9999 THEN
         V(I)=Z
         F(I)=-P
        ENDIF
       ENDIF
      ENDIF
     ENDIF
    ENDIF
   NEXT I
  NEXT J
 ENDIF
ENDON
ON ACTION
 IF PH=0 THEN
  K=EVENTVALUE()
  IF K>=1 THEN
   IF K<=9 THEN
    S=K-1
   ENDIF
  ENDIF
 ENDIF
ENDON
DRAW BOTH
 IF DISPLAYMODE()=GUI THEN
  G=1
  GX=80
  CY=90
  DX=230
  DY=95
  SY=35
  SX=110
  OFF=100
 ELSE
  G=0
  GX=1
  CY=3
  DX=12
  DY=3
  SY=1
  SX=7
  OFF=3
 ENDIF
 LABEL GX,0,"Sheet N/P E = Q"
 LABEL GX,SY,S+1
 LABEL GX+SX,SY,PH
 LABEL GX+SX+SX,SY,T
 CX=GX
 C=0
 FOR I=0 TO 8
  X=CX
  Y=CY
  IF G THEN
   BUTTON CX,CY,200,34,I+1,"Cell"
   X=X+12
   Y=Y+39
  ENDIF
  LABEL X,Y,I+1
  IF F(I)<=0 THEN
   LABEL X+OFF,Y,V(I)
  ELSE
   LABEL X+OFF,Y,"ERROR"
  ENDIF
  CX=CX+DX
  C=C+1
  IF C=3 THEN
   CX=GX
   CY=CY+DY
   C=0
  ENDIF
 NEXT I
ENDDRAW
