"""sites.py: the code the build replaces, checked against the original before anything is written.

Each site is one replacement with its own entry at `start` (adjacent hooks stay separate): the original bytes must be
the ones it was written against, and no jump or branch that survives the build may land past its first instruction.
Code left behind a shorter replacement is dead for that reason (name.asm zero-fills its tails; the old libkanji code
after latin.asm's table stays)."""
import hashlib
import struct

EXE_RAM, OVERLAY_RAM = 0x8000F800, 0x80141418
CODE_FILES = ("exe", "1424", "1425", "1426", "1429", "1430", "1431", "1432")  # the overlays all load at OVERLAY_RAM
SITES = {  # bank: (start, end, SHA-1 of the original bytes)
    "exe": ((0x80052CE0, 0x800532B8, "7a7365dbf0edd5a7b7377301b38f2f5d394e37e7"),  # latin.asm
            (0x800195D0, 0x800195D8, "aff7a6b5d2ae83342247f84e08ff9560a93d15b9"),
            (0x80055120, 0x80055128, "aa7586e59933adfd055df2358572d1b867856d39")),
    "1425": ((0x80143CF4, 0x80143DCC, "257c0be65a435256fd7ea1e6d59da952423a45a0"),  # name.asm
             (0x80145E80, 0x80145EA4, "7cc3e37d93699939d187740f474eaa2d128de427"),
             (0x80146028, 0x8014607C, "476a8bcf91d339236b3014bb567548182bb880d1"),
             (0x8014607C, 0x80146128, "f2a6848d08624206e1a776017a8100028951c304"),  # entered from 0x80146014
             (0x801461A0, 0x801461EC, "59302f435e36f0a059101bc3e9399b98c4ed5a84"),
             (0x8014624C, 0x801462D4, "c8404d332a4d956cdb35299654eaff50daf9f651")),
    "1429": ((0x80142488, 0x801424B2, "e0f2d6615cca5cb90669f4d0cd93b4be5f1e1b03"),  # battle.asm; the letters: data
             # two sites: a word of picture data at 0x801abcdc reads as a jump to 0x80198120, which keeps its meaning
             (0x801980F8, 0x80198120, "5882be9dbcc38672da7f99bbb25d5af6c2caad22"),
             (0x80198120, 0x8019812C, "057ae460ba8283ab1331c00e6bbeac00b3e4e84e"),
             (0x801986C8, 0x80198704, "38772b2addfce73c46a46505095c3fa376283798"),
             (0x801989E4, 0x80198A18, "81348b8436f416702aea929def668e4475fe0066"),
             (0x8015E914, 0x8015E918, "822a298eeff0a52895ac5519a834ac20faa33b91"),
             (0x8015E958, 0x8015E95C, "c7ed0d44029b4a9f77d6210caeecd1d923cc1ed8")),
    "1431": ((0x80141A28, 0x80141A2C, "277583be3c44a9c105a3c86f71906c5690b0a2f7"),  # movie.asm
             (0x80141DAC, 0x80141DB0, "48f439e9fafb71f0c039ce66259cc6739e91610d"),
             (0x8014166C, 0x80141670, "03f94230061e4a13755c2eaeffe52382f68988a8"),
             (0x8014187C, 0x80141884, "36d316d2ba7a3f62006a189d94ffeb75aea44c04")),
}


def base(bank):
    return EXE_RAM if bank == "exe" else OVERLAY_RAM


def offsets(bank):
    """[(start, end)] of the bank's sites as file offsets."""
    return [(a - base(bank), b - base(bank)) for a, b, _ in SITES.get(bank, ())]


def target(pc, word):
    """Where the MIPS jump or branch at pc goes, or None for any other instruction."""
    op, rs, rt = word >> 26, word >> 21 & 31, word >> 16 & 31
    if op in (2, 3):
        return (pc + 4 & 0xF0000000) | (word & 0x3FFFFFF) << 2
    if op in (4, 5) or op in (6, 7) and not rt or op == 1 and rt in (0, 1, 16, 17) or op in (16, 17, 18) and rs == 8:
        return pc + 4 + (((word & 0xFFFF) ^ 0x8000) - 0x8000) * 4


def check(original):
    """Problems with the sites; original(bank) gives a program file as it is on the disc."""
    problems = []
    for bank, sites in SITES.items():
        data = original(bank)
        for start, end, digest in sites:
            if hashlib.sha1(data[start - base(bank):end - base(bank)]).hexdigest() != digest:
                problems.append(f"{bank} {start:#x}: not the original instructions")
        # the EXE is called from every overlay, but only with absolute jumps; an overlay only jumps inside itself
        for source in CODE_FILES if bank == "exe" else (bank,):
            code = original(source)
            for at in range(0x800 if source == "exe" else 0, len(code) - 3, 4):  # 0x800: the PS-X EXE header
                pc = base(source) + at
                if source == bank and any(a <= pc < b for a, b, _ in sites):
                    continue  # replaced
                word, = struct.unpack_from("<I", code, at)
                if source != bank and word >> 26 not in (2, 3):
                    continue
                to = target(pc, word)
                if to is not None and any(a < to < b for a, b, _ in sites):
                    problems.append(f"{source} {pc:#x}: jumps into replaced code at {to:#x}")
    return problems
