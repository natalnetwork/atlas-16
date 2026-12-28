"""Shared logical geometry for desktop scene and pointer hit regions."""
WINDOW=(232,83,390,285)
x,y,w,h=WINDOW
LANGUAGE_BUTTONS=((x+18,'BASIC'),(x+136,'Python'),(x+254,'C'))
# Coordinates half-open. The desktop icon hit boxes include their labels.
HIT_REGIONS=(
    ('WINDOW_CLOSE',x+w-23,y+5,17,17),
    *((name.upper(),bx,y+205,100,34) for bx,name in LANGUAGE_BUTTONS),
    ('FILE_MENU',118,0,62,26),('TOOLS_MENU',180,0,68,26),('SYSTEM_MENU',248,0,88,26),
    ('DISK',22,58,74,67),('TERMINAL',18,138,82,75),('BASIC_ICON',24,230,70,74),
)
