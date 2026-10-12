import struct

with open('libnative-lib.so', 'rb') as f:
    elf = f.read()

e_shoff = struct.unpack('<I', elf[32:36])[0]
e_shentsize = struct.unpack('<H', elf[46:48])[0]
e_shnum = struct.unpack('<H', elf[48:50])[0]
e_shstrndx = struct.unpack('<H', elf[50:52])[0]

# get shstrtab
shstr_hdr = elf[e_shoff + e_shstrndx * e_shentsize : e_shoff + (e_shstrndx + 1) * e_shentsize]
shstr_offset, shstr_size = struct.unpack('<II', shstr_hdr[16:24])
shstrtab = elf[shstr_offset : shstr_offset + shstr_size]

sections = []
for i in range(e_shnum):
    s_hdr = elf[e_shoff + i * e_shentsize : e_shoff + (i + 1) * e_shentsize]
    sh_name, sh_type, sh_flags, sh_addr, sh_offset, sh_size, sh_link, sh_info = struct.unpack('<IIIIIIII', s_hdr[:32])
    name = shstrtab[sh_name:].split(b'\x00')[0].decode()
    sections.append((name, sh_type, sh_addr, sh_offset, sh_size, sh_link))
    print(f"Section {i:2d}: {name:<20} addr=0x{sh_addr:06X} off=0x{sh_offset:06X} size={sh_size}")

# find symtabs (.dynsym and .symtab)
for sname, stype, saddr, soffset, ssize, slink in sections:
    if stype in (2, 11): # SHT_SYMTAB, SHT_DYNSYM
        str_section = sections[slink]
        strtab = elf[str_section[3] : str_section[3] + str_section[4]]
        num_syms = ssize // 16
        print(f"\nSymbols in {sname} ({num_syms} symbols):")
        for j in range(num_syms):
            sym = elf[soffset + j * 16 : soffset + (j + 1) * 16]
            st_name, st_value, st_size, st_info, st_other, st_shndx = struct.unpack('<IIIBBH', sym)
            sym_name = strtab[st_name:].split(b'\x00')[0].decode(errors='ignore')
            if any(k in sym_name for k in ['MASKED', 'SECRET', 'getDecryptedKey', 'NativeLoader']):
                print(f"  {sym_name:<60} val=0x{st_value:06X} size={st_size} shndx={st_shndx}")
