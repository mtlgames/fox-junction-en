; Subtitles and staff credits drawn by the movie player (DATAFILE 1431) into each decoded 16-pixel slice of a 24-bit
; frame, just before LoadImage copies it to the screen. Data layout: tools/movie.py. No load-delay reliance: armips
; does not insert nops, so every lw/lh/lb result is used one instruction later at the earliest.
.psx
.open "1431.bin", 0x80141418

LOADIMAGE equ 0x8004ea78
DECDCTIN  equ 0x800537f4
CLEARIMG  equ 0x8004e9e0
WALL      equ 0x801c8000        ; x 32..287, y 24..215 of the empty wall, 16 slices of 192 rows of 48 bytes
CODE      equ 0x80154000
END       equ 0x8016a0b0

; movie start: s1 holds 4 * movie index (M1, M2, TIM.PAK)
.org 0x80141a28
    jal hook_start

; the next frame's bitstream goes to the MDEC
.org 0x80141dac
    jal hook_decode

; one slice is ready: a0 = its rectangle, a1 = its pixels
.org 0x8014166c
    jal hook_slice

; end of the sector-header reader: v0 = bitstream or 0, header pointer at sp+1c
.org 0x8014187c
    j hook_header
    nop

.org CODE
.area END - CODE

hook_start:
    srl t0,s1,2
    lui t9,hi(state)
    sw t0,lo(movie)(t9)
    j CLEARIMG
    sw zero,lo(frame)(t9)

hook_header:
    beqz v0,header_done
    lw t0,0x1c(sp)
    nop
    beqz t0,header_done
    nop
    lw t1,8(t0)                 ; frame number
    lhu t2,0x12(t0)             ; height
    lui t9,hi(state)
    sw t1,lo(next_frame)(t9)
    sw t2,lo(next_height)(t9)
header_done:
    lw ra,0x24(sp)
    lw s0,0x20(sp)
    jr ra
    addiu sp,sp,0x28

hook_decode:
    lui t9,hi(state)
    lw t0,lo(next_frame)(t9)
    lw t1,lo(next_height)(t9)
    lw t2,lo(movie)(t9)
    sw t0,lo(frame)(t9)
    addiu t3,zero,2
    bne t2,t3,stream_set
    addiu t4,zero,240
    bne t1,t4,stream_set
    nop
    addiu t2,zero,3             ; the credits are TIM.PAK's 240-line half
stream_set:
    j DECDCTIN
    sw t2,lo(stream)(t9)

hook_slice:
    lui t9,hi(state)
    sw ra,lo(save)(t9)
    sw a0,lo(save+4)(t9)
    sw a1,lo(save+8)(t9)
    sw s0,lo(save+12)(t9)
    sw s1,lo(save+16)(t9)
    sw s2,lo(save+20)(t9)
    sw s3,lo(save+24)(t9)
    sw s4,lo(save+28)(t9)
    sw s5,lo(save+32)(t9)
    sw s6,lo(save+36)(t9)
    sw s7,lo(save+40)(t9)
    sw fp,lo(save+44)(t9)
    lhu t0,0(a0)                ; x in VRAM halfwords, 24 a slice
    move s1,a1                  ; s1 = pixels
    li t1,0xaaab
    multu t0,t1
    mflo t0
    srl t0,t0,17                ; x / 3
    sll s0,t0,1                 ; s0 = first pixel column
    sltiu t1,s0,320
    beqz t1,slice_done
    lw t2,lo(stream)(t9)
    lw s2,lo(frame)(t9)         ; s2 = frame
    addiu t3,zero,3
    beq t2,t3,credits
    nop
    sltiu t3,t2,3
    beqz t3,slice_done
    sll t2,t2,2
    ; the cue of this stream showing now
    la t0,data
    lw t1,0(t0)                 ; streams section
    nop
    addu t1,t1,t0
    addu t3,t1,t2
    lw t3,0(t3)
    nop
    addu t1,t1,t3
cue:
    lhu t2,0(t1)
    lhu t3,2(t1)
    ori t4,zero,0xffff
    beq t2,t4,slice_done
    sltu t4,s2,t2
    bnez t4,cue_next
    sltu t4,t3,s2
    bnez t4,cue_next
    nop
    lw a0,4(t1)                 ; item offset
    la a3,subtitle_colours
    addiu a1,zero,32            ; strength
    jal draw
    ori a2,zero,0xffff          ; every column
    j slice_done
    nop
cue_next:
    j cue
    addiu t1,t1,8

credits:
    ; keep the wall while the copies of the empty frame are on (frames 3..12; a frame either side to be sure)
    addiu t0,s2,-4
    sltiu t0,t0,8
    beqz t0,no_capture
    addiu t1,s0,-32
    sltiu t2,t1,256
    beqz t2,no_capture
    nop
    jal wall_at                 ; v0 = this slice's part of the wall buffer
    nop
    addiu t0,s1,24 * 48
    li t1,192 * 48 / 4
capture:
    lw t2,0(t0)
    addiu t0,t0,4
    addiu t1,t1,-1
    sw t2,0(v0)
    bnez t1,capture
    addiu v0,v0,4
no_capture:
    ; the record holding at this frame
    la t0,data
    lw s3,8(t0)
    nop
    addu s3,s3,t0               ; s3 = record
    lhu t1,0(s3)
    nop
    sltu t1,s2,t1
    bnez t1,slice_done
record:
    lhu t1,6(s3)                ; ranges
    nop
    sll t1,t1,2
    addu t2,s3,t1
    lhu t3,8(t2)                ; the next record's frame
    nop
    sltu t3,s2,t3
    bnez t3,found
    nop
    j record
    addiu s3,t2,8
found:
    ; s4 = which of the slice's 16 columns show the wall
    lhu t0,6(s3)
    move s4,zero
    addiu t1,s3,8
range:
    beqz t0,ranges_done
    nop
    lhu t2,0(t1)                ; start
    lhu t3,2(t1)                ; end
    addiu t1,t1,4
    subu t2,t2,s0
    subu t3,t3,s0
    bgez t2,start_in
    nop
    move t2,zero
start_in:
    slti t4,t3,17
    bnez t4,end_in
    nop
    addiu t3,zero,16
end_in:
    slt t4,t2,t3
    beqz t4,range
    addiu t0,t0,-1
    addiu t4,zero,1
    sllv t5,t4,t3
    sllv t6,t4,t2
    subu t5,t5,t6
    j range
    or s4,s4,t5
ranges_done:
    beqz s4,slice_done
    lbu s5,2(s3)                ; s5 = fade of the wall, 0..32
    nop
    bnez s5,restore
    nop
    ; black: clear the columns, all 240 rows
    move t0,zero
clear_column:
    srlv t1,s4,t0
    andi t1,t1,1
    beqz t1,clear_next
    sll t2,t0,1
    addu t2,t2,t0
    addu t2,t2,s1
    addiu t3,zero,240
clear_row:
    sb zero,0(t2)
    sb zero,1(t2)
    sb zero,2(t2)
    addiu t3,t3,-1
    bnez t3,clear_row
    addiu t2,t2,48
clear_next:
    addiu t0,t0,1
    slti t1,t0,16
    bnez t1,clear_column
    nop
    j card_text
    nop

restore:
    addiu t1,s0,-32
    sltiu t2,t1,256
    beqz t2,card_text           ; outside the box the frame's own wall is clean
    nop
    jal wall_at
    nop
    move t8,v0                  ; t8 = wall
    addiu t7,s1,24 * 48         ; t7 = pixels
    ori t0,zero,0xffff
    bne s4,t0,restore_columns
    nop
    ; the whole slice, four bytes at a time, two channels per multiplication
    li t6,192 * 48 / 4
    li t5,0x00ff00ff
restore_word:
    lw t0,0(t8)
    addiu t8,t8,4
    srl t1,t0,8
    and t0,t0,t5
    and t1,t1,t5
    multu t0,s5
    mflo t0
    addiu t6,t6,-1
    srl t0,t0,5
    multu t1,s5
    and t0,t0,t5
    mflo t1
    sll t1,t1,3
    li t2,0xff00ff00
    and t1,t1,t2
    or t0,t0,t1
    sw t0,0(t7)
    bnez t6,restore_word
    addiu t7,t7,4
    j card_text
    nop
restore_columns:
    move t0,zero                ; column
restore_column:
    srlv t1,s4,t0
    andi t1,t1,1
    beqz t1,restore_next
    sll t2,t0,1
    addu t2,t2,t0               ; byte offset of the column
    addu t3,t7,t2
    addu t4,t8,t2
    addiu t5,zero,192 * 3       ; bytes left in this column
    addiu t6,zero,3
restore_byte:
    lbu t1,0(t4)
    addiu t4,t4,1
    multu t1,s5
    mflo t1
    srl t1,t1,5
    sb t1,0(t3)
    addiu t5,t5,-1
    addiu t6,t6,-1
    bnez t6,restore_same
    addiu t3,t3,1
    addiu t6,zero,3
    addiu t3,t3,45
    addiu t4,t4,45
restore_same:
    bnez t5,restore_byte
    nop
restore_next:
    addiu t0,t0,1
    slti t1,t0,16
    bnez t1,restore_column
    nop

card_text:
    lbu a1,3(s3)                ; strength of the text
    lhu t0,4(s3)                ; card
    ori t1,zero,0xffff
    beqz a1,slice_done
    nop
    beq t0,t1,slice_done
    sll t0,t0,2
    la t1,data
    lw t2,4(t1)                 ; card table
    nop
    addu t2,t2,t1
    addu t2,t2,t0
    lw a0,0(t2)
    la a3,credit_colours
    jal draw
    move a2,s4

slice_done:
    lui t9,hi(state)
    lw ra,lo(save)(t9)
    lw a0,lo(save+4)(t9)
    lw a1,lo(save+8)(t9)
    lw s0,lo(save+12)(t9)
    lw s1,lo(save+16)(t9)
    lw s2,lo(save+20)(t9)
    lw s3,lo(save+24)(t9)
    lw s4,lo(save+28)(t9)
    lw s5,lo(save+32)(t9)
    lw s6,lo(save+36)(t9)
    lw s7,lo(save+40)(t9)
    lw fp,lo(save+44)(t9)
    j LOADIMAGE
    nop

; v0 = WALL + (s0 - 32) / 16 * 192 * 48
wall_at:
    addiu v0,s0,-32
    srl v0,v0,4
    li v1,192 * 48
    multu v0,v1
    mflo v0
    li v1,WALL
    jr ra
    addu v0,v0,v1

; draw(a0 = item offset, a1 = strength 0..32, a2 = column mask, a3 = colours); s0 = first column, s1 = pixels.
; Two passes: what surrounds the letters (low two bits), then the letters, so neighbours never cover a letter.
draw:
    la t0,data
    lw t1,12(t0)                ; items
    lw t9,16(t0)                ; glyphs
    addu t1,t1,t0
    addu s6,t1,a0               ; s6 = item
    addu t9,t9,t0               ; t9 = glyph table
    move s7,zero                ; s7 = pass
draw_pass:
    lhu s5,0(s6)                ; glyphs left
    addiu s4,s6,2               ; s4 = placement
    sll v0,s7,3
    addu s3,a3,v0               ; s3 = this pass's colour: r g b 0, four alpha halfwords... see below
    sll v0,s7,2
    addu s3,s3,v0
draw_glyph:
    beqz s5,draw_pass_done
    addiu s5,s5,-1
    lh t0,0(s4)                 ; x
    lh t1,2(s4)                 ; y
    lhu t2,4(s4)                ; glyph
    addiu s4,s4,6
    sll t2,t2,3
    addu t2,t2,t9
    lw t3,0(t2)                 ; pixels offset
    lhu t4,4(t2)                ; width
    lhu t5,6(t2)                ; height
    addu t3,t3,t9               ; t3 = glyph pixels
    ; columns cx in [max(x, s0), min(x + w, s0 + 16))
    addu t6,t0,t4               ; x + w
    addiu t7,s0,16
    slt v0,t7,t6
    beqz v0,right_in
    nop
    move t6,t7
right_in:
    move t7,t0
    slt v0,t7,s0
    beqz v0,left_in
    nop
    move t7,s0
left_in:
    addiu t4,t4,1
    srl t4,t4,1                 ; t4 = bytes a glyph row
    ; t7 = cx, t6 = end, t0 = x, t1 = y, t5 = height
column:
    slt v0,t7,t6
    beqz v0,draw_glyph
    subu v1,t7,s0
    srlv v0,a2,v1
    andi v0,v0,1
    beqz v0,column_next
    subu t8,t7,t0               ; column inside the glyph
    sll v0,v1,1
    addu v0,v0,v1               ; 3 * (cx - s0)
    sll v1,t1,1
    addu v1,v1,t1
    sll v1,v1,4                 ; 48 * y
    addu a0,v0,v1
    addu a0,a0,s1               ; a0 = destination
    srl v0,t8,1
    addu t2,t3,v0               ; t2 = source byte
    andi t8,t8,1
    sll t8,t8,2                 ; shift to the pixel
    sll v0,s7,1
    addu t8,t8,v0               ; shift to this pass's two bits
    move fp,t5                  ; rows left
pixel:
    lbu v0,0(t2)
    addu t2,t2,t4
    srlv v0,v0,t8
    andi v0,v0,3
    beqz v0,pixel_next
    sll v0,v0,1
    addu v0,v0,s3
    lhu v0,4(v0)                ; alpha 0..256
    nop
    multu v0,a1
    mflo v0
    srl s2,v0,5                 ; s2 = alpha
    lbu v0,0(a0)
    lbu v1,0(s3)
    nop
    subu v1,v1,v0
    mult v1,s2
    mflo v1
    sra v1,v1,8
    addu v0,v0,v1
    sb v0,0(a0)
    lbu v0,1(a0)
    lbu v1,1(s3)
    nop
    subu v1,v1,v0
    mult v1,s2
    mflo v1
    sra v1,v1,8
    addu v0,v0,v1
    sb v0,1(a0)
    lbu v0,2(a0)
    lbu v1,2(s3)
    nop
    subu v1,v1,v0
    mult v1,s2
    mflo v1
    sra v1,v1,8
    addu v0,v0,v1
    sb v0,2(a0)
pixel_next:
    addiu fp,fp,-1
    bnez fp,pixel
    addiu a0,a0,48
column_next:
    j column
    addiu t7,t7,1
draw_pass_done:
    addiu s7,s7,1
    slti v0,s7,2
    bnez v0,draw_pass
    nop
    jr ra
    nop

; per pass (surround, letter): r g b 0, then alpha for the values 0..3
.align 4
subtitle_colours:
    .db 0,0,0,0
    .dh 0,85,170,256
    .db 255,255,255,0
    .dh 0,85,170,256
credit_colours:
    .db 214,120,84,0
    .dh 0,68,136,205
    .db 255,246,236,0
    .dh 0,85,170,256

state:
movie:       .dw 0
frame:       .dw 0
stream:      .dw 0
next_frame:  .dw 0
next_height: .dw 0
save:        .fill 48,0

.align 4
data:
    .incbin "movie.dat"
.endarea
.close
