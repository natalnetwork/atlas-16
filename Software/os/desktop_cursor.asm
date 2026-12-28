// Optional native sprite zero cursor, fixed tile 0x0c0000..0x0c007f.
// 14085 saved full BANK_CTRL, 14086 temporary word,
// 14087 trusted return, 14088 prepared, 14089/90 previous x/y,
// 14091 previous visible, 14092 init status (0 OK, 1 unsupported/fail).
(GFX_CURSOR_INIT)
@14088
M=0
@14091
M=0
@14092
M=1
@SPRITE_0_CAP
D=M
@16361
D=D+A
D=D+1
@GFX_CURSOR_RETURN
D;JNE
// Before touching tile memory, publish a disabled known descriptor.
@SPRITE_0_X
M=0
@SPRITE_0_Y
M=0
@SPRITE_0_ADDR_L
M=0
@12
D=A
@SPRITE_0_ADDR_H
M=D
@SPRITE_0_FLAGS
M=0
@227
D=A
@SPRITE_0_CKEY
M=D
@16361
D=!A
@SPRITE_0_COMMIT
M=D
@BANK_CTRL
D=M
@14085
M=D
@192
D=A
@BANK_CTRL
M=D
// Generated fixed tile stores/readback follow.
(GFX_CURSOR_TILE)
