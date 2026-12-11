#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""vwf.py - Police a largeur variable (VWF) pour les boites de dialogue en jeu.

Repris de dbz_fr.py (outil d'un ami) : mini-assembleur 65816 + routine VWF, avec :
  - accroche $05:F855 corrigee (dbz_fr.py ecrivait en $05:F856, un octet trop loin) ;
  - 1re ligne apres un code locuteur F4xx corrigee (elle disparaissait, voir VWF_LineCheck) ;
  - largeurs calculees depuis NOTRE police (font_decompresse_fr_v2.bin) au lieu d'une table fixe ;
    reglages a la main possibles dans blocs/largeurs_vwf.txt (lignes "XX=n", XX = code hexa) ;
  - l'intro n'est pas concernee (elle a sa propre police, voir intro.py).

Principe (resume) : le texte est sur BG3 (2bpp), 1 caractere = 1 tuile. La VWF dessine les lettres au pixel
pres dans 128 tuiles reservees, dont seules les 112 dernieres servent (copie en WRAM $7E:1800-$7E:1EFF ; $1700-$17FF
est utilise par le jeu en combat) et les envoie en VRAM par la file DMA du jeu
($0800). Carte et menus : tilemap BG3 deplacee de $2C00 en $6C00 (mot), tuiles VWF $180-$1FF.
Scenes en mode 7 : tuiles VWF $200-$27F. Ailleurs : VWF desactivee (largeur fixe d'origine).
Code ajoute en banque $38 (PC 0x1C0000). RAM : $7E:1700-$7E:1F2D ($1F2A/$1F2C ajoutes par vwf.py : derniere ligne / position vues).

Utilisation : appele par build.py (etape 13, --sans-vwf pour s'en passer).
  py vwf.py largeurs [font_decompresse_fr_v2.bin] [table_fr.tbl]   -> affiche la largeur de chaque caractere
"""
import os
import sys

ZONE = 0x1C0000          # banque $38
ZONE_FIN = 0x1C8000
CADRES = set(range(0x32, 0x37)) | set(range(0x3B, 0x3E))   # morceaux de cadre : jamais en VWF
ESPACE = 0x01
LARGEUR_ESPACE = 4
TUILE_CC = 0x151         # le "!" (code CC) est dessine en tuile 0x151 de la police
# CORRECTION (6/12) : le jeu range des donnees de combat en $7E:1700-$17FF (debut du tampon des tuiles VWF) ; les messages
# de combat les ecrasaient (ecran de duel : cadre gauche decale d'une ligne, niveau affiche sur la bordure). La VWF
# n'utilise donc plus que les tuiles 16 a 127 (tampon $7E:1800-$1EFF, tuiles VRAM $190-$1FF / $210-$27F).
TUILE_MIN = 0x10
TUILE_HAUT = 0x48       # 1re tuile des messages affiches en haut de l'ecran (8/12, voir Line_First)


def lorom(adresse):
    """Adresse SNES LoROM -> position dans le fichier .sfc."""
    return ((adresse >> 16) & 0x7F) * 0x8000 + (adresse & 0x7FFF)


def _tuile(code):
    return TUILE_CC if code == 0xCC else code


def _encre(police, code):
    o = _tuile(code) * 16
    p0, p1 = police[o:o + 8], police[o + 8:o + 16]
    return [p1[r] | (~p0[r] & 0xFF) for r in range(8)]


def _vwf_possible(code):
    return (0x02 <= code <= 0x8F or code == 0xCC) and code not in CADRES


def calculer_largeurs(police, reglages=None):
    """Largeur d'avance (dessin + 1 pixel d'espace) de chaque code ; 0 = case fixe de 8 pixels."""
    larg = [0] * 256
    larg[ESPACE] = LARGEUR_ESPACE
    for code in range(256):
        if not _vwf_possible(code):
            continue
        encre = _encre(police, code)
        cols = [c for c in range(8) if any((b >> (7 - c)) & 1 for b in encre)]
        if cols:
            larg[code] = max(cols) - min(cols) + 2
    for code, n in (reglages or {}).items():
        larg[code] = n
    return larg


def lire_reglages(chemin):
    r = {}
    if chemin and os.path.exists(chemin):
        for ligne in open(chemin, encoding="utf-8"):
            ligne = ligne.split("#")[0].strip()
            if "=" in ligne:
                k, v = ligne.split("=", 1)
                r[int(k, 16)] = int(v)
    return r


def police_vwf(police):
    """Police VWF : 16 octets par code, calee a gauche : 8 octets plan 1
    (pixels couleur 2/3) puis 8 octets plan 0 a effacer (couleur 0/2)."""
    out = bytearray(256 * 16)
    for code in range(256):
        if not _vwf_possible(code):
            continue
        o = _tuile(code) * 16
        p0, p1 = police[o:o + 8], police[o + 8:o + 16]
        effacer = bytes(~b & 0xFF for b in p0)
        encre = [p1[r] | effacer[r] for r in range(8)]
        if not any(encre):
            continue
        cols = [c for c in range(8) if any((b >> (7 - c)) & 1 for b in encre)]
        g = min(cols)
        for r in range(8):
            out[code * 16 + r] = (p1[r] << g) & 0xFF
            out[code * 16 + 8 + r] = (effacer[r] << g) & 0xFF
    return bytes(out)


# ==========================================================================
#  Mini-assembleur 65816 (LoROM)
# ==========================================================================
def lorom(adresse):
    """Adresse SNES LoROM -> position dans le fichier .sfc."""
    return ((adresse >> 16) & 0x7F) * 0x8000 + (adresse & 0x7FFF)


class Op:
    def __init__(self, mode, valeur, decalage=0):
        self.mode, self.valeur, self.decalage = mode, valeur, decalage


def IMM8(v):  return Op('imm8', v)
def IMM16(v): return Op('imm16', v)
def DP(v):    return Op('dp', v)
def ABS(v, d=0):   return Op('abs', v, d)
def ABSX(v, d=0):  return Op('absx', v, d)
def ABSY(v, d=0):  return Op('absy', v, d)
def LONG(v, d=0):  return Op('long', v, d)
def LONGX(v, d=0): return Op('longx', v, d)
def SR(v):    return Op('sr', v)
def INDLY(v): return Op('indly', v)


_ALU = {'ORA': 0x00, 'AND': 0x20, 'EOR': 0x40, 'ADC': 0x60,
        'STA': 0x80, 'LDA': 0xA0, 'CMP': 0xC0, 'SBC': 0xE0}
_ALU_MODES = {'sr': 0x03, 'dp': 0x05, 'imm': 0x09, 'abs': 0x0D, 'long': 0x0F, 'indly': 0x17,
              'absy': 0x19, 'absx': 0x1D, 'longx': 0x1F}
OPCODES = {m: {k: b + v for k, v in _ALU_MODES.items() if not (m == 'STA' and k == 'imm')}
           for m, b in _ALU.items()}
OPCODES.update({
    'ASL': {'acc': 0x0A, 'abs': 0x0E}, 'LSR': {'acc': 0x4A, 'abs': 0x4E},
    'INC': {'acc': 0x1A, 'abs': 0xEE}, 'DEC': {'acc': 0x3A, 'abs': 0xCE},
    'LDX': {'imm': 0xA2, 'abs': 0xAE}, 'LDY': {'imm': 0xA0, 'abs': 0xAC},
    'STX': {'abs': 0x8E}, 'STY': {'abs': 0x8C}, 'STZ': {'abs': 0x9C, 'absx': 0x9E},
})
IMPLICITES = {'PHP': 0x08, 'PLP': 0x28, 'PHA': 0x48, 'PLA': 0x68, 'PHX': 0xDA, 'PLX': 0xFA,
              'PHY': 0x5A, 'PLY': 0x7A, 'TAX': 0xAA, 'TAY': 0xA8, 'TXA': 0x8A, 'TYA': 0x98,
              'INX': 0xE8, 'INY': 0xC8, 'DEX': 0xCA, 'DEY': 0x88, 'XBA': 0xEB,
              'CLC': 0x18, 'SEC': 0x38, 'NOP': 0xEA, 'RTS': 0x60, 'RTL': 0x6B}
BRANCHES = {'BPL': 0x10, 'BMI': 0x30, 'BCC': 0x90, 'BCS': 0xB0,
            'BNE': 0xD0, 'BEQ': 0xF0, 'BRA': 0x80}
TAILLES = {'imm8': 1, 'imm16': 2, 'dp': 1, 'abs': 2, 'absx': 2, 'absy': 2,
           'long': 3, 'longx': 3, 'sr': 1, 'indly': 1}


class Asm:
    """Assemble directement dans la ROM : une méthode par instruction.
    Les étiquettes (chaînes) peuvent servir avant d'être définies."""

    def __init__(self, rom):
        self.rom, self.pc = rom, 0
        self.etiquettes, self.a_resoudre = {}, []

    def org(self, adresse):
        self.pc = adresse

    def label(self, nom):
        self.etiquettes[nom] = self.pc

    def data(self, octets):
        self._ecrire(bytes(octets))

    def _ecrire(self, octets):
        o = lorom(self.pc)
        if o + len(octets) > len(self.rom):
            raise ValueError('ROM trop petite')
        self.rom[o:o + len(octets)] = octets
        self.pc += len(octets)

    def _instr(self, nom, op=None):
        if op is None:
            code = IMPLICITES.get(nom)
            return self._ecrire(bytes([code if code is not None else OPCODES[nom]['acc']]))
        mode = 'imm' if op.mode in ('imm8', 'imm16') else op.mode
        n = TAILLES[op.mode]
        v = op.valeur
        if isinstance(v, str):
            self.a_resoudre.append((self.pc + 1, n, v, op.decalage, False))
            v = 0
        else:
            v += op.decalage
        self._ecrire(bytes([OPCODES[nom][mode]]) + (v & ((1 << 8 * n) - 1)).to_bytes(n, 'little'))

    def _saut(self, code, cible, n):
        if isinstance(cible, str):
            self.a_resoudre.append((self.pc + 1, n, cible, 0, False)); cible = 0
        self._ecrire(bytes([code]) + (cible & ((1 << 8 * n) - 1)).to_bytes(n, 'little'))

    def JSL(self, cible): self._saut(0x22, cible, 3)
    def JML(self, cible): self._saut(0x5C, cible, 3)
    def JSR(self, cible): self._saut(0x20, cible, 2)
    def JMP(self, cible): self._saut(0x4C, cible, 2)
    def REP(self, v): self._ecrire(bytes([0xC2, v]))
    def SEP(self, v): self._ecrire(bytes([0xE2, v]))

    def __getattr__(self, nom):
        if nom.endswith('_raw') and nom[:3] in BRANCHES:       # déplacement brut
            return lambda d: self._ecrire(bytes([BRANCHES[nom[:3]], d & 0xFF]))
        if nom in BRANCHES:
            def branche(cible):
                self.a_resoudre.append((self.pc + 1, 1, cible, 0, True))
                self._ecrire(bytes([BRANCHES[nom], 0]))
            return branche
        if nom in IMPLICITES or nom in OPCODES:
            return lambda op=None: self._instr(nom, op)
        raise AttributeError(nom)

    def finir(self):
        for pc, n, nom, d, relatif in self.a_resoudre:
            v = self.etiquettes[nom] + d
            if relatif:
                v -= pc + 1
                if not -128 <= v <= 127:
                    raise ValueError('branche trop loin vers ' + nom)
            o = lorom(pc)
            self.rom[o:o + n] = (v & ((1 << 8 * n) - 1)).to_bytes(n, 'little')



def vwf(a, vwf_font, largeurs):
    """Principe : le texte est sur BG3 (2bpp), 1 caractère = 1 tuile. La VWF
    dessine les lettres au pixel près dans 128 tuiles réservées (copie en
    WRAM $7E1700-$7E1EFF) et les envoie en VRAM par la file DMA du jeu ($0800).
      - carte et menus ($2109=$2C, $210C=$02) : la tilemap BG3 est déplacée
        de $2C00 (mot) en $6C00 (VRAM $D800, inutilisé) ; les tuiles VWF
        prennent sa place (tuiles $180-$1FF).
      - scènes en mode 7 ($2109=$5C, $210C=$04) : tuiles $200-$27F (VRAM $A000).
      - ailleurs : VWF désactivée.
    RAM : $1700-$1EFF tuiles, $1F00 drapeau ($C35A), $1F02 X en pixels,
      $1F04 tilemap début de ligne, $1F06 1re tuile de la ligne, $1F08 tuile
      libre suivante, $1F0A entrée DMA, $1F0C code, $1F0E colonne,
      $1F10 décalage, $1F12/$1F16/$1F18/$1F26/$1F28 temp, $1F14 colonnes
      prêtes, $1F1A-$1F1C tuiles à envoyer, $1F20 mot de tilemap de la tuile 0,
      $1F22 VRAM (mot) de la tuile 0, $1F24 tilemap déplacée."""
    # =========================================================================
    # Points d'accroche dans le code du jeu
    # =========================================================================

    # --- VWF : accroches

    a.org(0x01D000)  # écriture d'un caractère normal dans la tilemap
    a.JSL("VWF_Glyph")  # "Original 9F00307E E8 A924 9F00307E"
    a.BRA_raw(0x05)  # -> $01D00B

    # CORRECTION (11/12) : les textes inseres ([Valeur] F8, [Nom] FB, [Ennemi] FA...) sont recopies en $7E:1600 puis
    # ecrits un caractere a la fois par la routine $01:CEC6, en largeur fixe, sans passer par $01:D000. La VWF
    # n'avancait donc pas pendant ces caracteres : le texte suivant etait dessine par-dessus (ex. M365 « Vous obtenez
    # 40 zenis » : le 40 disparaissait aussitot). Memes octets qu'en $01:D000 -> meme accroche VWF_Glyph.
    a.org(0x01CEDB)  # caractère d'un texte inséré ($1600) dans la tilemap
    a.JSL("VWF_Glyph")  # "Original 9F00307E E8 A924 9F00307E"
    a.BRA_raw(0x05)  # -> $01CEE6

    a.org(0x01CFBD)  # caractère $01 (espace)
    a.JSL("VWF_Space")  # "Original E8 220BD001"
    a.NOP()

    a.org(0x01D07C)  # icônes $C8-$CC ($CC = !)
    a.JML("VWF_Icon")  # "Original DA 38 E9C8"

    a.org(0x01D013)  # code FC = symbole [Z] (tuile $132), écrit à la position fixe (6/12 : décalé en VWF)
    a.JML("VWF_ZIcon")  # "Original C220 A93225"

    a.org(0x01D03F)  # fin de texte : position de la flèche
    a.JSL("VWF_Cur1")  # "Original 8E2807 ADD101"
    a.NOP()
    a.NOP()

    a.org(0x01D053)  # nouveau cadre : position de la flèche
    a.JSL("VWF_Cur2")  # "Original 8E2807 EE1D07"
    a.NOP()
    a.NOP()

    a.org(0x008380)  # file DMA (NMI) : adresse VRAM de destination
    a.JSL("VWF_Remap")  # "Original BD0108 8D1621"
    a.NOP()
    a.NOP()

    # --- écrans où BG3 utilise la tilemap $2C00 : on la déplace en $6C00 ---
    a.org(0x008EE5)
    a.JSL("VWF_BG3Move")  # "Original A92C 8D0921"
    a.NOP()
    a.org(0x009494)
    a.JSL("VWF_BG3Move")
    a.NOP()
    a.org(0x02F022)
    a.JSL("VWF_BG3Move")
    a.NOP()
    a.org(0x04D893)
    a.JSL("VWF_BG3Move")
    a.NOP()

    a.org(0x049B0C)  # chargeur de registres PPU des scènes
    a.JSL("VWF_RegHook")  # "Original B700 8D2C21"
    a.NOP()

    # --- autres écrans : on désactive la VWF ---
    a.org(0x00A44E)
    a.JSL("VWF_BG3_70")  # "Original A970 8D0921"
    a.NOP()
    a.org(0x00A950)
    a.JSL("VWF_BG3_6E")  # "Original A96E 8D0921"
    a.NOP()
    a.org(0x00B71C)
    a.JSL("VWF_BG3_69")  # "Original A969 8D0921"
    a.NOP()
    a.org(0x00B91A)
    a.JSL("VWF_BG3_74")  # "Original A974 8D0921"
    a.NOP()
    a.org(0x058021)
    a.JSL("VWF_BG3_X7369")  # "Original A26973 8E0921"
    a.NOP()
    a.NOP()
    a.org(0x05F855)  # 0x05F856 dans dbz_fr.py = decale d'un octet (bug corrige)
    a.JSL("VWF_BG3_Y7068")  # "Original A06870 8C0921"
    a.NOP()
    a.NOP()

    # =========================================================================
    # Nouveau code (banque $38 = adresse PC 0x1C0000)
    # =========================================================================

    # --- VWF : code

    a.org(0x388000)

    #----------------------------------------------------------------------
    # Réglage de BG3 (tilemap)
    #----------------------------------------------------------------------
    a.label("VWF_BG3Move")  # remplace "LDA #$2C / STA $2109" (BG3 chr = $02)
    a.PHP()
    a.REP(0x30)
    a.LDA(IMM16(0x022C))
    a.JSR("VWF_Config")
    a.SEP(0x20)
    a.STA(ABS(0x2109))
    a.PLP()
    a.RTL()

    # Chargeur générique de registres PPU ($04:9AF1) : après $2107-$210C
    a.label("VWF_RegHook")  # remplace "LDA [$00],Y / STA $212C"
    a.PHP()
    a.REP(0x30)
    a.PHY()
    a.DEY()
    a.DEY()
    a.DEY()
    a.DEY()
    a.LDA(INDLY(0x00))  # octet bas = $2109
    a.AND(IMM16(0x00FF))
    a.STA(LONG(0x7E1F12))
    a.INY()
    a.INY()
    a.INY()
    a.LDA(INDLY(0x00))  # octet bas = $210C
    a.XBA()
    a.AND(IMM16(0xFF00))
    a.ORA(LONG(0x7E1F12))
    a.JSR("VWF_Config")
    a.SEP(0x20)
    a.STA(ABS(0x2109))
    a.REP(0x30)
    a.PLY()
    a.PLP()
    a.LDA(INDLY(0x00))  # code d'origine
    a.STA(ABS(0x212C))
    a.RTL()

    #----------------------------------------------------------------------
    # Choix de la configuration VWF selon BG3SC ($2109) et BG34NBA ($210C)
    # Entrée : A 16 bits = $210C:$2109   Sortie : A = valeur à écrire en $2109
    # $210C=$02 / $2109=$2C : carte, menus -> tilemap déplacée en $6C00,
    # tuiles VWF $180-$1FF (VRAM mot $2C00)
    # $210C=$04 / $2109=$5C : scènes (mode 7) -> tuiles VWF $200-$27F
    # (VRAM mot $5000 = octet $A000, libre)
    # autres                : VWF désactivée
    #----------------------------------------------------------------------
    a.label("VWF_Config")
    a.PHA()
    a.AND(IMM16(0x0FFF))
    a.CMP(IMM16(0x022C))
    a.BEQ("Cfg_Field")
    a.CMP(IMM16(0x045C))
    a.BEQ("Cfg_Scene")
    a.LDA(IMM16(0x0000))
    a.STA(LONG(0x7E1F00))
    a.STA(LONG(0x7E1F24))
    a.PLA()
    a.RTS()
    a.label("Cfg_Field")
    a.LDA(IMM16(0x0001))
    a.STA(LONG(0x7E1F24))  # renvoi $2C00 -> $6C00 actif
    a.LDA(IMM16(0x2580))
    a.STA(LONG(0x7E1F20))  # mot de tilemap de la tuile VWF n° 0
    a.LDA(IMM16(0x2C00))
    a.STA(LONG(0x7E1F22))  # adresse VRAM (mot) de la tuile VWF n° 0
    a.JSR("Cfg_Reset")
    a.PLA()
    a.LDA(IMM16(0x006C))  # tilemap BG3 déplacée en $6C00 (mot) = VRAM $D800
    a.RTS()
    a.label("Cfg_Scene")
    a.LDA(IMM16(0x0000))
    a.STA(LONG(0x7E1F24))
    a.LDA(IMM16(0x2600))
    a.STA(LONG(0x7E1F20))
    a.LDA(IMM16(0x5000))
    a.STA(LONG(0x7E1F22))
    a.JSR("Cfg_Reset")
    a.PLA()
    a.LDA(IMM16(0x005C))  # tilemap BG3 inchangée
    a.RTS()
    a.label("Cfg_Reset")
    a.LDA(IMM16(0xC35A))
    a.STA(LONG(0x7E1F00))
    a.LDA(IMM16(TUILE_MIN))
    a.STA(LONG(0x7E1F08))
    a.LDA(IMM16(0x0000))
    a.STA(LONG(0x7E1F14))
    a.STA(LONG(0x7E1F0A))  # entrée DMA en attente : aucune
    a.STA(LONG(0x7E1F30))  # (essai) entrée tilemap en attente : aucune
    a.LDA(IMM16(0xFFFF))
    a.STA(LONG(0x7E1F2A))  # (vwf.py) derniere ligne vue : aucune
    a.RTS()

    a.label("VWF_Off")
    a.PHP()
    a.REP(0x20)
    a.LDA(IMM16(0x0000))
    a.STA(LONG(0x7E1F00))
    a.STA(LONG(0x7E1F24))
    a.PLP()
    a.RTL()

    a.label("VWF_BG3_70")
    a.JSL("VWF_Off")
    a.LDA(IMM8(0x70))
    a.STA(ABS(0x2109))
    a.RTL()
    a.label("VWF_BG3_6E")
    a.JSL("VWF_Off")
    a.LDA(IMM8(0x6E))
    a.STA(ABS(0x2109))
    a.RTL()
    a.label("VWF_BG3_69")
    a.JSL("VWF_Off")
    a.LDA(IMM8(0x69))
    a.STA(ABS(0x2109))
    a.RTL()
    a.label("VWF_BG3_74")
    a.JSL("VWF_Off")
    a.LDA(IMM8(0x74))
    a.STA(ABS(0x2109))
    a.RTL()
    a.label("VWF_BG3_X7369")
    a.JSL("VWF_Off")
    a.LDX(IMM16(0x7369))
    a.STX(ABS(0x2109))
    a.RTL()
    a.label("VWF_BG3_Y7068")
    a.JSL("VWF_Off")
    a.LDY(IMM16(0x7068))
    a.STY(ABS(0x2109))
    a.RTL()

    #----------------------------------------------------------------------
    # NMI : les envois vers l'ancienne tilemap ($2C00-$2FFF) vont en $6C00-$6FFF
    # (sauf nos propres tuiles VWF, qui viennent de la copie $1700-$1EFF)
    # Entrée : A 16 bits, X = index dans la file $0800
    #----------------------------------------------------------------------
    a.label("VWF_Remap")
    a.LDA(ABSX(0x0801))
    a.PHA()
    a.LDA(LONG(0x7E1F24))
    a.BEQ("Remap_Keep")
    a.LDA(SR(0x01))
    a.CMP(IMM16(0x2C00))
    a.BCC("Remap_Keep")
    a.CMP(IMM16(0x3000))
    a.BCS("Remap_Keep")
    a.LDA(ABSX(0x0803))
    a.CMP(IMM16(0x1700))
    a.BCC("Remap_Move")
    a.CMP(IMM16(0x1F00))
    a.BCC("Remap_Keep")
    a.label("Remap_Move")
    a.PLA()
    a.CLC()
    a.ADC(IMM16(0x4000))  # $2C00-$2FFF -> $6C00-$6FFF
    a.STA(ABS(0x2116))
    a.RTL()
    a.label("Remap_Keep")
    a.PLA()
    a.STA(ABS(0x2116))
    a.RTL()

    #----------------------------------------------------------------------
    # Caractère normal (appelé en $01D000)
    # Entrée : A 8 bits = code, X = position dans la tilemap ($7E3000)
    #----------------------------------------------------------------------
    a.label("VWF_Glyph")
    a.PHP()
    a.REP(0x20)
    a.PHA()
    a.LDA(ABS(0x1F00))
    a.CMP(IMM16(0xC35A))
    a.BEQ("Glyph_On")
    a.PLA()
    a.PLP()
    a.STA(LONGX(0x7E3000))  # comportement d'origine
    a.INX()
    a.LDA(IMM8(0x24))
    a.STA(LONGX(0x7E3000))
    a.RTL()
    a.label("Glyph_On")
    a.PLA()
    a.REP(0x30)
    a.AND(IMM16(0x00FF))
    a.PHX()
    a.PHY()
    a.STA(ABS(0x1F0C))
    a.JSR("VWF_LineCheck")
    a.JSR("VWF_Draw")
    a.PLY()
    a.PLX()
    a.INX()
    a.PLP()
    a.RTL()

    #----------------------------------------------------------------------
    # Espace (appelé en $01CFBD, remplace "INX / JSL $01D00B")
    #----------------------------------------------------------------------
    a.label("VWF_Space")
    a.PHP()
    a.REP(0x30)
    a.PHA()
    a.LDA(ABS(0x1F00))
    a.CMP(IMM16(0xC35A))
    a.BNE("Space_Orig")
    a.PHX()
    a.PHY()
    a.JSR("VWF_LineCheck")
    a.LDA(LONG("VWF_Width", 1))
    a.AND(IMM16(0x00FF))
    a.CLC()
    a.ADC(ABS(0x1F02))
    a.STA(ABS(0x1F02))
    a.PLY()
    a.PLX()
    a.label("Space_Orig")
    a.PLA()
    a.PLP()
    a.INX()
    a.INX()
    a.INC(ABS(0x071D))
    a.INC(ABS(0x071F))
    a.RTL()

    #----------------------------------------------------------------------
    # Icônes $C8-$CC (JML depuis $01D07C) ; $CC = « ! » dessiné en VWF
    #----------------------------------------------------------------------
    a.label("VWF_Icon")
    a.PHP()
    a.REP(0x20)
    a.PHA()
    a.LDA(ABS(0x1F00))
    a.CMP(IMM16(0xC35A))
    a.BEQ("Icon_On")
    a.PLA()
    a.PLP()
    a.PHX()  # code d'origine
    a.SEC()
    a.SBC(IMM8(0xC8))
    a.JML(0x01D080)
    a.label("Icon_On")
    a.PLA()
    a.REP(0x30)
    a.AND(IMM16(0x00FF))
    a.PHX()
    a.PHY()
    a.STA(ABS(0x1F0C))
    a.JSR("VWF_LineCheck")
    a.LDA(ABS(0x1F0C))
    a.CMP(IMM16(0x00CC))
    a.BEQ("Icon_Draw")
    a.SEC()
    a.SBC(IMM16(0x00C8))
    a.ASL()
    a.TAX()
    a.LDA(LONGX(0x01D097))  # mot de tilemap d'origine de l'icône
    a.STA(ABS(0x1F0C))
    a.label("Icon_Draw")
    a.JSR("VWF_Draw")
    a.PLY()
    a.PLX()
    a.PLP()
    a.JML(0x01D00B)

    #----------------------------------------------------------------------
    # Symbole [Z] (code FC, JML depuis $01D013) : en VWF, posé à la suite du texte
    # (case suivante) comme les autres icônes, au lieu de sa position en largeur fixe.
    #----------------------------------------------------------------------
    a.label("VWF_ZIcon")
    a.PHP()
    a.REP(0x30)
    a.LDA(ABS(0x1F00))
    a.CMP(IMM16(0xC35A))
    a.BEQ("ZIcon_On")
    a.LDA(IMM16(0x2532))  # code d'origine
    a.STA(LONGX(0x7E3000))
    a.PLP()
    a.INX()
    a.JML(0x01D00B)
    a.label("ZIcon_On")
    a.PHX()
    a.PHY()
    a.JSR("VWF_LineCheck")
    a.LDA(IMM16(0x2532))  # mot de tilemap d'origine du symbole
    a.STA(ABS(0x1F0C))
    a.JSR("VWF_Draw")
    a.PLY()
    a.PLX()
    a.PLP()
    a.INX()
    a.JML(0x01D00B)

    #----------------------------------------------------------------------
    # Flèche de fin de texte / de cadre : la placer juste après le texte VWF
    #----------------------------------------------------------------------
    a.label("VWF_Cur1")
    a.JSR("VWF_CurX")
    a.STX(ABS(0x0728))
    a.LDA(ABS(0x01D1))
    a.RTL()
    a.label("VWF_Cur2")
    a.JSR("VWF_CurX")
    a.STX(ABS(0x0728))
    a.INC(ABS(0x071D))
    a.RTL()

    a.label("VWF_CurX")
    a.PHP()
    a.REP(0x30)
    a.PHA()
    a.LDA(IMM16(0xFFFF))
    a.STA(ABS(0x1F2A))  # (vwf.py) la ligne suivante sera une nouvelle ligne
    a.LDA(ABS(0x1F00))
    a.CMP(IMM16(0xC35A))
    a.BNE("CurX_End")
    a.LDA(ABS(0x071F))
    a.AND(IMM16(0x00FF))
    a.BEQ("CurX_End")
    a.LDA(ABS(0x1F02))
    a.CLC()
    a.ADC(IMM16(0x0007))
    a.LSR()
    a.LSR()
    a.LSR()
    a.ASL()
    a.CLC()
    a.ADC(ABS(0x1F04))
    a.TAX()
    a.label("CurX_End")
    a.PLA()
    a.PLP()
    a.RTS()

    #----------------------------------------------------------------------
    # Début de ligne ? ($071F = colonne = 0) -> on réinitialise la ligne
    # Entrée : X = position tilemap (A/X/Y 16 bits)
    #----------------------------------------------------------------------
    # CORRECTION (vwf.py) : apres un code locuteur F4xx, le jeu a deja fait INC $071F (routine $01:D293 ->
    # JMP $D00C), donc la 1re lettre de la ligne arrive avec $071F = 1 et dbz_fr.py ne voyait pas le debut
    # de ligne (1re ligne dessinee avec la position de la page precedente, puis effacee). On detecte donc
    # aussi un changement de ligne ($071E different de $1F2A) ou un nouveau message ($071D, position dans
    # le message, inferieure a $1F2C). $1F2A = $FFFF force la detection (fin de cadre / de message).
    a.label("VWF_LineCheck")
    a.LDA(ABS(0x071F))
    a.AND(IMM16(0x00FF))
    a.BEQ("Line_New")
    a.LDA(ABS(0x071E))
    a.AND(IMM16(0x00FF))
    a.CMP(ABS(0x1F2A))
    a.BNE("Line_New")
    a.LDA(ABS(0x071D))
    a.AND(IMM16(0x00FF))
    a.CMP(ABS(0x1F2C))
    a.BCC("Line_New")
    a.STA(ABS(0x1F2C))
    a.RTS()
    a.label("Line_New")
    a.LDA(ABS(0x071E))
    a.AND(IMM16(0x00FF))
    a.STA(ABS(0x1F2A))
    a.LDA(ABS(0x071D))
    a.AND(IMM16(0x00FF))
    a.STA(ABS(0x1F2C))
    a.STX(ABS(0x1F04))  # début de ligne dans la tilemap
    a.LDA(IMM16(0x0001))
    a.STA(ABS(0x1F02))  # 1 pixel de marge
    a.STZ(ABS(0x1F14))  # aucune tuile préparée dans cette ligne
    a.LDA(ABS(0x071E))
    a.AND(IMM16(0x00FF))
    a.BEQ("Line_First")  # 1re ligne du cadre -> tuile 0
    a.LDA(ABS(0x1F08))
    a.CMP(IMM16(0x0065))  # plus assez de place -> on recommence à 0
    a.BCC("Line_Slot")
    a.label("Line_First")
    # CORRECTION (8/12) : un message dans une boite du HAUT de l'ecran (ex. carte Lunch en combat, boite de 2 lignes
    # au-dessus de la description) repartait de la tuile TUILE_MIN et ecrasait les tuiles de la description du bas,
    # toujours affichee. 1re ligne en haut de l'ecran (rangee < 12) -> tuiles a partir de TUILE_HAUT.
    a.TXA()
    a.CMP(IMM16(0x0300))  # X = 2*(rangee*32+colonne) : rangee 12
    a.BCS("Line_Bas")
    a.LDA(IMM16(TUILE_HAUT))
    a.BRA("Line_Slot")
    a.label("Line_Bas")
    a.LDA(IMM16(TUILE_MIN))
    a.label("Line_Slot")
    a.STA(ABS(0x1F06))
    a.STA(ABS(0x1F08))
    a.label("Line_End")
    a.RTS()

    #----------------------------------------------------------------------
    # Prépare (vide) la tuile de la colonne A si elle ne l'est pas encore
    #----------------------------------------------------------------------
    a.label("VWF_InitCol")
    a.CMP(ABS(0x1F14))
    a.BCC("Init_Done")  # déjà prête
    a.PHA()
    a.INC()
    a.STA(ABS(0x1F14))
    a.PLA()
    a.CLC()
    a.ADC(ABS(0x1F06))
    a.AND(IMM16(0x007F))
    a.ASL()
    a.ASL()
    a.ASL()
    a.ASL()
    a.TAX()  # X = n° de tuile * 16
    a.LDY(IMM16(0x0008))
    a.label("Init_Loop")
    a.LDA(IMM16(0x00FF))  # plan 0 = 1, plan 1 = 0 (couleur 1 = fond)
    a.STA(ABSX(0x1700))
    a.INX()
    a.INX()
    a.DEY()
    a.BNE("Init_Loop")
    a.label("Init_Done")
    a.RTS()

    #----------------------------------------------------------------------
    # Dessine le caractère $1F0C à la position $1F02 (A/X/Y 16 bits)
    #----------------------------------------------------------------------
    a.label("VWF_Draw")
    a.LDA(ABS(0x1F0C))
    a.CMP(IMM16(0x0100))
    a.BCS("Draw_Fixed")  # mot de tilemap complet (icône)
    a.TAX()
    a.LDA(LONGX("VWF_Width"))
    a.AND(IMM16(0x00FF))
    a.BNE("Draw_Vwf")
    a.label("Draw_Fixed")
    a.JMP("VWF_Fixed")
    a.label("Draw_Vwf")
    a.STA(ABS(0x1F12))  # largeur
    a.LDA(ABS(0x1F02))
    a.LSR()
    a.LSR()
    a.LSR()
    a.CMP(IMM16(0x001A))  # 26 colonnes max : au-delà on ne dessine plus
    a.BCC("Draw_ColOk")
    a.RTS()
    a.label("Draw_ColOk")
    a.STA(ABS(0x1F0E))  # colonne
    a.JSR("VWF_InitCol")
    a.LDA(ABS(0x1F0E))
    a.INC()
    a.JSR("VWF_InitCol")  # + colonne suivante
    a.LDA(ABS(0x1F02))
    a.AND(IMM16(0x0007))
    a.STA(ABS(0x1F10))  # décalage
    a.CLC()
    a.LDA(ABS(0x1F02))
    a.ADC(ABS(0x1F12))
    a.STA(ABS(0x1F02))  # avance
    a.LDA(ABS(0x1F0C))
    a.ASL()
    a.ASL()
    a.ASL()
    a.ASL()
    a.STA(ABS(0x1F18))  # index dans la police (16 octets par code)
    # --- n° de la tuile VWF de la colonne
    a.LDA(ABS(0x1F06))
    a.CLC()
    a.ADC(ABS(0x1F0E))
    a.AND(IMM16(0x007F))
    a.STA(ABS(0x1F12))  # tuile (0-127)
    a.ASL()
    a.ASL()
    a.ASL()
    a.ASL()
    a.TAY()  # Y = tuile * 16 (tuile suivante = Y + 16)
    a.LDA(IMM16(0x0008))
    a.STA(ABS(0x1F16))
    a.label("Draw_Row")
    a.LDX(ABS(0x1F18))
    a.LDA(LONGX("VWF_Font"))  # plan 1 : pixels à allumer
    a.AND(IMM16(0x00FF))
    a.XBA()
    a.LDX(ABS(0x1F10))
    a.BEQ("Draw_NoShift")
    a.label("Draw_Shift")
    a.LSR()
    a.DEX()
    a.BNE("Draw_Shift")
    a.label("Draw_NoShift")
    a.SEP(0x20)
    a.ORA(ABSY(0x1711))  # octet bas -> tuile suivante
    a.STA(ABSY(0x1711))
    a.XBA()
    a.ORA(ABSY(0x1701))  # octet haut -> tuile courante
    a.STA(ABSY(0x1701))
    a.REP(0x20)
    a.LDX(ABS(0x1F18))
    a.LDA(LONGX("VWF_Font", 8))  # plan 0 : pixels à effacer
    a.AND(IMM16(0x00FF))
    a.XBA()
    a.LDX(ABS(0x1F10))
    a.BEQ("Draw_NoShift0")
    a.label("Draw_Shift0")
    a.LSR()
    a.DEX()
    a.BNE("Draw_Shift0")
    a.label("Draw_NoShift0")
    a.EOR(IMM16(0xFFFF))
    a.SEP(0x20)
    a.AND(ABSY(0x1710))
    a.STA(ABSY(0x1710))
    a.XBA()
    a.AND(ABSY(0x1700))
    a.STA(ABSY(0x1700))
    a.REP(0x20)
    a.INC(ABS(0x1F18))
    a.INY()
    a.INY()
    a.DEC(ABS(0x1F16))
    a.BNE("Draw_Row")

    # --- prochaine tuile libre
    a.LDA(ABS(0x1F06))
    a.CLC()
    a.ADC(ABS(0x1F0E))
    a.INC()
    a.INC()
    a.CMP(ABS(0x1F08))
    a.BCC("Draw_NoMax")
    a.STA(ABS(0x1F08))
    a.label("Draw_NoMax")

    # --- tilemap : 2 colonnes
    a.LDA(ABS(0x1F0E))
    a.ASL()
    a.CLC()
    a.ADC(ABS(0x1F04))
    a.TAX()
    a.LDA(ABS(0x1F12))
    a.CLC()
    a.ADC(ABS(0x1F20))  # tuile VWF n, palette 1, priorité
    a.STA(LONGX(0x7E3000))
    a.INC()
    a.STA(LONGX(0x7E3002))

    # --- envoi en VRAM des tuiles $1F12 et suivante
    a.LDA(ABS(0x1F12))
    a.JMP("VWF_Queue")

    #----------------------------------------------------------------------
    # Envoi en VRAM des tuiles A et A+1 par la file DMA du jeu ($0800).
    # Une seule entrée par image : si notre entrée précédente n'a pas encore
    # été traitée par la NMI, on l'agrandit au lieu d'en ajouter une autre.
    #----------------------------------------------------------------------
    a.label("VWF_Queue")
    a.STA(ABS(0x1F26))  # 1re tuile
    a.INC()
    a.STA(ABS(0x1F28))  # dernière tuile
    a.LDX(ABS(0x1F0A))  # notre entrée en attente ?
    a.SEP(0x20)
    a.LDA(ABSX(0x0800))
    a.REP(0x20)
    a.BPL("Queue_New")
    a.LDA(ABSX(0x0803))
    a.CMP(IMM16(0x1700))
    a.BCC("Queue_New")
    a.CMP(IMM16(0x1F00))
    a.BCS("Queue_New")
    a.LDA(ABS(0x1F1A))  # oui : on élargit [min, max]
    a.CMP(ABS(0x1F26))
    a.BCC("Queue_KeepMin")
    a.LDA(ABS(0x1F26))
    a.STA(ABS(0x1F1A))
    a.label("Queue_KeepMin")
    a.LDA(ABS(0x1F28))
    a.CMP(ABS(0x1F1C))
    a.BCC("Queue_Fill")
    a.STA(ABS(0x1F1C))
    a.BRA("Queue_Fill")
    a.label("Queue_New")
    a.SEP(0x20)
    a.JSL(0x008711)  # X = place libre dans la file
    a.JSL(0x008724)
    a.REP(0x20)
    a.STX(ABS(0x1F0A))
    a.LDA(ABS(0x1F26))
    a.STA(ABS(0x1F1A))
    a.LDA(ABS(0x1F28))
    a.STA(ABS(0x1F1C))
    a.label("Queue_Fill")
    a.SEP(0x20)
    a.STZ(ABSX(0x0800))  # entrée suspendue pendant la mise à jour
    a.REP(0x20)
    a.LDA(ABS(0x1F1A))
    a.ASL()
    a.ASL()
    a.ASL()
    a.CLC()
    a.ADC(ABS(0x1F22))
    a.STA(ABSX(0x0801))  # VRAM (mot)
    a.LDA(ABS(0x1F1A))
    a.ASL()
    a.ASL()
    a.ASL()
    a.ASL()
    a.CLC()
    a.ADC(IMM16(0x1700))
    a.STA(ABSX(0x0803))  # source
    a.LDA(ABS(0x1F1C))
    a.SEC()
    a.SBC(ABS(0x1F1A))
    a.INC()
    a.ASL()
    a.ASL()
    a.ASL()
    a.ASL()
    a.STA(ABSX(0x0806))  # taille
    a.SEP(0x20)
    a.LDA(IMM8(0x7E))
    a.STA(ABSX(0x0805))
    a.LDA(IMM8(0x80))
    a.STA(ABSX(0x0800))  # entrée valide (en dernier)
    a.REP(0x20)
    a.JMP("VWF_QueueMap")

    #----------------------------------------------------------------------
    # ESSAI (8/12) : la ligne de tilemap de la ligne en cours part en VRAM dans la MEME image que ses tuiles.
    # Avant : les tuiles arrivaient tout de suite, la tilemap 5 images plus tard (envoi du jeu) -> pendant ce temps
    # l'ancienne tilemap montrait les nouvelles lettres decalees (ecran des cartes, description qui change).
    # Seulement carte/menus ($1F24 <> 0 : tilemap $2C00 du jeu, renvoyee en $6C00 par VWF_Remap).
    # RAM : $1F30 = entree de file reservee, $1F32 = debut de rangee (octets) dans $7E:3000.
    # (v2) on envoie 7 rangees a partir de la ligne en cours (cas d'une description plus courte que la precedente).
    #----------------------------------------------------------------------
    a.label("VWF_QueueMap")
    a.LDA(ABS(0x1F24))
    a.BEQ("QM_End")
    a.LDA(ABS(0x1F04))
    a.AND(IMM16(0xFFC0))
    a.STA(ABS(0x1F32))
    a.LDX(ABS(0x1F30))
    a.SEP(0x20)
    a.LDA(ABSX(0x0800))
    a.REP(0x20)
    a.BPL("QM_New")
    a.LDA(ABSX(0x0803))
    a.SEC()
    a.SBC(IMM16(0x3000))
    a.CMP(ABS(0x1F32))
    a.BEQ("QM_End")
    a.label("QM_New")
    a.SEP(0x20)
    a.JSL(0x008711)  # X = place libre dans la file
    a.JSL(0x008724)
    a.REP(0x20)
    a.STX(ABS(0x1F30))
    a.SEP(0x20)
    a.STZ(ABSX(0x0800))
    a.REP(0x20)
    a.LDA(ABS(0x1F32))
    a.LSR()
    a.CLC()
    a.ADC(IMM16(0x2C00))
    a.STA(ABSX(0x0801))  # VRAM (mot) de la rangee dans la tilemap $2C00 (-> $6C00)
    a.LDA(ABS(0x1F32))
    a.CLC()
    a.ADC(IMM16(0x3000))
    a.STA(ABSX(0x0803))  # source $7E:3000 + rangee
    # 7 rangees a partir de la ligne en cours (ligne + les suivantes, meme effacees : description de 3 lignes
    # remplacee par une de 2 -> la 3e rangee, videe, part aussi), sans depasser la fin du tampon ($0800 octets)
    a.LDA(IMM16(0x0800))
    a.SEC()
    a.SBC(ABS(0x1F32))
    a.CMP(IMM16(0x01C0))
    a.BCC("QM_Size")
    a.LDA(IMM16(0x01C0))
    a.label("QM_Size")
    a.STA(ABSX(0x0806))
    a.SEP(0x20)
    a.LDA(IMM8(0x7E))
    a.STA(ABSX(0x0805))
    a.LDA(IMM8(0x80))
    a.STA(ABSX(0x0800))
    a.REP(0x20)
    a.label("QM_End")
    a.RTS()

    #----------------------------------------------------------------------
    # Caractère non VWF : case fixe de 8 pixels alignée sur une tuile
    #----------------------------------------------------------------------
    a.label("VWF_Fixed")
    a.LDA(ABS(0x1F02))
    a.CLC()
    a.ADC(IMM16(0x0007))
    a.LSR()
    a.LSR()
    a.LSR()
    a.STA(ABS(0x1F0E))
    a.ASL()
    a.CLC()
    a.ADC(ABS(0x1F04))
    a.TAX()
    a.LDA(ABS(0x1F0C))
    a.CMP(IMM16(0x0100))
    a.BCS("Fixed_Word")
    a.ORA(IMM16(0x2400))
    a.label("Fixed_Word")
    a.STA(LONGX(0x7E3000))
    a.LDA(ABS(0x1F0E))
    a.INC()
    a.STA(ABS(0x1F14))  # colonnes déjà occupées
    a.ASL()
    a.ASL()
    a.ASL()
    a.STA(ABS(0x1F02))
    a.RTS()

    # =========================================================================
    # Données
    # =========================================================================

    a.label("VWF_Font")
    a.data(vwf_font)

    a.label("VWF_Width")
    a.data(bytes(largeurs))



def appliquer(rom, police, reglages_chemin=os.path.join("blocs", "largeurs_vwf.txt")):
    """Ecrit la VWF dans rom (2 Mo). Renvoie (message, fonction de verification)."""
    if len(rom) < ZONE_FIN:
        raise ValueError("ROM de 2 Mo attendue")
    if any(b != 0xFF for b in rom[ZONE:ZONE_FIN]):
        raise ValueError(f"zone 0x{ZONE:X}-0x{ZONE_FIN - 1:X} (banque $38) déjà utilisée")
    for adr, orig in ACCROCHES.items():
        o = lorom(adr)
        if bytes(rom[o:o + len(orig)]) != orig:
            raise ValueError(f"accroche ${adr >> 16:02X}:{adr & 0xFFFF:04X} : {bytes(rom[o:o + len(orig)]).hex(' ').upper()}"
                             f" au lieu de {orig.hex(' ').upper()} (code du jeu déjà modifié ?)")
    larg = calculer_largeurs(police, lire_reglages(reglages_chemin))
    a = Asm(rom)
    vwf(a, police_vwf(police), larg)
    a.finir()
    fin = lorom(a.pc)
    avant = bytes(rom)

    def verif(back):
        return bytes(back[ZONE:fin]) == avant[ZONE:fin] and all(
            bytes(back[lorom(x):lorom(x) + 4]) == avant[lorom(x):lorom(x) + 4] for x in ACCROCHES)
    return (f"VWF : code + police + largeurs = {fin - ZONE} octets en 0x{ZONE:X} (banque $38), "
            f"{len(ACCROCHES)} accroches dans le code du jeu.", verif)


# Octets d'origine a chaque accroche (verifies avant d'ecrire)
ACCROCHES = {
    0x01D000: bytes.fromhex("9F00307E E8 A924 9F00307E"),
    0x01CEDB: bytes.fromhex("9F00307E E8 A924 9F00307E"), 0x01CFBD: bytes.fromhex("E8 220BD001"),
    0x01D07C: bytes.fromhex("DA 38 E9C8"), 0x01D03F: bytes.fromhex("8E2807 ADD101"),
    0x01D053: bytes.fromhex("8E2807 EE1D07"), 0x008380: bytes.fromhex("BD0108 8D1621"),
    0x008EE5: bytes.fromhex("A92C 8D0921"), 0x009494: bytes.fromhex("A92C 8D0921"),
    0x02F022: bytes.fromhex("A92C 8D0921"), 0x04D893: bytes.fromhex("A92C 8D0921"),
    0x049B0C: bytes.fromhex("B700 8D2C21"), 0x00A44E: bytes.fromhex("A970 8D0921"),
    0x00A950: bytes.fromhex("A96E 8D0921"), 0x00B71C: bytes.fromhex("A969 8D0921"),
    0x00B91A: bytes.fromhex("A974 8D0921"), 0x058021: bytes.fromhex("A26973 8E0921"),
    0x05F855: bytes.fromhex("A06870 8C0921"), 0x01D013: bytes.fromhex("C220 A93225"),
}


def main():
    if len(sys.argv) >= 2 and sys.argv[1] == "largeurs":
        pol = open(sys.argv[2] if len(sys.argv) > 2 else "font_decompresse_fr_v2.bin", "rb").read()
        tbl = sys.argv[3] if len(sys.argv) > 3 else "table_fr.tbl"
        noms = {}
        for ligne in open(tbl, encoding="utf-8", errors="replace"):
            if "=" in ligne and len(ligne.split("=")[0].strip()) == 2:
                k, v = ligne.rstrip("\n").split("=", 1)
                try:
                    noms[int(k, 16)] = v
                except ValueError:
                    pass
        larg = calculer_largeurs(pol, lire_reglages(os.path.join("blocs", "largeurs_vwf.txt")))
        for c in range(256):
            if larg[c]:
                print(f"{c:02X} {noms.get(c, '?'):>6} {larg[c]}")
    else:
        print(__doc__)


if __name__ == "__main__":
    main()
