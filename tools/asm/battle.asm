.psx
.open "1429.bin", 0x80141418

; "Drum No. J05 gained!": the drum's code in paired letters. The game makes it from this table and two fullwidth
; digits (82 4F+n each) in an 8-byte buffer at sp+68. " J" + "05" are two cells of the paired-letter renderer.
; Every place is listed in tools/sites.py.
.org 0x80142488                 ; seven entries of six bytes, NUL-terminated
    .byte 0x20,"J",0,0,0,0
    .byte 0x20,"L",0,0,0,0
    .byte 0x20,"S",0,0,0,0
    .byte 0x20,"H",0,0,0,0
    .byte "CK",0,0,0,0          ; two letters in the Japanese too
    .byte 0x20,"P",0,0,0,0
    .byte 0x20,"T",0,0,0,0

; The three copies of the number maker: s0 or s1 = tens, then ones.
.org 0x801980f8
    addiu v0,zero,0
    sb v0,0x68(sp)
    sb v0,0x6a(sp)
.org 0x8019810c
    addiu v1,s0,0x30
.org 0x80198120
    addiu v0,s0,0x30
    sb v1,0x68(sp)
    sb v0,0x69(sp)

.org 0x801986c8
    addiu v0,zero,0
    sb v0,0x68(sp)
    sb v0,0x6a(sp)
.org 0x801986dc
    addiu v1,s0,0x30
.org 0x801986f0
    addiu v0,s0,0x30
    sb v0,0x69(sp)
.org 0x80198700                 ; in the delay slot of the branch at 801986fc
    sb v1,0x68(sp)

.org 0x801989e4
    addiu v0,zero,0
    sb v0,0x68(sp)
    sb v0,0x6a(sp)
.org 0x801989f8
    addiu v1,s1,0x30
.org 0x80198a0c
    addiu v0,s1,0x30
    sb v1,0x68(sp)
    sb v0,0x69(sp)

; "You can't use that. Its spring has run down." on the status pages: the low byte of a3 is rows * 16 + 13, and this
; call asked for one row where the other messages in the box ask for two. The sprite that shows it needs the two-row
; template as well (0x80027cf0, not 0x8002799c).
.org 0x8015e914
    ori a3,a3,0x2d
.org 0x8015e958
    addiu a0,a0,0x7cf0
.close
