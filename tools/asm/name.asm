.psx
.open "1425.bin", 0x80141418

; Name entry types two letters to a cell, ten in all. The buffer stays five cells at 800F5C2A, so saves and every
; screen that shows a name are unchanged. The cursor position at 80149E88 now counts letters.
; Every replacement is listed in tools/sites.py; ", 0" fills what is left of the old code with nops.
; 80149C90: the grid, two bytes a key (letter, space). fp+10: the key under the cursor.

SOUND equ 0x80016b84

; Renaming a save: copy its name, then count its letters.
.org 0x80143cf4
.area 0x80143dcc - 0x80143cf4, 0
    lui t0,0x8011
    lh t1,-0x6260(t0)           ; save slot
    li t2,2352
    mult t1,t2
    mflo t2
    lui t3,0x8009
    addu t3,t3,t2
    addiu t3,t3,0x2132
    lui t4,0x800f
    addiu t4,t4,0x5c2a
    li t5,5
rename_copy:
    lhu t6,0(t3)
    addiu t3,t3,2
    sh t6,0(t4)
    addiu t5,t5,-1
    bnez t5,rename_copy
    addiu t4,t4,2
    jal count
    sh zero,0(t4)
    j 0x80143dcc
    nop

; Take one letter off. A cell holding a kanji-font character (a Japanese save) goes as a whole.
backspace:
    lui t0,0x8015
    lw t1,-0x6178(t0)
    lui t5,0x800f
    beqz t1,backspace_done
    addiu t1,t1,-1
    srl t2,t1,1
    sll t2,t2,1
    addu t2,t2,t5               ; the cell
    lbu t3,0x5c2a(t2)
    andi t4,t1,1
    sltiu t3,t3,0x80
    beqz t3,backspace_cell
    nop
    beqz t4,backspace_cell
    li t3,0x20
    addu t5,t5,t1
    sb t3,0x5c2a(t5)
    jr ra
    sw t1,-0x6178(t0)
backspace_cell:
    li t3,0x4081
    sh t3,0x5c2a(t2)
    subu t1,t1,t4
    jr ra
    sw t1,-0x6178(t0)
backspace_done:
    jr ra
    nop
.endarea

; BS key
.org 0x80146028
.area 0x8014607c - 0x80146028, 0
    lui ra,0x8014               ; return to 80146128
    j backspace
    ori ra,ra,0x6128

; Position = letters in the buffer, trailing blanks not counted.
count:
    lui t7,0x800f
    li t1,8
count_cell:
    addu t2,t7,t1
    lhu t3,0x5c2a(t2)
    li t4,0x4081
    beq t3,t4,count_next
    andi t5,t3,0xff
    beqz t3,count_next
    srl t4,t3,8
    sltiu t6,t5,0x80
    beqz t6,count_two
    li t6,0x20
    bne t4,t6,count_two
    nop
    beq t5,t6,count_next
    nop
    j count_store
    addiu t1,t1,1
.endarea

; A letter key
.org 0x8014607c
.area 0x80146128 - 0x8014607c, 0
    lui t0,0x8015
    lw t1,-0x6178(t0)
    nop
    slti t2,t1,10
    beqz t2,full
    nop
    jal SOUND
    li a0,1
    lui t0,0x8015
    lw t3,0x10(fp)
    lw t1,-0x6178(t0)
    sll t3,t3,1
    addu t3,t3,t0
    lhu t4,-0x6370(t3)          ; letter, space
    lui t5,0x800f
    addu t5,t5,t1
    andi t2,t1,1
    bnez t2,second
    addiu t6,t1,1
    j placed
    sh t4,0x5c2a(t5)
second:
    sb t4,0x5c2a(t5)
placed:
    j 0x80146128
    sw t6,-0x6178(t0)
full:
    jal SOUND
    li a0,5
    j 0x80146128
    nop
count_two:
    addiu t1,t1,2
count_store:
    lui t0,0x8015
    jr ra
    sw t1,-0x6178(t0)
count_next:
    bnez t1,count_cell
    addiu t1,t1,-2
    j count_store
    li t1,0
.endarea

; Backspace button
.org 0x801461a0
.area 0x801461ec - 0x801461a0, 0
    jal backspace
    nop
    j 0x801461ec
    nop
.endarea

; END on an empty name: the default name
.org 0x8014624c
.area 0x801462d4 - 0x8014624c, 0
    lui t3,0x8015
    addiu t3,t3,-0x62b8
    lui t4,0x800f
    addiu t4,t4,0x5c2a
    li t5,5
default_copy:
    lhu t6,0(t3)
    addiu t3,t3,2
    sh t6,0(t4)
    addiu t5,t5,-1
    bnez t5,default_copy
    addiu t4,t4,2
    jal count
    nop
    j 0x801462d4
    nop
.endarea

; The underline sits under the letter's half of its cell.
.org 0x80145e80
.area 0x80145ea4 - 0x80145e80
    lui v1,0x8015
    lw v1,-0x6178(v1)
    lui a0,0x8015
    andi a1,v1,1
    subu v1,v1,a1
    addu v1,v1,a0
    lhu a0,-0x61f8(v1)
    sll a1,a1,3
    addu a0,a0,a1
.endarea
.close
