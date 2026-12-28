import atlasos
x=10
i=0
atlasos.gfx_clear(3)
while i<4:
    atlasos.fill_rect(x,20,7,4,224)
    x=x+10
    i=i+1
atlasos.present()
exit(42)
