# Free space (phase 1 recon, 2026-12-20)

**Candidates only** (`python -X utf8 tools/freespace.py --min 0x200`): runs of 0xFF at bank ends. None is trap-tested
yet: before using one, fill it with a trap byte, tour, and check no code points into it.

- ROM is 1.5 MiB LoROM (banks `$80-$AF`). Expanding to 2 MiB (header size byte `$7FD7`) adds banks `$B0-$BF`
  (0x80000 bytes): free by construction, the safest home for a new font, VWF code and relocated text.
- Largest in-ROM candidates (file offset, CPU, size): `120000 $A4:8000 0x8000` (whole bank, 0xFF), `111EFD $A2:9EFD
  0x6103`, `11CD42 $A3:CD42 0x32BE`, `105782 $A0:D782 0x287E`, `05DCE1 $8B:DCE1 0x231F`, `17E2E4 $AF:E2E4 0x1D1C`,
  `14E89C $A9:E89C 0x1764`, `06695B $8C:E95B 0x16A5` (after the asset directory), `12EAEC $A5:EAEC 0x1514`,
  `0FECB5 $9F:ECB5 0x134B`, `0D6C3B $9A:EC3B 0x13C5`, `026DF7 $84:EDF7 0x1209`.
- Bank `$82` (main text bank) has only `017C3E $82:FC3E 0x3C2` free: English text will not fit in place. The main
  table uses 16-bit pointers read by `$82:A34D`, so relocation needs either a bank change in the reader or moving the
  whole message block to a free bank (phase 5 decision).
- Total candidates over 0x200 bytes: 0x2DFBC.
