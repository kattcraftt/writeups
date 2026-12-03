# Crackmes.one Writeup: `idk` by `noname_User` (`spidercff_crackme_x64.so`)

## Challenge Overview

| Field | Details |
| :--- | :--- |
| **Platform** | crackmes.one |
| **Challenge Name** | `idk` |
| **Author** | `noname_User` |
| **Binary Name** | `spidercff_crackme_x64.so` |
| **Language** | C/C++ |
| **Architecture** | x86_64 (Linux / Unix) |
| **Points** | 400 |
| **Focus** | Control-Flow Flattening (CFF), VM Obfuscation, Anti-Tamper Guards, and Modular Arithmetic |
| **Flag** | `CMO{FAE9B4F69BA6CE2A-5104BDE8FE50FD62}` |

### Author's Description
> *"Saigon is primarily focused on CFF; there isn't much else worth mentioning. I imagine you'll find it quite straightforward if you're looking to learn some unconventional CFF techniques."*

---

## 1. Initial Reconnaissance & Execution

Despite carrying a `.so` (shared object) extension, inspecting and running `spidercff_crackme_x64.so` reveals that it can be executed directly once given executable permissions (`chmod +x spidercff_crackme_x64.so`):

```bash
$ ./spidercff_crackme_x64.so
serial: hello
ACCESS DENIED
```

Loading the binary into **Ghidra** reveals the format string used when validation succeeds:

```c
FUN_0044fba0("ACCESS GRANTED\nflag: CMO{%016llX-%016llX}\n", uVar10, uVar11);
```

This tells us two crucial facts right away:
1. The serial consists of two 64-bit hexadecimal values formatted as `XXXXXXXXXXXXXXXX-XXXXXXXXXXXXXXXX`.
2. Those two parsed 64-bit unsigned integers (`uVar10` and `uVar11`) are the exact halves of the `CMO{...}` flag.

---

## 2. Static Analysis & Unconventional CFF Architecture

Inspecting the main validation routine (`FUN_00401660`) in Ghidra shows that the author combined **Control-Flow Flattening (CFF)** with **indirect function-pointer dispatch tables** and a **3,000-round VM loop** to stall static decompilers:

```c
lVar4 = FUN_0044ca70(0xc3c3f00d5ec1a11e);
lVar5 = FUN_0044ca70(0xdeadb00dcafe1234);
lVar6 = FUN_00415410(uVar10, &PTR_LAB_00501660, &DAT_004d642c, &DAT_004d6428);
lVar7 = FUN_00415410(lVar4 + lVar6 ^ uVar11, &PTR_LAB_00501640, &DAT_004d6424, &DAT_004d6420);

if (lVar7 + lVar5 == -0x21523f2135014542 && lVar4 + lVar6 == 0xc3c3c3c35ec1dead) {
    FUN_0044fba0("ACCESS GRANTED\nflag: CMO{%016llX-%016llX}\n", uVar10, uVar11);
    return 0;
}
```

### Key Protection Layers

1. **Unconventional CFF via Indirect Function-Pointer Dispatch:**
   Instead of a traditional monolithic `switch` statement inside a single flattened loop, the binary breaks basic blocks into tiny standalone micro-functions (e.g., `0x415350`–`0x415407`) stored in `.data.rel.ro` jump tables (`0x501660` and `0x501640`) and dispatches them dynamically using XORed byte masks.
2. **The VM Decompiler Trap (`FUN_0044ca70` & `FUN_00415490`):**
   `FUN_0044ca70` populates a 32-entry function-pointer table at `DAT_00507b20` and calls `FUN_00415490`, which executes `0xbb8` (**3,000**) iterations of indirect calls before finishing with `FUN_00415320`. Attempting to decompile `FUN_00415490` statically causes Ghidra to hang on control-flow recovery.
3. **Anti-Tamper State Flag (`DAT_00507c28`):**
   Inside `FUN_0044ca70`, the binary writes the magic constant `0x5ec1deadb00dc3c3` to `DAT_00507c28`. Later, `FUN_00415410` checks:
   ```c
   if (DAT_00507c28 != 0x5ec1deadb00dc3c3) {
       param_1 = (*(code *)(&DAT_00507b20)[(uint)(param_1 >> 0xd) & 0x1f])();
   }
   ```
   If an analyst NOPs out `FUN_0044ca70` to bypass the heavy VM loop, `DAT_00507c28` remains uninitialized and `FUN_00415410` silently diverts execution into a decoy state handler.

---

## 3. Bypassing the VM Dynamically with GDB

Because `FUN_0044ca70` only operates on two hardcoded seeds (`0xc3c3f00d5ec1a11e` and `0xdeadb00dcafe1234`), we do not need to reverse `FUN_00415490` statically. Instead, we feed a valid-format dummy serial (`0000000000000000-0000000000000000`) into the binary under **GDB** and break at `0x401775`—immediately after both `FUN_0044ca70` calls return:

```gdb
gef➤ b *0x401775
gef➤ r
serial: 0000000000000000-0000000000000000
```

At `0x401775` (`mov r13, rax`), the two VM outputs sit directly in CPU registers:
* **`lVar4` (`$r12`):** `0xd7efe16dbc5bb020`
* **`lVar5` (`$rax`):** `0x7dc1a562ae55e0e6`

---

## 4. Reversing the 4-Round Dispatch Cipher (`FUN_00415410`)

`FUN_00415410(param_1, table, mask1, mask2)` executes 4 rounds (`lVar2 = 0..3`):

```c
bVar1 = *(byte *)(param_3 + lVar2) ^ *(byte *)(param_4 + lVar2);
uVar3 = (ulong)(bVar1 & 3);
param_1 = (**(code **)(param_2 + uVar3 * 8))(param_1);
```

### Round Indices & Micro-Functions
Dumping the mask bytes and function tables in GDB gives the exact execution sequence:

* **First Half (`uVar10`) — Table `0x501660`:**
  * Masks: `[0x5a, 0xa4, 0x3e, 0xc0] ^ [0x5a, 0xa5, 0x3c, 0xc3] = [0, 1, 2, 3]`
  * **Round 0 (`0x415350`):** `x = ((x ^ 0x9e3779b97f4a7c15) * 0xbf58476d1ce4e5b9) mod 2^64`
  * **Round 1 (`0x415370`):** `x = ROL64(x, 0x11)`
  * **Round 2 (`0x415380`):** `x = ((x ^ 0xc3c3c3c3deadf00d) * 0xbf58476d1ce4e5b9) mod 2^64`
  * **Round 3 (`0x4153a0`):** `x = ROR64(x, 0x1f)`

* **Second Half (`(lVar4 + lVar6) ^ uVar11`) — Table `0x501640`:**
  * Masks: `[0x27, 0xd4, 0x6b, 0x99] ^ [0x27, 0xd5, 0x69, 0x9a] = [0, 1, 2, 3]`
  * **Round 0 (`0x4153b0`):** `x = ((x ^ 0x94d049bb133111eb) * 0xbf58476d1ce4e5b9) mod 2^64`
  * **Round 1 (`0x4153d0`):** `x = ROL64(x, 0x17)`
  * **Round 2 (`0x4153e0`):** `x = ((x ^ 0x5ec1deadb00dc3c3) * 0xbf58476d1ce4e5b9) mod 2^64`
  * **Round 3 (`0x415400`):** `x = ROR64(x, 0x17)`

---

## 5. Mathematical Inversion & Keygen Script

To pass the final check:
1. `(lVar4 + lVar6) mod 2^64 = 0xc3c3c3c35ec1dead`  
   `=> target_lVar6 = (0xc3c3c3c35ec1dead - 0xd7efe16dbc5bb020) mod 2^64 = 0xebd3e257a2662e8d`
2. `(lVar7 + lVar5) mod 2^64 = 0xdeadc0decafebabe` *(signed `-0x21523f2135014542`)*  
   `=> target_lVar7 = (0xdeadc0decafebabe - 0x7dc1a562ae55e0e6) mod 2^64 = 0x60ec1b7c1ca8d9d8`

Because `M = 0xbf58476d1ce4e5b9` is odd, it has a unique modular multiplicative inverse modulo $2^{64}$ (`pow(M, -1, 1 << 64)`), making every round cleanly invertible:

```python
#!/usr/bin/env python3

MASK64 = (1 << 64) - 1
M = 0xbf58476d1ce4e5b9
INV_M = pow(M, -1, 1 << 64)

def rol64(x, r):
    return ((x << r) | (x >> (64 - r))) & MASK64

def ror64(x, r):
    return ((x >> r) | (x << (64 - r))) & MASK64

# VM outputs extracted dynamically via GDB at 0x401775
lVar4 = 0xd7efe16dbc5bb020
lVar5 = 0x7dc1a562ae55e0e6

# 1. Invert Table 1 (0x501660) to recover uVar10
target_lVar6 = (0xc3c3c3c35ec1dead - lVar4) & MASK64
x = rol64(target_lVar6, 0x1f)
x = ((x * INV_M) & MASK64) ^ 0xc3c3c3c3deadf00d
x = ror64(x, 0x11)
x = ((x * INV_M) & MASK64) ^ 0x9e3779b97f4a7c15
uVar10 = x

# 2. Invert Table 2 (0x501640) to recover uVar11
target_lVar7 = (0xdeadc0decafebabe - lVar5) & MASK64
x = rol64(target_lVar7, 0x17)
x = ((x * INV_M) & MASK64) ^ 0x5ec1deadb00dc3c3
x = ror64(x, 0x17)
x = ((x * INV_M) & MASK64) ^ 0x94d049bb133111eb
uVar11 = x ^ 0xc3c3c3c35ec1dead

print(f"Serial: {uVar10:016X}-{uVar11:016X}")
print(f"Flag:   CMO{{{uVar10:016X}-{uVar11:016X}}}")
```

---

## 6. Verification

Running the solver and passing the recovered serial to `spidercff_crackme_x64.so` confirms the solution:

```bash
$ python3 solve.py
Serial: FAE9B4F69BA6CE2A-5104BDE8FE50FD62
Flag:   CMO{FAE9B4F69BA6CE2A-5104BDE8FE50FD62}

$ echo "FAE9B4F69BA6CE2A-5104BDE8FE50FD62" | ./spidercff_crackme_x64.so
serial: ACCESS GRANTED
flag: CMO{FAE9B4F69BA6CE2A-5104BDE8FE50FD62}
```
