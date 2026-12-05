#!/usr/bin/env python3
"""rom.py - Hexdump d'une ROM LoROM (lecture seule).

Usage : py rom.py ROM ADRESSE LONGUEUR [--pc]
  ADRESSE = adresse SNES LoROM (ex. 0x078F16 = $07:8F16), ou offset fichier avec --pc.
  LONGUEUR = nombre d'octets (decimal ou 0x..).
Exemples :
  py rom.py DBZ-RPG1-JAP.sfc 0x078F16 96
  py rom.py DBZ-RPG1-JAP.sfc 0x38F16 96 --pc
"""
import sys


def lorom_to_pc(addr):
    return (((addr >> 16) & 0x7F) * 0x8000) + (addr & 0x7FFF)


def pc_to_lorom(off):
    return ((off // 0x8000) << 16) | 0x8000 | (off % 0x8000)


def main():
    args = [a for a in sys.argv[1:] if a != "--pc"]
    pc_mode = "--pc" in sys.argv[1:]
    if len(args) != 3:
        print(__doc__)
        sys.exit(1)
    data = open(args[0], "rb").read()
    addr = int(args[1], 0)
    length = int(args[2], 0)
    off = addr if pc_mode else lorom_to_pc(addr)
    if off >= len(data):
        print(f"Offset 0x{off:X} hors de la ROM ({len(data)} octets).")
        sys.exit(1)
    chunk = data[off:off + length]
    for i in range(0, len(chunk), 16):
        row = chunk[i:i + 16]
        hexa = " ".join(f"{b:02X}" for b in row)
        asc = "".join(chr(b) if 32 <= b < 127 else "." for b in row)
        o = off + i
        print(f"{o:06X}  ${pc_to_lorom(o):06X}  {hexa:<47}  {asc}")


if __name__ == "__main__":
    main()
