#!/usr/bin/env python3
"""tbl.py - Table de caracteres : octets <-> texte, avec filet de securite [$XX].

    from tbl import Table
    t = Table("table_jp.tbl")
    texte = t.decode(octets)     # octet inconnu -> [$XX]
    octets = t.encode(texte)     # relit [$XX] ; erreur claire sur un caractere inconnu

Conventions de texte :
  - FF (saut de ligne) devient un vrai retour a la ligne ;
  - les valeurs de la table qui commencent ou finissent par \\n (ex. [Son Goku A]\\n, \\n[Pause]\\n)
    sont affichees sans ces \\n : le saut de ligne est implicite dans le code ;
  - FF FF (fin de message) n'est pas dans la table : c'est le terminateur, gere ailleurs.
"""
import re
import sys

ESC = re.compile(r"\[\$([0-9A-Fa-f]{2})\]")
TERM = b"\xff\xff"


class Table:
    def __init__(self, path):
        self.dec = {}        # octets -> texte affiche
        self.enc = {}        # texte affiche -> octets
        self.warnings = []
        with open(path, encoding="utf-8-sig") as f:
            for n, line in enumerate(f, 1):
                line = line.rstrip("\r\n")
                if "=" not in line:
                    continue
                key, val = line.split("=", 1)
                try:
                    b = bytes.fromhex(key.strip())
                except ValueError:
                    self.warnings.append(f"ligne {n} ignorée (clé non hexadécimale) : {line!r}")
                    continue
                if not b or b == TERM:
                    continue
                disp = self._display(val)
                if disp == "":
                    self.warnings.append(f"ligne {n} ignorée (valeur vide, espace final supprimé ?) : {line!r}")
                    continue
                if b in self.dec:
                    self.warnings.append(f"ligne {n} : code {b.hex().upper()} déjà défini, ignoré")
                    continue
                self.dec[b] = disp
                if disp in self.enc:
                    self.warnings.append(f"ligne {n} : le texte {disp!r} existe déjà pour "
                                         f"{self.enc[disp].hex().upper()}, {b.hex().upper()} ne sera jamais encode")
                else:
                    self.enc[disp] = b
        self.maxkey = max(len(b) for b in self.dec)
        self.maxdisp = max(len(d) for d in self.enc)

    @staticmethod
    def _display(val):
        if val == "\\n":
            return "\n"
        while val.startswith("\\n"):
            val = val[2:]
        while val.endswith("\\n"):
            val = val[:-2]
        return val

    def decode(self, data):
        out, i = [], 0
        while i < len(data):
            for n in range(self.maxkey, 0, -1):
                chunk = bytes(data[i:i + n])
                if len(chunk) == n and chunk in self.dec:
                    out.append(self.dec[chunk])
                    i += n
                    break
            else:
                out.append(f"[${data[i]:02X}]")
                i += 1
        return "".join(out)

    def encode(self, text):
        text = text.replace("\r", "")
        out, i = bytearray(), 0
        while i < len(text):
            m = ESC.match(text, i)
            if m:
                out.append(int(m.group(1), 16))
                i = m.end()
                continue
            for n in range(min(self.maxdisp, len(text) - i), 0, -1):
                piece = text[i:i + n]
                if piece in self.enc:
                    out += self.enc[piece]
                    i += n
                    break
            else:
                raise ValueError(f"Caractère inconnu {text[i]!r} (U+{ord(text[i]):04X}) : "
                                 f"...{text[max(0, i - 12):i]!r} >>{text[i]!r}<< {text[i + 1:i + 12]!r}")
        return bytes(out)


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print(__doc__)
        sys.exit(1)
    t = Table(sys.argv[1])
    print(f"{len(t.dec)} codes, {len(t.enc)} textes encodables.")
    for w in t.warnings:
        print("Attention :", w)
