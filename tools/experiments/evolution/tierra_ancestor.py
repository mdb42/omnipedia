"""Tierra's 80-instruction ancestor, run on a minimal interpreter of Tierra's instruction set.

Article: artificial-life-platforms.

Instruction set and ancestor: Ray (1991), Appendix B (the 32 instructions, opcodes 00 to 1f,
with their comments) and Appendix C (the ancestor 0080aaa, listed with an opcode and a
comment for each of its 80 instructions). The interpreter is ours and implements only what
the ancestor uses, following Ray's comments:
  - templates: a run of NOP_0/NOP_1 right after a JMP, JMPB, CALL, ADR, ADRB or ADRF;
    the instruction searches for the complementary pattern (0 <-> 1);
  - ADRB / ADRF search backward / forward from the instruction, put the address just after
    the complementary template in ax and the template size in cx; JMP searches outward in
    both directions (nearest first) and moves ip to just after the complement; CALL pushes
    the return address (just after its own template) and jumps like JMP; RET pops it;
  - otherwise execution continues with the next instruction, so the instruction's own
    template is executed as NOPs (and CALL's return address is the instruction after CALL);
    a template with no match is a no-op. (We also tried skipping the instruction's own
    template; that gives 827 and 809 instructions, not Ray's 839 and 813, which the
    convention used here reproduces exactly.)
  - MAL allocates cx cells at the next free address and puts it in ax; MOV_IAB copies the
    instruction at [bx] to [ax]; DIVIDE ends the copy (the daughter becomes independent);
  - IF_CZ executes the next instruction only if cx == 0, otherwise skips it.
Every executed instruction adds one to the count; an instruction skipped by IF_CZ does not.

The script runs one mother, counts the instructions executed up to the first and second
DIVIDE, checks that the daughter is an exact copy, and prints a trace of the register values
at the key steps. It then applies the single mutation Ray describes for the first parasite
(the low-order bit of instruction 42, in the copy procedure's template 1 1 0 0, so that it
reads 1 1 1 0 like the end template) and shows the mutant measuring itself as 45 instructions
long. Ray (1991) reports 839 instructions for the ancestor's first replication and 813 for
each later one.

Run: python tierra_ancestor.py
"""
NAMES = ["nop_0", "nop_1", "or1", "shl", "zero", "if_cz", "sub_ab", "sub_ac", "inc_a", "inc_b",
         "dec_c", "inc_c", "push_ax", "push_bx", "push_cx", "push_dx", "pop_ax", "pop_bx",
         "pop_cx", "pop_dx", "jmp", "jmpb", "call", "ret", "mov_cd", "mov_ab", "mov_iab", "adr",
         "adrb", "adrf", "mal", "divide"]
OP = {n: i for i, n in enumerate(NAMES)}

# Ray (1991), Appendix C: the opcodes of the ancestor, instructions 0 to 79.
ANCESTOR_HEX = """
01 01 01 01 04 02 03 03 18 1c 00 00 00 00 07 19 1d 00 00 00 01 08 06 01 01 00 01 1e 16 00
00 01 01 1f 14 00 00 01 00 05 01 01 00 00 0c 0d 0e 01 00 01 00 1a 0a 05 14 00 01 00 00 08
09 14 00 01 00 01 05 01 00 01 01 12 11 10 17 01 01 01 00 05
"""
ANCESTOR = [int(h, 16) for h in ANCESTOR_HEX.split()]
TEMPLATE_USERS = {"jmp", "jmpb", "call", "adr", "adrb", "adrf"}
SEARCH_LIMIT = 1000


def template_at(soup, a):
    t = []
    while a < len(soup) and soup[a] in (0, 1):
        t.append(soup[a])
        a += 1
    return t


def find(soup, start, comp, direction):
    """Address of the first occurrence of comp, searching from start in direction (+1, -1,
    or 0 for outward in both). Returns the address of the template's first instruction."""
    n = len(comp)
    for d in range(1, SEARCH_LIMIT):
        for sgn in ((direction,) if direction else (1, -1)):
            a = start + sgn * d
            if 0 <= a and a + n <= len(soup) and soup[a:a + n] == comp:
                return a
    return None


class CPU:
    def __init__(self, ip):
        self.ax = self.bx = self.cx = self.dx = 0
        self.ip = ip
        self.stack = []


def run(soup, cpu, free, max_divides=2, trace=None, limit=5000):
    """Execute until max_divides DIVIDEs. Returns (instruction counts at each DIVIDE, next
    free address)."""
    counts, executed = [], 0
    while len(counts) < max_divides and executed < limit:
        ins = NAMES[soup[cpu.ip]]
        here = cpu.ip
        executed += 1
        nxt = cpu.ip + 1
        if ins in TEMPLATE_USERS:
            t = template_at(soup, cpu.ip + 1)
            nxt = cpu.ip + 1   # the instruction's own template is then executed as NOPs
            comp = [1 - b for b in t]
            if t:
                if ins in ("adrb", "adrf", "adr"):
                    d = {"adrb": -1, "adrf": 1, "adr": 0}[ins]
                    a = find(soup, cpu.ip, comp, d)
                    if a is not None:
                        cpu.ax, cpu.cx = a + len(comp), len(comp)
                elif ins in ("jmp", "jmpb", "call"):
                    a = find(soup, cpu.ip, comp, -1 if ins == "jmpb" else 0)
                    if a is not None:
                        if ins == "call":
                            cpu.stack.append(nxt)
                        nxt = a + len(comp)
        elif ins == "ret":
            nxt = cpu.stack.pop()
        elif ins == "zero":
            cpu.cx = 0
        elif ins == "or1":
            cpu.cx ^= 1
        elif ins == "shl":
            cpu.cx <<= 1
        elif ins == "if_cz":
            if cpu.cx != 0:
                nxt = cpu.ip + 2
        elif ins == "sub_ab":
            cpu.cx = cpu.ax - cpu.bx
        elif ins == "sub_ac":
            cpu.ax = cpu.ax - cpu.cx
        elif ins == "inc_a":
            cpu.ax += 1
        elif ins == "inc_b":
            cpu.bx += 1
        elif ins == "dec_c":
            cpu.cx -= 1
        elif ins == "inc_c":
            cpu.cx += 1
        elif ins.startswith("push_"):
            cpu.stack.append(getattr(cpu, ins[5:]))
        elif ins.startswith("pop_"):
            setattr(cpu, ins[4:], cpu.stack.pop())
        elif ins == "mov_cd":
            cpu.dx = cpu.cx
        elif ins == "mov_ab":
            cpu.bx = cpu.ax
        elif ins == "mov_iab":
            soup[cpu.ax] = soup[cpu.bx]
        elif ins == "mal":
            cpu.ax = free
            free += cpu.cx
        elif ins == "divide":
            counts.append(executed)
        if trace is not None:
            trace.append((executed, here, ins, cpu.ax, cpu.bx, cpu.cx, cpu.dx))
        cpu.ip = nxt
    if executed >= limit:
        counts.append(None)
    return counts, free


def main():
    print(f"ancestor: {len(ANCESTOR)} instructions, {sum(1 for x in ANCESTOR if x < 2)} of them NOPs")
    # empty memory is filled with a value that is not a NOP, so templates cannot match it
    soup = list(ANCESTOR) + [5] * 2000
    tr = []
    counts, free = run(soup, CPU(0), free=80, trace=tr)
    print("instructions executed by the first and second DIVIDE:", counts,
          "-> per replication:", [counts[0], counts[1] - counts[0]])
    print("first daughter is an exact copy:", soup[80:160] == ANCESTOR,
          "; second:", soup[160:240] == ANCESTOR)
    print("\ntrace of the first replication up to the copy loop (step, address, instruction, ax, bx, cx, dx):")
    for row in tr[:24]:
        print("  %4d  %2d  %-8s ax=%-4d bx=%-4d cx=%-4d dx=%d" % row)
    print("  ...")
    divs = [r for r in tr if r[2] == "divide"]
    print("  ", divs[0])
    # the parasite mutation: flip the low-order bit of instruction 42
    mut = list(ANCESTOR)
    mut[42] ^= 1
    print("\nmutant template at 40-43:", [NAMES[x] for x in mut[40:44]],
          "(the end template, 75-78, is", [NAMES[x] for x in mut[75:79]], ")")
    soup = mut + [5] * 2000
    tr = []
    counts, free = run(soup, CPU(0), free=80, max_divides=1, trace=tr)
    size = [r for r in tr if r[2] == "sub_ab"][0][5]
    print("mutant measures its size as", size, "instructions;",
          "it allocates a daughter of that size; the call to the copy procedure finds",
          "no 1 1 0 0 template within the search limit, so it",
          "divides after" if counts else "does not divide within 5,000 instructions;", counts)


if __name__ == "__main__":
    main()


def parasite_demo():
    """The mutant's daughter keeps only the first 45 instructions (genotype 0045aaa in Ray's
    naming). Alone it cannot copy itself; placed after an intact ancestor, its CALL finds the
    host's copy procedure and it replicates."""
    mut = list(ANCESTOR)
    mut[42] ^= 1
    para = mut[:45]
    alone = para + [5] * 2000
    counts, _ = run(alone, CPU(0), free=100, max_divides=1)
    print("\nparasite alone: DIVIDE after", counts, "instructions; daughter copied:",
          alone[100:145] == para)
    soup = list(ANCESTOR) + para + [5] * 2000
    tr = []
    counts, _ = run(soup, CPU(80), free=200, max_divides=1, trace=tr)
    visited = sorted({r[1] for r in tr if r[1] < 80})
    print("parasite after a host: DIVIDE after", counts, "instructions; daughter copied:",
          soup[200:245] == para, "; host addresses executed:", visited[0], "to", visited[-1])


if __name__ == "__main__":
    parasite_demo()


def reference_pass():
    """What the article says about the one-bit mutant, checked on the interpreter."""
    print('\n== Reference pass (Nov 2026)')
    empty = 5
    mut = list(ANCESTOR)
    mut[42] ^= 1
    assert ANCESTOR[40:44] == [1, 1, 0, 0] and mut[40:44] == [1, 1, 1, 0] == mut[75:79]
    assert sum(a != b for a, b in zip(ANCESTOR, mut)) == 1
    # 1. The 80-instruction mutant alone: measures 45, and its CALL finds no 1 1 0 0 template
    #    (its own is now 1 1 1 0), so nothing is copied into the block it allocated.
    soup = mut + [empty] * 2000
    tr = []
    counts, _ = run(soup, CPU(0), free=80, max_divides=1, trace=tr)
    adrf = [r for r in tr if r[2] == "adrf"][0]
    size = [r for r in tr if r[2] == "sub_ab"][0][5]
    assert adrf[3] == 44 and size == 45
    assert not any(r[2] == "mov_iab" for r in tr) and soup[80:125] == [empty] * 45
    print("mutant alone: adrf gives ax = 44, size 45; nothing copied; DIVIDE after", counts)
    # 2. The same mutant right after an intact ancestor: its CALL finds the host's copy
    #    procedure and it copies its own first 45 instructions.
    soup = list(ANCESTOR) + mut + [empty] * 2000
    tr = []
    counts, _ = run(soup, CPU(80), free=200, max_divides=1, trace=tr)
    host = sorted({r[1] for r in tr if r[1] < 80})
    assert soup[200:245] == mut[:45] and soup[245] == empty
    assert (host[0], host[-1]) == (44, 74) and soup[:80] == ANCESTOR
    print("mutant after a host: copies its first 45 instructions with host addresses",
          host[0], "to", host[-1], "; DIVIDE after", counts)
    # 3. That 45-instruction copy: alone nothing is copied; after a host it copies itself.
    para = mut[:45]
    alone = para + [empty] * 2000
    tr = []
    run(alone, CPU(0), free=100, max_divides=1, trace=tr)
    assert not any(r[2] == "mov_iab" for r in tr) and alone[100:145] == [empty] * 45
    soup = list(ANCESTOR) + para + [empty] * 2000
    counts, _ = run(soup, CPU(80), free=200, max_divides=1)
    assert soup[200:245] == para and counts == [489]
    print("45-instruction parasite: alone copies nothing; after a host an exact copy after", counts)
    # 4. Building the number 4: zero, or1, shl, shl.
    cx = 0
    seq = []
    for step in ("zero", "or1", "shl", "shl"):
        cx = {"zero": 0, "or1": cx ^ 1, "shl": cx << 1}[step]
        seq.append(cx)
    assert seq == [0, 1, 2, 4] and [NAMES[x] for x in ANCESTOR[4:8]] == ["zero", "or1", "shl", "shl"]
    print("zero, or1, shl, shl: cx =", seq)


if __name__ == "__main__":
    reference_pass()
