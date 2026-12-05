#!/usr/bin/env python3
"""rom_info.py - Diagnostic d'une ROM SNES (lecture seule, ne modifie rien).

Usage : python rom_info.py chemin/vers/rom.sfc
Colle ensuite la sortie complète dans le chat.
"""
import sys
import zlib

# Offsets possibles de l'en-tête interne (sans en-tête de copieur)
CANDIDATES = {
    "LoROM": 0x7FC0,
    "HiROM": 0xFFC0,
    "ExHiROM": 0x40FFC0,
}

MAP_NAMES = {0x0: "LoROM", 0x1: "HiROM", 0x5: "ExHiROM"}


def decode_title(raw: bytes) -> str:
    try:
        return raw.decode("shift_jis").rstrip()
    except UnicodeDecodeError:
        return raw.decode("ascii", errors="replace").rstrip()


def score_header(data: bytes, off: int) -> int:
    """Donne une note de vraisemblance à un en-tête candidat."""
    if off + 0x40 > len(data):
        return -1
    h = data[off:off + 0x40]
    score = 0
    complement = h[0x1C] | (h[0x1D] << 8)
    checksum = h[0x1E] | (h[0x1F] << 8)
    if (complement ^ checksum) == 0xFFFF:
        score += 4
    map_mode = h[0x15]
    if (map_mode & 0xEF) in (0x20, 0x21, 0x23, 0x25, 0x30, 0x31, 0x35):
        score += 2
    reset = h[0x3C] | (h[0x3D] << 8)
    if reset >= 0x8000:
        score += 2
    size_code = h[0x17]
    if 7 <= size_code <= 13:
        score += 1
    printable = sum(1 for b in h[0:21] if 0x20 <= b < 0x7F or b >= 0x80)
    if printable >= 18:
        score += 1
    return score


def main():
    if len(sys.argv) != 2:
        print("Usage : python rom_info.py rom.sfc")
        sys.exit(1)

    with open(sys.argv[1], "rb") as f:
        raw = f.read()

    print("=== FICHIER ===")
    print(f"Taille fichier       : {len(raw)} octets ({len(raw) / 1024:.0f} Ko)")
    print(f"CRC32 (fichier brut) : {zlib.crc32(raw) & 0xFFFFFFFF:08X}")

    header_copier = len(raw) % 1024 == 512
    data = raw[512:] if header_copier else raw
    print(f"En-tête de copieur   : {'OUI (512 octets, a retirer)' if header_copier else 'non'}")
    if header_copier:
        print(f"Taille sans en-tête  : {len(data)} octets ({len(data) / 1024:.0f} Ko)")
        print(f"CRC32 (sans en-tête) : {zlib.crc32(data) & 0xFFFFFFFF:08X}")

    print("\n=== DETECTION DU MAPPING ===")
    results = []
    for name, off in CANDIDATES.items():
        s = score_header(data, off)
        results.append((s, name, off))
        print(f"{name:8s} @ 0x{off:06X} : score {s}")
    results.sort(reverse=True)
    best_score, best_name, best_off = results[0]
    if best_score < 4:
        print("\nAucun en-tête fiable trouvé (ROM modifiée, entrelacée ou format inhabituel).")
        print("Colle-moi quand même cette sortie.")
        return

    h = data[best_off:best_off + 0x40]
    print(f"\n>>> Mapping le plus probable : {best_name} (en-tête @ 0x{best_off:06X})")

    print("\n=== EN-TETE INTERNE ===")
    map_mode = h[0x15]
    print(f"Titre                : {decode_title(h[0:21])!r}")
    print(f"Map mode             : 0x{map_mode:02X} "
          f"({MAP_NAMES.get(map_mode & 0x0F, '?')}, "
          f"{'FastROM' if map_mode & 0x10 else 'SlowROM'})")
    print(f"Type de cartouche    : 0x{h[0x16]:02X}")
    print(f"Taille ROM declaree  : {1 << h[0x17]} Ko")
    print(f"Taille SRAM declaree : {(1 << h[0x18]) if h[0x18] else 0} Ko")
    print(f"Pays                 : 0x{h[0x19]:02X}")
    print(f"Developpeur          : 0x{h[0x1A]:02X}")
    print(f"Version              : {h[0x1B]}")
    complement = h[0x1C] | (h[0x1D] << 8)
    checksum = h[0x1E] | (h[0x1F] << 8)
    computed = sum(data) & 0xFFFF
    print(f"Checksum declare     : 0x{checksum:04X} (complement 0x{complement:04X})")
    print(f"Checksum calcule     : 0x{computed:04X} "
          f"({'OK' if computed == checksum else 'different (normal si ROM modifiee ou taille non puissance de 2)'})")

    print("\n=== VECTEURS ===")
    def vec(o):
        return h[o] | (h[o + 1] << 8)
    print(f"Reset (emulation)    : 0x{vec(0x3C):04X}")
    print(f"NMI   (native)       : 0x{vec(0x2A):04X}")
    print(f"IRQ   (native)       : 0x{vec(0x2E):04X}")

    print("\n=== EN-TETE EN HEXA (64 octets) ===")
    for i in range(0, 64, 16):
        print(f"{best_off + i:06X}: " + " ".join(f"{b:02X}" for b in h[i:i + 16]))


if __name__ == "__main__":
    main()
