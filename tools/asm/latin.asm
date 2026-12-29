.psx
.open "SLPS_013.55", 0x8000f800

; Replace libkanji's raw font lookup and its private index converter.
; Both renderers consume 15 big-endian rows immediately after the call.
.org 0x80052ce0
.area 0x5d8
lookup:
    andi t0,a0,0xffff
    srl t1,t0,8
    andi t2,t0,255
    addiu t1,t1,-32
    sltiu t3,t1,96
    beqz t3,bios
    addiu t2,t2,-32
    sltiu t3,t2,96
    beqz t3,bios
    sll t3,t1,1
    addu t1,t1,t3
    sll t3,t2,1
    addu t2,t2,t3
    sll t1,t1,2
    sll t2,t2,2
    la t0,letters
    addu t1,t1,t0
    addu t2,t2,t0
    la v0,cell
    addiu t0,v0,2
    addiu t3,v0,26
row:
    lbu t4,0(t1)
    lbu t5,0(t2)
    addiu t1,t1,1
    sb t4,0(t0)
    sb t5,1(t0)
    addiu t0,t0,2
    bne t0,t3,row
    addiu t2,t2,1
    jr ra
    nop
bios:
    addiu t2,zero,0xb0
    jr t2
    addiu t1,zero,0x51
cell:
    .fill 32,0
letters:
    .incbin "latin.bin"
.endarea

; The stage's message window and the memory-card box thicken every glyph by a pixel to the right. The letters have
; two-pixel stems already, and their gaps (m, w) would close: leave glyphs as they are.
.org 0x800195d0
    jr ra
    nop

; The EXE typewriter and standalone cell printer enter here.
.org 0x80055120
    j lookup
    nop
.close
