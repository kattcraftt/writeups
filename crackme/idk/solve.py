MASK64 = (1 << 64) - 1
M = 0xbf58476d1ce4e5b9
INV_M = pow(M, -1, 1 << 64)  # Modular inverse of M mod 2^64

def rol64(x, r):
    return ((x << r) | (x >> (64 - r))) & MASK64

def ror64(x, r):
    return ((x >> r) | (x << (64 - r))) & MASK64

# VM constants captured dynamically at 0x401775
lVar4 = 0xd7efe16dbc5bb020
lVar5 = 0x7dc1a562ae55e0e6

# --- Solve First Half (uVar10) ---
target_lVar6 = (0xc3c3c3c35ec1dead - lVar4) & MASK64

x = target_lVar6
x = rol64(x, 0x1f)                                # inverse of 0x4153a0: ror rax, 0x1f
x = ((x * INV_M) & MASK64) ^ 0xc3c3c3c3deadf00d   # inverse of 0x415380: (x ^ K) * M
x = ror64(x, 0x11)                                # inverse of 0x415370: rol rax, 0x11
x = ((x * INV_M) & MASK64) ^ 0x9e3779b97f4a7c15   # inverse of 0x415350: (x ^ K) * M
uVar10 = x

# --- Solve Second Half (uVar11) ---
target_lVar7 = (0xdeadc0decafebabe - lVar5) & MASK64

x = target_lVar7
x = rol64(x, 0x17)                                # inverse of 0x415400: ror rax, 0x17
x = ((x * INV_M) & MASK64) ^ 0x5ec1deadb00dc3c3   # inverse of 0x4153e0: (x ^ K) * M
x = ror64(x, 0x17)                                # inverse of 0x4153d0: rol rax, 0x17
x = ((x * INV_M) & MASK64) ^ 0x94d049bb133111eb   # inverse of 0x4153b0: (x ^ K) * M
uVar11 = x ^ 0xc3c3c3c35ec1dead

# --- Forward Verification ---
def forward_table1(val):
    val = ((val ^ 0x9e3779b97f4a7c15) * M) & MASK64
    val = rol64(val, 0x11)
    val = ((val ^ 0xc3c3c3c3deadf00d) * M) & MASK64
    val = ror64(val, 0x1f)
    return val

def forward_table2(val):
    val = ((val ^ 0x94d049bb133111eb) * M) & MASK64
    val = rol64(val, 0x17)
    val = ((val ^ 0x5ec1deadb00dc3c3) * M) & MASK64
    val = ror64(val, 0x17)
    return val

lVar6 = forward_table1(uVar10)
lVar7 = forward_table2((lVar4 + lVar6) ^ uVar11)

assert (lVar4 + lVar6) & MASK64 == 0xc3c3c3c35ec1dead
assert (lVar7 + lVar5) & MASK64 == 0xdeadc0decafebabe

print(f"Verified Serial: {uVar10:016X}-{uVar11:016X}")
print(f"Verified Flag:   CMO{{{uVar10:016X}-{uVar11:016X}}}")

