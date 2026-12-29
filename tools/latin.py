"""Two 8px letters per Krom cell. Original 6-bit designs in ASCII order, space through ~."""
SHAPES = """
00000000000000 0c0c0c0c0c000c 12121200000000 12123f123f1212
0c1f301e033e0c 3132060c181326 1c221c1926231d 0c0c1800000000
060c1818180c06 180c0606060c18 000c331e330c00 000c0c3f0c0c00
00000000000c18 0000003f000000 00000000000c0c 0103060c183020
1e3333373b331e 0c1c0c0c0c0c1e 1e3303060c183f 3e03031e03033e
060e16363f0606 3f30303e03033e 0e18303e33331e 3f0303060c1818
1e33331e33331e 1e33331f03061c 000c0c000c0c00 000c0c00000c18
03060c180c0603 00003f003f0000 30180c060c1830 1e3303060c000c
1e212d2b2f201e 0c1e33333f3333 3e33333e33333e 1e33303030331e
3c36333333363c 3f30303e30303f 3f30303e303030 1e33303733331f
3333333f333333 1e0c0c0c0c0c1e 0f03030303331e 3336363c363633
3030303030303f 21333f2d212121 23333b2f272323 1e33333333331e
3e33333e303030 1e33333337361d 3e33333e363333 1f30301e03033e
3f0c0c0c0c0c0c 3333333333331e 33333333331e0c 2121212d3f3321
33331e0c1e3333 3333331e0c0c0c 3f03060c18303f 1e18181818181e
2030180c060301 1e06060606061e 0c1e3300000000 0000000000003f
180c0600000000 00001e031f331f 30303e3333333e 00001f3030301f
03031f3333331f 00001e333f301e 0e18183e181818 001f33331f033e
30303e33333333 0c001c0c0c0c1e 06000e0606063c 303033363c3633
1c0c0c0c0c0c1e 0000322d2d2d2d 00003e33333333 00001e3333331e
003e33333e3030 001f33331f0303 0000373b303030 00001f301e033e
18183e18181b0e 0000333333331f 00003333331e0c 000021212d3f12
0000331e0c1e33 003333331f033e 00003f060c183f 060c0c180c0c06
0c0c0c0c0c0c0c 180c0c060c0c18 00001926000000
"""


def font():
    shapes = SHAPES.split()
    assert len(shapes) == 95
    out = bytearray()
    for code, shape in enumerate(shapes + [shapes[5]], 32):
        rows = bytes.fromhex(shape)
        assert len(rows) == 7 and max(rows) < 64
        assert any(rows) or code == 32
        # One blank column each side, including clearance for the game's edge.
        if chr(code) in "gpqy":
            stretch = "000112234456"
        elif chr(code) == "j":
            stretch = "001223334456"
        elif chr(code) in ",;":  # the tail hangs below the line, or it reads as a period
            stretch = "001123445556"
        else:
            stretch = "0012234456"
        out.extend((rows[int(i)] << 1 for i in stretch))
        out.extend(bytes(12 - len(stretch)))
    return bytes(out)


def pair(text):
    """Use slot 7f for literal % so printf never parses marker or script text."""
    if not text.isascii() or not text.isprintable():
        raise ValueError(text)
    return text.ljust(len(text) + len(text) % 2).translate({37: 127}).encode("ascii")
