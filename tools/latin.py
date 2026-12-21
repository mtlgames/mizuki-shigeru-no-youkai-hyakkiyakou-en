"""Hand-drawn Latin bitmap, text codes and pixel metrics shared by the SNES build and fit checks."""

# Five-bit scanlines, in pairs of hex digits. Baseline is row 6, optional descenders on 7-8.
GLYPHS = r"""
! 04040404040004
" 0a0a0a00000000
# 0a0a1f0a1f0a0a
$ 040f141c051e04
% 19190204081313
& 0c12140c15120d
' 04040400000000
( 02040808080402
) 08040202020408
* 0004150e150400
+ 0004041f040400
, 0000000000060408
- 0000001e000000
. 00000000000c0c
/ 01010204081010
0 0e11131519110e
1 040c040404040e
2 0e11010204081f
3 1e01010e01011e
4 02060a121f0202
5 1f10101e01011e
6 0608101e11110e
7 1f010204080808
8 0e11110e11110e
9 0e11110f01020c
: 000c0c000c0c00
; 000c0c000c0408
< 00020408040200
= 00001f001f0000
> 00080402040800
? 0e110102040004
@ 0e11171517100f
A 0e1111111f1111
B 1e11111e11111e
C 0e11101010110e
D 1e11111111111e
E 1f10101e10101f
F 1f10101e101010
G 0e11101711110f
H 1111111f111111
I 0e04040404040e
J 0702020212120c
K 11121418141211
L 1010101010101f
M 111b1515111111
N 11191515131111
O 0e11111111110e
P 1e11111e101010
Q 0e11111115120d
R 1e11111e141211
S 0f10100e01011e
T 1f040404040404
U 1111111111110e
V 111111110a0a04
W 1111111515150a
X 11110a040a1111
Y 11110a04040404
Z 1f01020408101f
[ 0e08080808080e
\ 10100804020101
] 0e02020202020e
^ 040a1100000000
_ 0000000000001f
grave 08040200000000
a 00000e010f110f
b 10101e1111111e
c 00000e1010100e
d 01010f1111110f
e 00000e111f100e
f 0608081c080808
g 00000f1111110f010e
h 10101e11111111
i 04000c0404040e
j 02000602020202120c
k 10101214181412
l 0c04040404040e
m 00001a15151515
n 00001e11111111
o 00000e1111110e
p 00001e1111111e1010
q 00000f1111110f0101
r 00001618101010
s 00000e100c021c
t 08081c08080806
u 0000111111110f
v 00001111110a04
w 0000111115150a
x 0000110a040a11
y 0000111111110f010e
z 00001f0204081f
{ 02040408040402
| 04040404040404
} 08040402040408
~ 00000815020000
"""

# Keep the game's number formatter, blank, capitals and inline icons binary-compatible.
CODES = {chr(i): i for i in range(33, 127)}
CODES.update({str(i): 0xC0 + i for i in range(10)})
CODES.update({chr(65+i): 0xCA + i for i in range(26)})
CODES[" "] = 0
WIDTH = bytearray([6] * 256)
WIDTH[0] = 4
BITMAP = {}
for row in GLYPHS.strip().splitlines():
    char, hexrows = row.split()
    code = CODES[chr(96) if char == "grave" else char]
    pixels = bytes.fromhex(hexrows)
    span = max(pixels).bit_length()
    left = min((v & -v).bit_length()-1 for v in pixels if v)
    WIDTH[code] = max(3, span - left + 1) if not char.isdigit() else 6
    # 10px caps, 7px x-height, two pixels below the baseline.
    BITMAP[code] = bytes(pixels[i] << (8-span) for i in (0, 1, 1, 2, 3, 3, 4, 5, 5, 6, 7, 8)
                         if i < len(pixels))
BITMAP[0xBE] = bytes.fromhex("3c7e425a6642665a427e3c")
BITMAP[0xBF] = bytes.fromhex("183c24427e5a7e667e423c")
WIDTH[0xBE:0xC0] = b"\x08\x08"
# Engine writes raw 0xBD ('－') directly to WRAM for empty save slots ("---- --") and max-level dashes ("-----").
BITMAP[0xBD] = BITMAP[CODES["-"]]
WIDTH[0xBD] = WIDTH[CODES["-"]]
for n in range(1, 17):
    WIDTH[0x7F+n] = n  # exact bearing for cursor grids and numeric columns


def encode(text):
    return bytes(CODES[c] for c in text)


def width(text):
    return sum(WIDTH[c] for c in encode(text))


def install(rom):
    # One bank per shift so both printers can use the same 16x16 tile offsets as the original.
    for shift in range(8):
        data = bytearray(256*64)
        for code, glyph in BITMAP.items():
            for y, row in enumerate(glyph, 2):
                pos = code*64 + (y//8)*32 + (y%8)*2
                data[pos] = row >> shift
                data[pos+16] = (row << (8-shift)) & 255
        start = 0x1A0000 + shift*0x8000
        rom[start:start+len(data)] = data
    rom[0x1E0000:0x1E0100] = WIDTH
