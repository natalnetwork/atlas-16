# Reference-only graphics profile. The normal API 1.0 ROM rejects
# SYS 7–9. Build with --graphics-reference; do not deploy yet.
import atlasos
atlasos.gfx_clear(3)
atlasos.fill_rect(101,100,7,4,224)
atlasos.present()
print("GRAPHICS OK")
exit(42)
