; The English text engine (docs/re/engine.md). tools/engine.py assembles this with tools/asm.py: sections inside the game's
; code replace what stood there; the `resident` section goes to new RAM below the heap.
; Single bytes 0x20-0xDF are proportional: glyph = byte - 0x20, its advance is the second byte of the glyph's first row.
; 0xA0 is the English space (0x20 stays 6 px: the game pads numbers with it).

GAME        = 0x020D4830        ; -> save data, +0x30 the hero's name
ITEMINFO    = 0x0218804C        ; -> item window: +0x34 item help, +0x38 skill help
FONTS       = 0x020ED4CC        ; -> block, +4 the font

; ---- the SDK's copy to video memory by DMA (channel, from, to, bytes): 4 KB (2 lines) at a time, none at line 0 ----
; The ARM7 reads the touch screen by a timer at line 0. DeSmuME stops both CPUs during a DMA: one that began at line 253 and ran past
; line 13 made the timer miss, and it never starts again. The Japanese computers' screens copy 48 KB from line 4 on, after the
; prompt is drawn; English is drawn sooner, so the copy lay on line 0 and no key worked. (The SDK's check for channel 0 made room.)
.org 0x02007E58 0x02007ED0 vram_copy
    push {r4, r5, r6, r7, r8, lr}
    mov r8, r0
    mov r7, r1
    mov r6, r2
    mov r5, r3
    add r4, r8, r8, lsl #1
    mov r0, #0x04000000
    add r4, r0, r4, lsl #2
copy_piece:
    ldr r0, [r4, #0xB8]         ; the channel is busy
    tst r0, #0x80000000
    bne copy_piece
    movs r3, r5
    popeq {r4, r5, r6, r7, r8, pc}
copy_wait:                      ; lines 259 to 262, 0 and 1: a few lines later
    mov r0, #0x04000000
    ldrh r1, [r0, #6]
    sub r1, r1, #2
    cmp r1, #0x100
    bhi copy_wait
    cmp r3, #0x1000
    movhi r3, #0x1000
    sub r5, r5, r3
    mov r0, r8
    mov r1, r7
    mov r2, r6
    add r7, r7, r3
    add r6, r6, r3
    lsr r3, r3, #1
    orr r3, r3, #0x80000000
    bl dma_start
    b copy_piece

dma_start = 0x01FF8244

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
    ldrsh r2, [r6, #8]
    cmp r2, #0
    cmpeq r3, #0xA0             ; so is a lone English one that starts a line: a joined piece brings it. Two or more are an indent
    bne space_fits
    ldrb r3, [r5, #1]
    cmp r3, #0xA0
    cmpne r3, #0x20
    bne space_drop
space_fits:
    sub r3, r7, r2
    cmp r3, r1
    mov r2, r5
    bge draw_char_go
space_drop:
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
; the original never sets the answer of a list (+0x478) in a new window. Hellhole's key slot (d13heru05) waits for that answer without
; opening a list: with -1 left in the memory it waited for good. The reload of the 0 written just before makes the room
.org 0x0207DCA8 0x0207DCB0 win_answer
    str r2, [r4, #0x478]
    strh r2, [r3, #0x40]
; the password hacking shows at Aurora Valley's door (computers 7 and 14) greets the hacker boy by name: HELLO SERGE in the original's
; Latin letters, Surge in our text. Nobody can type it: the keyboard has no blank. "ＳＥ" -> "ＳＵ", twice
.org 0x020ED204 0x020ED208 hello_surge
    .word 0x74827282
.org 0x020ED21C 0x020ED220 hello_surge_2
    .word 0x74827282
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
.org 0x0207D014 0x0207D018 choice_measured
    bl choice_width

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

; ---- a bar's drinks 0x0207CB70: the prices stand in a column. sb the list so far, sl the name just added to it ----
.org 0x0207CBD0 0x0207CBFC drink_pad
    mov r0, sb
    mov r1, sl
    bl pad_name
    b 0x0207CBFC

; ---- new code ----
DRINK_PX = 130                  ; the widest drink's name (tests/test_engine.py)
ARROW = 14                   ; the red arrow stands on the last 10 px of the dialogue's third line
; ---- name keyboard 0x02057A94: kb_* below ----
keyboard   = 0x02057A94
KB_BUTTONS = 0x020D919C         ; 4 bytes a button: drawn?, cell, x, y. From +0x20: voicing marks, small letters
KB_AREAS   = 0x020D9154         ; 8 bytes a button: can be touched?, area

.org 0x020D9144 0x020D9154 kb_pages
    .word kb_upper
    .word kb_lower
    .word 0x020D91FC            ; hiragana
    .word 0x020D92CC            ; katakana

.org 0x02058D38 0x02058D3C kb_vehicle_slots
    mov r1, #15
.org 0x02058D40 0x02058D44 kb_vehicle
    bl kb_open
.org 0x02058DE4 0x02058DE8 kb_person_slots
    mov r1, #10
.org 0x02058DEC 0x02058DF0 kb_person
    bl kb_open

.org 0x02057DBC 0x02057DC0 kb_length        ; length in bytes, not in characters of two
    mov r0, r0
.org 0x02057DC8 0x02057DCC kb_slots_left    ; slots are 8 px apart, not 16
    lsl r0, r0, #3
.org 0x02057DE0 0x02057DE4 kb_name_left
    lsl r0, fp, #3
.org 0x02058124 0x02058128 kb_slot_next
    add r0, r0, #0x8000

.org 0x0205844C 0x02058450 kb_key_voiced
    bl kb_voiced
.org 0x0205846C 0x02058470 kb_key_half_voiced
    bl kb_half_voiced
.org 0x02058488 0x0205848C kb_key_small
    bl kb_small
.org 0x02058494 0x020584B4 kb_key_back
    strb r7, [sl, #0x38]
    strb r8, [sl, #0x3C]
    ldr r0, [sp]
    bl kb_back
    str r0, [sp, #0x14]
    b 0x020584F4
.org 0x020584EC 0x020584F0 kb_key
    bl kb_type
.org 0x0205851C 0x0205852C kb_page_buttons  ; ABC and abc have no marks and no small letters, the kana pages all
    b 0x02058554
    b 0x02058554
    b 0x0205852C
    b 0x0205852C

.org RESIDENT 0 resident
; char_width plus the letter spacing a screen asks for (font +6 against +1; only the keyword screen 0x02057A94 does)
char_advance:
    push {r4, r5, lr}
    mov r4, r0
    mov r5, r1
    bl char_width
    ldrsh r2, [r4, #6]
    ldrb r3, [r4, #1]
    cmp r2, #0x10               ; the name being typed: one slot of 8 px for each byte
    beq advance_slot
    subs r2, r2, r3
    beq advance_end
    ldrb r1, [r5]
    cmp r1, #0x80
    asrlo r2, r2, #1
    add r0, r0, r2
advance_end:
    pop {r4, r5, lr}
    bx lr
advance_slot:
    cmp r0, #12                 ; only two-byte characters are this wide
    movlo r0, #8
    movhs r0, #16
    b advance_end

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
    beq word_one
    ldrb r2, [r5]
    cmp r2, #0x81               ; a two-byte symbol (a note) stays with the word before it
    bne word_end
    mov r0, r4
    mov r1, r5
    bl char_width
    add r6, r6, r0
    add r5, r5, #2
    cmp r6, #224
    blo word_next
    sub r5, r5, #2
word_one:
    mov r0, r4
    mov r1, r5
    bl char_width
    mov r6, r0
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

; the choice box is a left end, 32 px pieces and a right end: at 18 to 20 px over a multiple of 32 (no Japanese text is) a
; line of the map shows between the last two, or the last piece sticks out. sb window, +0x49C its width; r0 memory to free
choice_width:
    ldr r1, [sb, #0x49C]
    and r2, r1, #31
    sub r3, r2, #18
    cmp r3, #2
    rsbls r2, r2, #21
    addls r1, r1, r2
    str r1, [sb, #0x49C]
    b mem_free
mem_free = 0x02031994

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

; ---- name keyboard 0x02057A94(name, slots, ..). Pages ABC, abc, Hira, Kata; a slot is one byte, kana take two ----
kb_open:                        ; starts on ABC, which has no voicing marks and no small letters, whatever page was open last
    push {r0, r1}
    ldr r0, =KB_BUTTONS
    mov r1, #0
    strb r1, [r0, #0x20]
    strb r1, [r0, #0x24]
    strb r1, [r0, #0x28]
    strb r1, [r0, #0x2C]
    strb r1, [r0, #0x30]
    strb r1, [r0, #0x34]
    ldr r0, =KB_AREAS
    str r1, [r0, #0x28]
    str r1, [r0, #0x30]
    str r1, [r0, #0x38]
    pop {r0, r1}
    b keyboard

; a key: (name, slots, length, key's two bytes) -> new length. What has no room replaces the end of the name
kb_type:
    push {r4, r5, r6, r7, r8, lr}
    mov r4, r0
    mov r5, r1
    mov r6, r2
    ldrb r7, [r3]
    ldrb r0, [r3, #1]
    orr r7, r0, r7, lsl #8
    ldr r0, =kb_single
kb_map:                         ; first code, last code, single byte of the first
    ldrh r1, [r0], #2
    cmp r1, #0
    moveq r8, #2
    beq kb_fit
    ldrh r2, [r0], #2
    ldrh r3, [r0], #2
    cmp r7, r1
    cmphs r2, r7
    blo kb_map
    sub r7, r7, r1
    add r7, r7, r3
    mov r8, #1
kb_fit:
    add r0, r6, r8
    cmp r0, r5
    bhi kb_drop
    add r1, r4, r6
    cmp r8, #2
    lsreq r0, r7, #8
    strbeq r0, [r1], #1
    strb r7, [r1], #1
    mov r0, #0
    strb r0, [r1]
    mov r0, r4
    bl kb_width
    cmp r5, #10
    movls r1, #62               ; what textfit.py counts for a person's name and a vehicle's
    movhi r1, #84
    cmp r0, r1
    addls r0, r6, r8
    bls kb_type_end
    mov r0, #0
    strb r0, [r4, r6]
kb_drop:
    mov r0, r4
    bl kb_back
    mov r6, r0
    b kb_fit
kb_type_end:
    pop {r4, r5, r6, r7, r8, lr}
    bx lr

kb_width:                       ; px of the name as the game draws it
    push {r4, r5, r6, lr}
    mov r4, r0
    mov r5, #0
    ldr r6, =FONTS
    ldr r6, [r6]
    ldr r6, [r6, #4]
kb_width_next:
    ldrb r0, [r4]
    cmp r0, #0
    beq kb_width_end
    mov r0, r6
    mov r1, r4
    bl char_width
    add r5, r5, r0
    ldrb r0, [r4], #1
    cmp r0, #0x81
    blo kb_width_next
    cmp r0, #0xA0
    addlo r4, r4, #1
    blo kb_width_next
    cmp r0, #0xE0
    addhs r4, r4, #1
    b kb_width_next
kb_width_end:
    mov r0, r5
    pop {r4, r5, r6, lr}
    bx lr

pad_name:                       ; (text, its last name): blanks after it, up to DRINK_PX from where the name starts
    push {r4, lr}
    mov r4, r0
    mov r0, r1
    bl kb_width
    rsb r2, r0, #DRINK_PX
pad_end:
    ldrb r3, [r4]
    cmp r3, #0
    addne r4, r4, #1
    bne pad_end
pad_next:
    cmp r2, #3
    movge r1, #0xA0             ; 3 px
    movlt r1, #0x7F             ; 1 px
    subge r2, r2, #3
    sublt r2, r2, #1
    cmp r2, #0
    strbge r1, [r4], #1
    bgt pad_next
    mov r1, #0
    strb r1, [r4]
    pop {r4, lr}
    bx lr

kb_last:                        ; (name) -> where the last character starts, r1 its bytes (0: no name)
    mov r2, r0
    mov r0, #0
    mov r1, #0
kb_last_next:
    add ip, r0, r1
    ldrb r3, [r2, ip]
    cmp r3, #0
    bxeq lr
    mov r0, ip
    mov r1, #1
    cmp r3, #0x81
    blo kb_last_next
    cmp r3, #0xA0
    movlo r1, #2
    blo kb_last_next
    cmp r3, #0xE0
    movhs r1, #2
    b kb_last_next

kb_back:                        ; (name) -> length without the last character
    push {r4, lr}
    mov r4, r0
    bl kb_last
    mov r1, #0
    strb r1, [r4, r0]
    pop {r4, lr}
    bx lr

; the marks and the small letters work on the last kana: the game's own functions, given that one alone
kb_voiced:
    ldr r3, =0x02057748
    b kb_mark
kb_half_voiced:
    ldr r3, =0x020575A4
    b kb_mark
kb_small:
    ldr r3, =0x020572B4
kb_mark:
    push {r4, r5, r6, lr}
    mov r4, r0
    mov r5, r3
    bl kb_last
    add r6, r0, r1
    cmp r1, #2
    bne kb_mark_end
    add r0, r4, r0
    mov r1, #1
    mov r2, #1
    mov lr, pc
    bx r5
kb_mark_end:
    mov r0, r6
    pop {r4, r5, r6, lr}
    bx lr
.pool
kb_upper:
    .sjis ０１２３４５６７８９ＡＢＣＤＥＦＧＨＩＪＫＬＭＮＯＰＱＲＳＴＵＶＷＸＹＺ．，！？’－＆＠＊☆＃＋＝＿
    .align
kb_lower:
    .sjis ０１２３４５６７８９ａｂｃｄｅｆｇｈｉｊｋｌｍｎｏｐｑｒｓｔｕｖｗｘｙｚ．，！？’－＆＠＊☆＃＋＝＿
    .align
kb_single:                      ; keys that type a single byte
    .word 0x8258824F            ; 0-9
    .word 0x82600030            ; A-Z
    .word 0x00418279
    .word 0x829A8281            ; a-z
    .word 0x81440061            ; .
    .word 0x002E8144
    .word 0x81438143            ; ,
    .word 0x8149002C            ; !
    .word 0x00218149
    .word 0x81488148            ; ?
    .word 0x8166003F            ; '
    .word 0x00278166
    .word 0x817C817C            ; -
    .word 0x8195002D            ; &
    .word 0x00268195
    .word 0x81978197            ; @
    .word 0x81960040            ; *
    .word 0x002A8196
    .word 0x81948194            ; #
    .word 0x817B0023            ; +
    .word 0x002B817B
    .word 0x81818181            ; =
    .word 0x8151003D            ; the _ key is the space
    .word 0x00A08151
    .word 0x81408140            ; so are the empty keys of the kana pages
    .word 0x000000A0
resident_end:
