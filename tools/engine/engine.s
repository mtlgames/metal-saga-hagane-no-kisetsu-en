; The English text engine (docs/re/engine.md). tools/engine.py assembles this with tools/asm.py: sections inside the game's
; code replace what stood there; the `resident` section goes to new RAM below the heap.
; Single bytes 0x20-0xDF are proportional: glyph = byte - 0x20, its advance is the second byte of the glyph's first row.
; 0xA0 is the English space (0x20 stays 6 px: the game pads numbers with it).

GAME        = 0x020D4830        ; -> save data, +0x30 the hero's name
ITEMINFO    = 0x0218804C        ; -> item window: +0x34 item help, +0x38 skill help
FONTS       = 0x020ED4CC        ; -> block, +4 the font

; ---- glyph blit 0x02030498(font, dst, text, rows, [stride]): find the glyph and its width ----
.org 0x020304A4 0x02030558 blit_head
    mov sb, r1
    str r3, [sp]
    ldrb r3, [r2]
    cmp r3, #0xFD
    beq blit_double
    cmp r3, #0xFE               ; 0xFE is `$`
    moveq r3, #0x24
    cmp r3, #0x80
    blo blit_single
    cmp r3, #0xA0
    blo blit_double
    cmp r3, #0xE0
    bhs blit_double
blit_single:
    subs r3, r3, #0x20
    movlt r3, #0
    ldr r1, [sl, #0x10]
    add r3, r3, r3, lsl #1
    add r7, r1, r3, lsl #3
    ldrb r8, [r7, #1]
    ldrb r0, [sl, #2]
    b blit_draw

blit_double = 0x020305A0
blit_draw   = 0x020306C8

; ---- advance of the character at text: 0x020307CC(font, text) ----
.org 0x020307CC 0x02030850 char_width_section
char_width:
    ldrb r2, [r1]
    cmp r2, #0xFE
    moveq r2, #0x24
    cmp r2, #0xFD
    ldrbeq r0, [r0, #1]
    lsleq r0, r0, #1
    bxeq lr
    cmp r2, #0x20
    movlt r0, #0
    bxlt lr
    cmp r2, #0x80
    blo width_single
    cmp r2, #0xA0
    blo width_double
    cmp r2, #0xE0
    blo width_single
width_double:
    ldrb r0, [r0, #1]
    bx lr
width_single:
    sub r2, r2, #0x20
    ldr r3, [r0, #0x10]
    add r2, r2, r2, lsl #1
    add r3, r3, r2, lsl #3
    ldrb r0, [r3, #1]
    bx lr

; ---- draw one character: 0x02030850(font, canvas, text) -> next text. r5 text, r6 canvas on entry here ----
.org 0x0203085C 0x02030908 draw_char_head
    mov r6, r1
    mov r7, r0
    mov r1, r5
    bl char_advance
    mov r4, r0                  ; advance
    mov r0, r7
    mov r1, r5
    bl char_width
    mov r1, r0                  ; room it needs
    mov r0, r7
    mov r2, r5
    ldrb r3, [r5]
    cmp r3, #0xA0
    cmpne r3, #0x20
    beq draw_space
    cmp r3, #0x81
    blo draw_char_go
    cmp r3, #0xA0
    addlo r5, r5, #1
    blo draw_char_go
    cmp r3, #0xE0
    blo draw_char_go
    cmp r3, #0xFD
    addls r5, r5, #1
    b draw_char_go
draw_space:                     ; a space that doesn't fit is dropped: it would start the next line
    ldrsh r7, [r6, #4]
    ldrsh r3, [r6, #8]
    sub r3, r7, r3
    cmp r3, r1
    bge draw_char_go
    add r0, r5, #1
    add sp, sp, #4
    pop {r4, r5, r6, r7, lr}
    bx lr

draw_char    = 0x02030850
draw_char_go = 0x02030908

; ---- centred and right-aligned lines: 0x02030BFC. r2 text, r5 0, r6 x, r7 align (0-2), r8 canvas, sb font ----
.org 0x02030C38 0x02030CE8 align_line
    cmp r7, #2
    bhi align_done
    push {r2, sl, fp, lr}
    mov sl, r2
    mov fp, #0
align_next:
    ldrb r0, [sl]
    cmp r0, #0
    cmpne r0, #0xA
    beq align_sum
    cmp r0, #0x24
    bne align_char
    ldrb r0, [sl, #1]!
    cmp r0, #0x63               ; $c<x>: colour
    addeq sl, sl, #2
    beq align_next
    cmp r0, #0x72               ; $r: end
    beq align_sum
align_char:
    mov r0, sb
    mov r1, sl
    bl char_advance
    add fp, fp, r0
    ldrb r0, [sl], #1
    cmp r0, #0x81
    blo align_next
    cmp r0, #0xA0
    addlo sl, sl, #1
    blo align_next
    cmp r0, #0xE0
    blo align_next
    cmp r0, #0xFD
    addls sl, sl, #1
    b align_next
align_sum:
    mov r0, fp
    pop {r2, sl, fp, lr}
    cmp r7, #1
    lsreq r0, r0, #1
    sub r0, r6, r0
    strh r0, [r8, #8]
    b align_done

align_done = 0x02030CE8

; ---- dialogue window: a buffer of 0x1000 bytes at the struct's new end. The old buffer (+0x28, 0x400 bytes) holds our own
; fields: UNREAD = rows the text may still scroll before a line the player hasn't been asked to read leaves the window, plus
; 1 (0: nothing drawn since the last stop); LIMIT = where expanded text must end ----
WINBUF  = 0x590
BUFSIZE = 0x1000
UNREAD  = 0x28
LIMIT   = 0x2C
.org 0x0207AE60 0x0207AE64 win1
    add r0, r4, #WINBUF
.org 0x0207AE74 0x0207AE78 win2
    strb r0, [r4, #WINBUF]
.org 0x0207D504 0x0207D508 win3
    add r0, r5, #WINBUF
.org 0x0207D518 0x0207D51C win4
    strb r0, [r5, #WINBUF]
.org 0x0207DC10 0x0207DC14 win5
    add r0, r4, #WINBUF
.org 0x0207DC18 0x0207DC1C win_text
    str r0, [r4, #0x20]
.org 0x0207DC20 0x0207DC28 win6
    str r2, [r4, #UNREAD]
    strb r2, [r4, #WINBUF]
.org 0x0207DD94 0x0207DD98 win_size
    .word WINBUF + BUFSIZE
.org 0x0207CDE8 0x0207CDEC choice_buffer
    mov r0, #BUFSIZE
; the expander stops at the window's LIMIT, not after 0x400 bytes read. r7 where to write, r8 window
.org 0x0207B2B0 0x0207B2B4 expand_room
    ldr r0, [r8, #LIMIT]
.org 0x0207B2B8 0x0207B2BC expand_left
    sub r2, r7, r0
.org 0x0207B2C8 0x0207B2CC expand_limit
    cmp r2, #1
.org 0x0207AE80 0x0207AE84 append_call
    bl append_text
.org 0x0207CE04 0x0207CE08 choice_call
    bl choice_text

; ---- dialogue typewriter 0x0207D218: break lines between words, two letters a frame ----
.org 0x0207D2D8 0x0207D2DC type_wrap
    bl word_width
.org 0x0207D410 0x0207D414 type_wrap_fast
    bl word_width
.org 0x0207D440 0x0207D458 type_step
    mov r0, r5
    bl type_letters
    b type_shown
type_shown = 0x0207D458
type_out   = 0x0207D524
type_char  = 0x0207D3C8
; `$k` and a cleared window: nothing unread
.org 0x0207D2C4 0x0207D2D0 type_key
    beq key_stop
    nop
    nop
.org 0x0207D6EC 0x0207D6F4 type_clear
    strh r2, [r0, #0x48]
    str r2, [r4, #UNREAD]
; before a character is drawn: scroll one row, or wait for a touch when that would take an unread line away
.org 0x0207D35C 0x0207D364 type_page
    bl page_check
    bge type_char

; ---- battle log 0x0209F52C: cut long lines between words, by pixels. sl text, r5 line buffer, r6 slot ----
.org 0x0209F57C 0x0209F610 log_line
    mov r0, sl
    bl log_split
    cmp r0, #0
    beq log_last
    mov r8, r0
    mov r2, #0
log_copy:
    ldrb r1, [sl, r2]
    strb r1, [r5, r2]
    add r2, r2, #1
    cmp r2, r8
    blo log_copy
    strb r4, [r5, r8]
    mov r0, r6
    mov r1, r5
    bl strcpy
    add sl, sl, r8
    ldrb r1, [sl]
    cmp r1, #0xA0
    cmpne r1, #0x20
    addeq sl, sl, #1
    b log_slot
log_last = 0x0209F610
log_slot = 0x0209F640
strcpy   = 0x020123C8

; ---- a part's protection and damage words (0x02096A88), copied byte by byte there: any length. r2 text, r4 where to ----
.org 0x02096B8C 0x02096BC4 protect_both
    mov r1, r2
    mov r0, r4
    bl strcpy
    pop {r4, r5, r6, r7, r8, lr}
    bx lr
.org 0x02096BD0 0x02096C08 protect_first
    mov r1, r2
    mov r0, r4
    bl strcpy
    pop {r4, r5, r6, r7, r8, lr}
    bx lr
.org 0x02096C20 0x02096C40 protect_second
    mov r1, r2
    mov r0, r4
    bl strcpy
    pop {r4, r5, r6, r7, r8, lr}
    bx lr
.org 0x02096CD4 0x02096D04 damage_none
    mov r1, r2
    mov r0, r4
    bl strcpy
    pop {r4, r5, r6, r7, r8, lr}
    bx lr
.org 0x02096D08 0x02096D38 damage_light
    mov r1, r2
    mov r0, r4
    bl strcpy
    pop {r4, r5, r6, r7, r8, lr}
    bx lr
.org 0x02096D3C 0x02096D6C damage_medium
    mov r1, r2
    mov r0, r4
    bl strcpy
    pop {r4, r5, r6, r7, r8, lr}
    bx lr
.org 0x02096D70 0x02096DA0 damage_heavy
    mov r1, r2
    mov r0, r4
    bl strcpy
    pop {r4, r5, r6, r7, r8, lr}
    bx lr

; ---- item and skill help 0x020B55E0: records of any length ----
.org 0x020B56C4 0x020B5794 help_find
    ldr r0, [sp, #0x14]
    bl help_text
    b help_show
help_ptr:
    .word help_buffer
help_show = 0x020B5794
.org 0x020B57F4 0x020B57F8 help_draw
    ldr r2, help_ptr
.org 0x020B57C8 0x020B57CC help_rows     ; the box starts at row 148: with 192 rows a fourth line overwrote the memory after it
    mov r4, #44

; ---- new code ----
ARROW = 10                      ; the red arrow stands on the last 10 px of the dialogue's third line
.org RESIDENT 0 resident
; char_width plus the letter spacing a screen asks for (font +6 against +1; only the keyword screen 0x02057A94 does)
char_advance:
    push {r4, r5, lr}
    mov r4, r0
    mov r5, r1
    bl char_width
    ldrsh r2, [r4, #6]
    ldrb r3, [r4, #1]
    subs r2, r2, r3
    beq advance_end
    ldrb r1, [r5]
    cmp r1, #0x80
    asrlo r2, r2, #1
    add r0, r0, r2
advance_end:
    pop {r4, r5, lr}
    bx lr

; width of the word at text, 0 for a space: what must fit on the line. Japanese breaks after any character.
word_width:
    push {r4, r5, r6, lr}
    mov r4, r0
    mov r5, r1
    mov r6, #0
    ldrb r2, [r1]
    cmp r2, #0xA0
    cmpne r2, #0x20
    beq word_end
word_next:
    ldrb r2, [r5]
    cmp r2, #0x20
    bls word_end
    cmp r2, #0x81
    blo word_add
    cmp r2, #0xA0
    bls word_wide
    cmp r2, #0xE0
    blo word_add
    cmp r2, #0xFE
    bne word_wide
word_add:
    mov r0, r4
    mov r1, r5
    bl char_width
    add r6, r6, r0
    add r5, r5, #1
    cmp r6, #224                ; longer than a line: break it anywhere
    blo word_next
    sub r5, r5, #1
    mov r6, #0
word_wide:
    cmp r6, #0
    bne word_end
    mov r0, r4
    mov r1, r5
    bl char_width
    mov r6, r0
    b word_out
word_end:
    cmp r6, #0
    addne r6, r6, #ARROW        ; stay clear of the page arrow
word_out:
    mov r0, r6
    pop {r4, r5, r6, lr}
    bx lr

; r0 height of the window, r1 height the text needs, r5 window, r6 window + 0x400 -> flags: ge draw, lt scroll one row
page_check:
    ldr r2, [r5, #UNREAD]
    cmp r2, #0
    bne page_known
    ldrsh r3, [r6, #0x30]       ; the first unread line: it may move from here to the top
    sub r2, r1, r3
    add r2, r2, #1
    str r2, [r5, #UNREAD]
page_known:
    cmp r0, r1
    bxge lr
    subs r2, r2, #1
    str r2, [r5, #UNREAD]
    beq page_stop
    cmp r0, r1
    bx lr
page_stop:                      ; put a `$k` before the character
    ldr r3, [r5, #0x20]
    sub r3, r3, #1
    str r3, [r5, #0x20]
    mov r2, #2
    strb r2, [r3]
key_stop:
    mov r0, #0
    str r0, [r5, #UNREAD]
    mov r0, #3
    strb r0, [r5, #2]
    ldr r0, =type_out
    bx r0

; 0x0207AE90(window, end, text) for text that joins what the window still holds: first drop what is typed already
append_text:
    push {r4, r5, r6, lr}
    mov r4, r0
    add r3, r4, #WINBUF
    ldr r5, [r4, #0x20]
    cmp r5, r3                  ; one byte before it when the window stopped at the first character (page_stop)
    bls append_room
    mov r6, r3
append_move:
    cmp r5, r1
    bhs append_moved
    ldrb ip, [r5], #1
    strb ip, [r6], #1
    b append_move
append_moved:
    str r3, [r4, #0x20]
    mov r1, r6
append_room:
    add r3, r3, #BUFSIZE - 0x80 ; one variable may still follow
    str r3, [r4, #LIMIT]
    mov r0, r4
    pop {r4, r5, r6, lr}
    b expand_string
expand_string = 0x0207AE90
choice_text:
    add r3, r1, #BUFSIZE - 0x80
    str r3, [r0, #LIMIT]
    b expand_string

type_letters:                   ; (window)
    push {r4, r5, r6, lr}
    mov r4, r0
    add r5, r4, #0x400
    add r5, r5, #0x28
    mov r6, #2
type_again:
    mov r0, r5
    add r1, r4, #0x440
    ldr r2, [r4, #0x20]
    bl draw_char
    str r0, [r4, #0x20]
    subs r6, r6, #1
    beq type_end
    mov r1, r0
    ldr r2, [r4, #0x24]
    cmp r1, r2
    beq type_end
    ldrb r0, [r1]
    cmp r0, #0x20               ; a break or a stop
    blo type_end
    cmp r0, #0x81
    blo type_fits
    cmp r0, #0xA0
    blo type_end
    cmp r0, #0xE0
    bhs type_end
type_fits:
    mov r0, r5
    bl word_width
    add r1, r4, #0x400
    ldrsh r2, [r1, #0x48]
    ldrsh r3, [r1, #0x44]
    add r0, r0, r2
    cmp r0, r3
    ble type_again
type_end:
    pop {r4, r5, r6, lr}
    bx lr

LOG_WIDTH = 244
LOG_BYTES = 78                  ; a slot holds 0x50 with the NUL
log_split:                      ; (text) -> bytes that go on this line, 0 when all of it fits
    push {r4, r5, r6, r7, r8, lr}
    ldr r1, =FONTS
    ldr r1, [r1]
    ldr r7, [r1, #4]
    mov r4, r0                  ; start
    mov r5, r0                  ; now
    mov r6, #0                  ; pixels
    mov r8, #0                  ; last place to break
split_next:
    ldrb r2, [r5]
    cmp r2, #0
    beq split_fits
    cmp r2, #0xA0
    cmpne r2, #0x20
    subeq r8, r5, r4
    mov r0, r7
    mov r1, r5
    bl char_width
    add r6, r6, r0
    ldrb r2, [r5]
    mov r3, #1
    cmp r2, #0x81
    blo split_check
    cmp r2, #0xA0
    blo split_wide
    cmp r2, #0xE0
    blo split_check
    cmp r2, #0xFD
    bhi split_check
split_wide:
    sub r8, r5, r4
    mov r3, #2
split_check:
    cmp r6, #LOG_WIDTH
    bhi split_here
    add r5, r5, r3
    sub r0, r5, r4
    cmp r0, #LOG_BYTES
    bls split_next
split_here:
    cmp r8, #0
    subeq r8, r5, r4
    mov r0, r8
    b split_end
split_fits:
    mov r0, #0
split_end:
    pop {r4, r5, r6, r7, r8, lr}
    bx lr

help_text:                      ; (item number, or 0x4000 + skill number): text with $p filled in -> help_buffer
    push {r4, lr}
    ldr r1, =ITEMINFO
    ldr r1, [r1]
    cmp r0, #0x4000
    ldrge r1, [r1, #0x38]
    subge r0, r0, #0x4000
    ldrlt r1, [r1, #0x34]
    ldr r2, [r1, r0, lsl #2]    ; the build stores offsets, then the strings
    add r1, r1, r2
    ldr r4, =help_buffer
help_next:
    ldrb r2, [r1], #1
    cmp r2, #0
    beq help_end
    cmp r2, #0x24
    ldrbeq r3, [r1]
    cmpeq r3, #0x70
    beq help_name
    strb r2, [r4], #1
    b help_next
help_name:
    add r1, r1, #1
    ldr r3, =GAME
    ldr r3, [r3]
    add r3, r3, #0x30
help_name_next:
    ldrb r2, [r3], #1
    cmp r2, #0
    beq help_next
    strb r2, [r4], #1
    b help_name_next
help_end:
    strb r2, [r4]
    pop {r4, lr}
    bx lr
.pool
help_buffer:
    .space 0x200
resident_end:
