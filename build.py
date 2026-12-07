#!/usr/bin/env python3
"""build.py - Construit la ROM de test/finale a partir d'un script de dialogues.

Usage : py build.py ROM.sfc TABLE.tbl SCRIPT.txt [-o out/DBZ-FR.sfc] [--ref script/dialogues_jap.txt]
                    [--width 21] [--lines 5] [--max-bytes 32036] [--skip-check]
                    [--garder-ancien] [--font font_decompresse_fr_v2.bin] [--sans-police]
                    [--jap-table ma_table.tbl]
                    [--script2 script/dialogues2_fr.txt] [--ref2 script/dialogues2_jap.txt]
                    [--sans-bloc2] [--garder-ancien2]
                    [--intro script/intro_fr.txt] [--police-intro blocs/police_intro_fr.bin] [--sans-intro]
                    [--sans-titre] [--sans-vwf]
                    [--cartes script/cartes_fr.txt] [--sans-cartes] [--garder-ancien-cartes]
                    [--menus script/menus_fr.txt] [--sans-menus]
                    [--ennemis script/ennemis_fr.txt] [--sans-ennemis]
                    [--persos script/persos_fr.txt] [--sans-persos]
                    [--attaques script/attaques_fr.txt] [--sans-attaques]

Necessite tbl.py, extract_dialogues.py, check.py, bloc2.py, lzss.py, intro.py, titre.py, vwf.py, cartes.py, menus.py, ennemis.py, persos.py et attaques.py dans le meme dossier. La ROM d'origine n'est jamais modifiee.

Etapes :
  1. verifie la ROM d'origine (1 048 576 octets, CRC32 ADE7B968) ;
  2. lance check.py sur le script (arret s'il y a des erreurs, sauf --skip-check) ; largeur des lignes en
     pixels (VWF), en glyphes avec --sans-vwf ;
  3. encode les messages, recalcule les 366 pointeurs, met table + textes en $20:8000 (0x100000) ;
  4. change l'octet de banque de l'entree 2 (0x38F1E) de $06 a $20 ;
  5. etend la ROM a 2 Mo, met a jour la taille dans l'en-tete et recalcule le checksum ;
  6. efface l'ancien bloc 0x30000-0x35108 (sauf --garder-ancien) ;
  6b. police : si font_decompresse_fr_v2.bin existe (ou --font), elle est compressee (lzss.py) et ecrite a
     0x40000 a la place de la police japonaise (refus si elle depasse la place du bloc d'origine) ;
     --sans-police garde la police japonaise ;
  7. cadre des dialogues elargi de 2 tuiles et decale d'une tuile a gauche (0x16112) : 21 glyphes par ligne.
  8. curseur de la boutique d'Uranai Baba (menu Achat/Vente, M043) decale d'une colonne a gauche (0xD608) : patch obligatoire.
  9. curseur du menu d'entrainement (Yamcha) : meme patch, valeur d'origine conservee, reglable (0xD54D).
  9b. cadres des menus de la carte (table des cadres 0x160F2, 4 octets : largeur, hauteur, position) : menu
     principal 8 -> 12 cases, sous-menu de la derniere option 10 -> 21 cases (CADRES_MENUS).
Avec le script japonais, le bloc construit doit etre IDENTIQUE a celui de la ROM d'origine.
 10. BLOC 2 (combat, objets, PNJ de la carte, menus, narration : 490 messages, 576 pointeurs) : table + textes
     recopies en $21:8000 (0x108000) ; les 7 entrees de sous-tables (table d'entrees 0x38F16, entrees 0,1,3-7)
     sont reecrites ; l'ancien bloc 0x38F2E-0x3D79D est efface (sauf --garder-ancien2). Script = --script2,
     sinon script/dialogues2_fr.txt, sinon script/dialogues2_jap.txt (texte japonais identique : test de
     deplacement seul). --sans-bloc2 : bloc 2 laisse en place.
 11. INTRO (texte defilant apres l'ecran-titre) : si script/intro_fr.txt existe (ou --intro), il est encode
     (32 lignes max, marge 6, 20 caracteres max par ligne), les lettres de la police FR sont copiees dans la
     police de l'intro (0x5F39, tuiles de l'ecran-titre protegees) -- OU, si blocs/police_intro_fr.bin existe
     (police de l'intro decompressee, editable), celle-ci est prise telle quelle --, texte et police recompresses et reinseres
     a leur place d'origine (0x7130 / 0x5F39), ou en 0x1D0000 s'ils ne tiennent plus (pointeurs modifies).
     Ignore si le build est en japonais ou sans police FR. --sans-intro : intro japonaise conservee.
 12. ECRAN-TITRE (titre.py) : si blocs/titre_jaune_fr.bmp (超サイヤ伝説) ou blocs/titre_roses_fr.bmp
     (boules roses) different du japonais, l'image est convertie en tuiles, recompressee et reinseree a sa
     place d'origine (0x56400 / 0x674A) ou en 0x1E0000 si elle ne tient plus (pointeur modifie).
     Images de depart : py titre.py extraire DBZ-RPG1-JAP.sfc blocs. --sans-titre : ecran-titre japonais.
 13. VWF (vwf.py, police a largeur variable des boites de texte en jeu, reprise de dbz_fr.py) : code + police
     VWF + largeurs en banque $38 (0x1C0000), 17 accroches dans le code du jeu. Largeurs calculees depuis la
     police FR (reglages a la main : blocs/largeurs_vwf.txt). Ignoree sans police FR ou en japonais.
     --sans-vwf : largeur fixe d'origine.
 14. NOMS DES CARTES (cartes.py, 40 noms, 10 glyphes max) : table + noms recopies en $22:8000 (0x110000),
     banque et adresse patchees aux 2 lectures ($01:C51B ecran des cartes, $01:D152 code [Carte] des dialogues),
     ancienne zone 0x130D9-0x13203 effacee (sauf --garder-ancien-cartes). Script = --cartes, sinon
     script/cartes_fr.txt (ignore si build en japonais), sinon script/cartes_jap.txt (deplacement seul).
     --sans-cartes : noms laisses en place.
     Ecran des cartes : cadres de la liste et en haut a droite elargis a 12 cases (portrait + Pt decales),
     description effacee sur 17 colonnes (cartes.py).
 15. MENUS (menus.py, 31 menus de texte, largeur fixe) : si script/menus_fr.txt existe (ou --menus), table + blocs
     recopies en $22:9000 (0x111000), lecture patchee en $00:9C75 ; ancienne zone laissee en place. Un menu
     identique a script/menus_jap.txt reste en japonais. Ignore si build en japonais. --sans-menus : menus d'origine.
 16. NOMS DES ENNEMIS (ennemis.py, 105 noms, 8 glyphes max) : si script/ennemis_fr.txt existe (ou --ennemis), table +
     noms recopies en $22:8400 (0x110400), lectures patchees ($01:BC4D affichage, $01:D145 code [Carte] des dialogues) ;
     ancienne zone laissee en place. Un nom identique a script/ennemis_jap.txt reste en japonais. --sans-ennemis.
 17. PERSONNAGES ET TEXTES COURTS (persos.py, 44 textes : noms 000-012, interface 013-043) : si script/persos_fr.txt
     existe (ou --persos), table + textes recopies en $22:A000 (0x112000), lecture patchee en $01:BC0D ; ancienne zone
     laissee en place. Un texte identique a script/persos_jap.txt reste en japonais. --sans-persos.
 18. ATTAQUES (attaques.py, 69 noms : attaques, entrainements) : si script/attaques_fr.txt existe (ou --attaques), table
     + noms recopies en $22:B000 (0x113000), lectures patchees ($03:86FB affichage, $01:D138 code [Carte] des
     dialogues) ; ancienne zone laissee en place. Un nom identique a script/attaques_jap.txt reste en japonais.
"""
import argparse
import os
import sys
import zlib

import bloc2
import cartes
import menus
import ennemis
import persos
import attaques
import intro
import titre
import vwf
from check import largeurs_vwf, run_checks
from extract_dialogues import END, N, PTR, parse_script, rebuild, untranslated
from lzss import compress, decompress
from tbl import Table

ROM_SIZE = 0x100000
ROM_CRC = 0xADE7B968
OUT_SIZE = 0x200000
BANK_BYTE = 0x38F1E          # octet de banque de l'entree 2 de la table d'entrees (dialogues)
NEW_BANK = 0x20              # $20:8000 = offset fichier 0x100000
DEST = NEW_BANK * 0x8000
BANK_SIZE = 0x8000
NEW_BANK2 = 0x21             # bloc 2 : $21:8000 = offset fichier 0x108000
DEST2 = NEW_BANK2 * 0x8000
FRAME = 0x16112              # cadre du script principal : largeur, hauteur, position (2 octets)
FRAME_OLD = bytes.fromhex("1C0C8404")
FRAME_NEW = bytes.fromhex("1E0C8204")

# --- CURSEUR DE LA BOUTIQUE D'URANAI BABA (menu Achat/Vente, message M043) ------------------------------------
# La fleche du curseur est une tuile de fond (BG3) ecrite dans le tampon tilemap WRAM $7E:3000 par la routine
# $01:D202. Sa position = $0728 + ligne*$80, et $0728 est fixe par "LDX #$0630" en $01:D607 (octets A2 30 06,
# offset ROM 0xD607), juste avant "JSL $01D54F". Decalage dans le tampon = 2*(ligne*32 + colonne) :
# $0630 = colonne de carte 24 (colonne de texte 15), $062E = colonne de carte 23 (colonne de texte 14).
# On decale d'une colonne a gauche pour que la fleche ne recouvre plus la 1re lettre de "Achat".
# Pour retoucher : changer CURSOR_NEW, octet du milieu : +2 = 1 colonne a droite, -2 = 1 colonne a gauche
# (ex. A2 30 06 = position d'origine, A2 2C 06 = 2 colonnes a gauche). Autres menus a curseur (M050 Oui/Non,
# M183 fusion) : meme routine $01D54F mais autres LDX ailleurs dans la ROM (patch_curseur.py liste les appels).
CURSOR = 0xD607
CURSOR_OLD = bytes.fromhex("A2 30 06 22 4F D5 01 AD 47 00 10 7A")   # LDX #$0630 + JSL $01D54F + LDA $0047 + BPL
CURSOR_NEW = bytes.fromhex("A2 2E 06")                               # LDX #$062E

# --- CURSEUR DU MENU D'ENTRAINEMENT (Yamcha, question "s'entrainer ?" avec options Oui/Non) -------------------
# Meme routine que la boutique mais autre entree : $01:D54C = "LDX #$0668" (octets A2 68 06, offset ROM 0xD54C,
# operande 0xD54D-0xD54E), qui tombe dans $01D54F (STX $0728), appel JSL $01D54C en $01:D57B.
# $0668 = ligne 25, colonne de carte 20 (colonne de texte 11) ; les options japonaises sont en colonne de texte 13,
# donc 1 colonne vide entre la fleche et le texte. Confirme en jeu (ROM de test decalee de +3 colonnes).
# VALEUR D'ORIGINE CONSERVEE pour l'instant. Pour decaler la fleche : A2 6A 06 = 1 colonne a droite,
# A2 66 06 = 1 colonne a gauche (chaque colonne = 2 sur l'octet du milieu). A regler quand ce texte sera traduit.
CURSOR_ENTR = 0xD54C
CURSOR_ENTR_OLD = bytes.fromhex("A2 68 06 8E 28 07")   # LDX #$0668 + STX $0728
CURSOR_ENTR_NEW = bytes.fromhex("A2 68 06")             # LDX #$0668 (valeur d'origine, inchangee)
# --- CADRES DES MENUS DE LA CARTE ------------------------------------------------------------------------------
# Table des cadres en $02:E0F2 (0x160F2), 4 octets par cadre : largeur, hauteur, position dans la tilemap (2 octets),
# numero du cadre = $0D66. Largeurs prises sur un modele de traduction (textes des menus a venir, largeur fixe).
# (offset, octets d'origine, octets nouveaux) ; ecran des cartes : voir cartes.py.
CADRES_MENUS = [
    (0x160F2, bytes.fromhex("08 0B 84 04"), bytes([0x0C])),   # cadre $00 : menu principal (Discuter...), col. 2-13
    (0x160F6, bytes.fromhex("0A 0C 54 04"), bytes([0x13])),   # cadre $01 : sous-menu de « Menu », col. 10-28 (caché par l'écran Statistiques, bord col. 29)
    (0x1611A, bytes.fromhex("08 08 44 05"), bytes([0x0B])),   # cadre $0A : menu en vol (Atterrir...), col. 2-12
    (0x1610E, bytes.fromhex("0C 06 9C 00"), bytes([0x12, 0x06, 0x8E, 0x00])),   # cadre $07 : « partie sauvegardée », col. 7-24, centré entre les portraits (texte M06 en col. 8)
    (0x161F2, bytes.fromhex("09 0C 62 04"), bytes([0x0E])),   # cadre $40 : choix du numéro de sauvegarde (M69), col. 17-30
    # Positions des curseurs des menus : table $02:E232 (0x16232), 3 octets par menu (même numéro que le cadre) :
    # nombre d'options, position u16 de la flèche dans la tilemap (2*(ligne*32+colonne)), 1 option toutes les 2 lignes.
    (0x162F2, bytes.fromhex("03 E8 05"), bytes([0x03, 0xEC, 0x05])),   # menu $40 (M69) : flèche col. 20 -> 22 (01/02/03 centrés)
    # Menu de combat (Combattre / Cartes / S'enfuir / Menu, M53 ; variantes à 3 options M66, M78) : cadres $22 et $37
    # élargis d'une colonne vers la gauche (col. 1-9 : 8 pixels du bord pour l'overscan, bord droit contre les cartes
    # comme le japonais), flèches et textes (col=3) décalés d'une colonne : 6 cases de texte au lieu de 5.
    (0x1617A, bytes.fromhex("08 0A C4 04"), bytes([0x09, 0x0A, 0xC2, 0x04])),   # cadre $22 (4 options), col. 1-9 (bord droit inchangé, touche les cartes)
    (0x161CE, bytes.fromhex("08 08 44 05"), bytes([0x09, 0x08, 0x42, 0x05])),   # cadre $37 (3 options), col. 1-9 (bord droit inchangé)
    (0x16298, bytes.fromhex("04 46 05"), bytes([0x04, 0x44, 0x05])),            # curseur $22 : col. 3 -> 2
    (0x162D7, bytes.fromhex("03 C6 05"), bytes([0x03, 0xC4, 0x05])),            # curseur $37 : col. 3 -> 2
    (0x1617E, bytes.fromhex("08 06 C4 05"), bytes([0x09, 0x06, 0xC2, 0x05])),   # cadre $23 (Manuel / Auto, M54) : col. 1-9
    (0x1629B, bytes.fromhex("02 46 06"), bytes([0x02, 0x44, 0x06])),            # curseur $23 : col. 3 -> 2
    (0x1612E, bytes.fromhex("1C 19 84 00"), bytes([0x1D, 0x19, 0x82, 0x00])),   # cadre $0F (écran des stats de l'équipe) : 28 -> 29 cases, col. 1-29 (recouvre le menu de combat en col. 1)
    (0x16132, bytes.fromhex("0C 12 84 00"), bytes([0x0D, 0x12, 0x82, 0x00])),   # cadre $10 (Statistiques d'un perso, cadre de gauche) : 12 -> 13 cases, col. 1-13 (aligné sur $0F)
    # Boîte « Sauvegarder ? » Oui / Non (cadre $06, texte persos 031 écrit par $01:A66C en col. 18) : cadre élargi de
    # 2 cases vers la GAUCHE (col. 15-29, bord droit d'origine) et question décalée de 2 colonnes (col. 16).
    (0x1610A, bytes.fromhex("0D 08 62 05"), bytes([0x0F, 0x08, 0x5E, 0x05])),   # cadre $06 : 13 -> 15 cases, col. 15-29
    (0xA66C, bytes.fromhex("A2 E4 05 A9 1F"), bytes([0xA2, 0xE0, 0x05])),       # « Sauvegarder ? » : col. 18 -> 16
    # Ecran de chargement : « Quel fichier ? » (persos 040, ecrit par $01:B351 en col. 18) dans le cadre $41 (col. 17-29) :
    # cadre elargi de 3 cases vers la GAUCHE (col. 14-29) et question decalee de 3 colonnes (col. 15).
    (0x161F6, bytes.fromhex("0D 04 A2 00"), bytes([0x10, 0x04, 0x9C, 0x00])),   # cadre $41 : 13 -> 16 cases, col. 14-29
    (0xB351, bytes.fromhex("A2 24 01 A9 28"), bytes([0xA2, 0x1E, 0x01])),       # « Quel fichier ? » : col. 18 -> 15
    # « Modifier l'ordre » (carte et combat) : liste de gauche (cadre $02, noms en col. 4, flèche col. 3) élargie d'une
    # case à GAUCHE (col. 1-10), noms et flèche décalés d'une colonne ; liste de droite (cadre $03, noms en col. 22)
    # élargie d'une case à DROITE (col. 20-29) : les noms de 7 lettres (Piccolo, Tenshin) ne touchent plus la bordure.
    (0x160FA, bytes.fromhex("09 94 84 00"), bytes([0x0A, 0x94, 0x82, 0x00])),   # cadre $02 : position col. 1 (largeur lue en $01:B771)
    (0xB771, bytes.fromhex("A9 09 85 00"), bytes([0xA9, 0x0A])),               # largeur des cadres $02/$03 (en dur, $01:B771) : 9 -> 10 ; $03 : col. 20-29
    (0xA5E8, bytes.fromhex("A0 08 01"), bytes([0xA0, 0x06, 0x01])),            # noms de la liste de gauche : col. 4 -> 3
    (0x16238, bytes.fromhex("89 06 01"), bytes([0x89, 0x04, 0x01])),            # flèche (curseur $02) : col. 3 -> 2
    (0x1620E, bytes.fromhex("08 09 04 05"), bytes([0x0C])),                     # cadre $47 (menu à l'intérieur, M74 Discuter / Inspecter / Cartes / Menu) : 8 -> 12 cases, col. 2-13
    # Combat, liste des persos en haut à gauche (cadre $26, à côté des stats $27) : élargie d'une case à GAUCHE
    # (col. 1-10), noms (routine $01:AD64) et flèche décalés d'une colonne : « Piccolo », « Tenshin » en entier.
    (0x1618A, bytes.fromhex("09 08 84 00"), bytes([0x0A, 0x08, 0x82, 0x00])),   # cadre $26 : col. 1-10
    (0xAD64, bytes.fromhex("A2 08 01"), bytes([0xA2, 0x06, 0x01])),            # noms : col. 4 -> 3
    (0x162A4, bytes.fromhex("83 06 01"), bytes([0x83, 0x04, 0x01])),            # flèche (curseur $26) : col. 3 -> 2
    (0x16182, bytes.fromhex("09 08 54 05"), bytes([0x14])),                     # cadre $24 (sous-menu « Menu » en combat, M55) : 9 -> 20 cases, col. 10-29
    (0x16106, bytes.fromhex("0D 08 62 05"), bytes([0x0E])),                     # cadre $05 (vitesse des textes, M04, carte et combat) : 13 -> 14 cases, col. 17-30 (aligné sur le sous-menu)
    # Écran des cartes, « Utiliser / Jeter » (M08, texte col. 17) : cadre $0E déplacé et élargi (col. 15-25 au lieu de
    # 20-26, 11 cases), flèche (curseur $0E) col. 21 -> 16 ; le texte ne passe plus sur les portraits de l'équipe.
    (0x1612A, bytes.fromhex("07 06 E8 02"), bytes([0x0B, 0x06, 0xDE, 0x02])),   # cadre $0E : col. 15-25
    (0x1625C, bytes.fromhex("02 6A 03"), bytes([0x02, 0x60, 0x03])),            # curseur $0E : col. 21 -> 16
    # Confirmation « Confirmer ? Oui / Non » (M73, texte en col. 14) : cadre $45 élargi de 16 à 17 cases et décalé d'une
    # colonne à gauche (col. 13-29, aligné sur les cases au-dessus). La flèche (LDX #$0672 en $03:E90F, hors table des
    # curseurs) garde sa position d'origine, col. 25 : juste devant Oui / Non (col. 12 du texte).
    (0x16206, bytes.fromhex("10 06 DC 05"), bytes([0x11, 0x06, 0xDA, 0x05])),   # cadre $45 : 17 cases, col. 13-29
    # Boîte « Un ennemi apparaît !! » au début du combat : cadre $20 (col. 6-25) élargi d'une colonne à droite (21 cases,
    # col. 6-26) pour que la flèche ne touche plus la bordure. Texte des combats inchangé (col. 8, comme le japonais).
    # Les cadres $1D, $1E, $39, $48 (même taille) servent aux dialogues avec portraits et au duel : NON modifiés.
    (0x16172, bytes.fromhex("14 08 8C 05"), bytes([0x15])),                    # cadre $20 : col. 6-26
    # Ecran Statistiques, cadre en haut a droite : le japonais affiche « [nom]の / ひっさつわざ » (routine $01:A976 :
    # texte du menu M14, puis le nom, puis le の ecrit en dur, qui donnait un « m » avec la police FR).
    # En francais : « Techniques de » (M14, rangee 4) puis le nom (rangee 6, col. 16).
    # Le nom efface la rangee au-dessus de lui (dakuten) : la routine est reecrite pour ecrire le nom D'ABORD
    # (LDX #$01A0, nom complet = entree 44 + n° du perso de persos_fr.txt) puis le texte du menu, sans le の. Cadres $11 (11 -> 16 cases), $12 et $13 (15 -> 16) elargis
    # a droite, alignes (col. 15-30) : « Vague Energie » rentre dans la liste.
    (0x16136, bytes.fromhex("0B 06 9E 00"), bytes([0x10])),           # cadre $11 (Techniques de / nom) : col. 15-30
    (0x1613A, bytes.fromhex("0F 04 1E 02"), bytes([0x10])),           # cadre $12 (Coût KI) : col. 15-30
    (0x1613E, bytes.fromhex("0F 11 1E 03"), bytes([0x10])),           # cadre $13 (liste des techniques) : col. 15-30
    (0xA976, bytes.fromhex("A9 0E 85 00 22 67 9C 00 AC 20 0C B9 1C 0B 85 03 A2 20 01 22 0B BC 01 "
                           "C2 20 A9 1C 24 9F 00 30 7E E2 20 6B"),
     bytes.fromhex("AC 20 0C B9 1C 0B 18 69 2C 85 03 "               # n° du perso + 44 = nom complet (persos 044-056)
                   "A2 A0 01 22 0B BC 01 "                           # nom en rangee 6, col. 16
                   "A9 0E 85 00 22 67 9C 00 6B") + b"\xEA" * 8),     # puis texte M14 ; RTL ; reste = NOP
]
FONT_OFFSET = 0x40000        # bloc LZSS de la police (1bpp, 768 tuiles 8x8)
FONT_DEFAULT = "font_decompresse_fr_v2.bin"
# Codes de glyphes d'interface a ne pas casser (glyphe du code c = octets 16c..16c+15 de la police) (menus, objets...) : 8A-8E, C8-CB, E8-EF, 3E, CC, 7B
PROTEGES = list(range(0x8A, 0x8F)) + list(range(0xC8, 0xCC)) + list(range(0xE8, 0xF0)) + [0x3E, 0xCC, 0x7B]


def main():
    ap = argparse.ArgumentParser(description="Construit la ROM à partir d'un script de dialogues.")
    ap.add_argument("rom")
    ap.add_argument("tbl")
    ap.add_argument("script")
    ap.add_argument("-o", "--out", default=os.path.join("out", "DBZ-FR.sfc"))
    ap.add_argument("--ref", help="script japonais de référence pour check.py")
    ap.add_argument("--width", type=int, default=21, help="glyphes par ligne (cadre élargi : 21)")
    ap.add_argument("--lines", type=int, default=5)
    ap.add_argument("--max-bytes", type=lambda s: int(s, 0), default=BANK_SIZE - N * 2)
    ap.add_argument("--skip-check", action="store_true")
    ap.add_argument("--garder-ancien", action="store_true")
    ap.add_argument("--font", default=FONT_DEFAULT, help="police FR décompressée (6144 octets)")
    ap.add_argument("--sans-police", action="store_true", help="garde la police japonaise d'origine")
    ap.add_argument("--jap-table", default="ma_table.tbl",
                    help="table japonaise : encode les messages encore identiques au japonais (avec --ref)")
    ap.add_argument("--script2", help="script du bloc 2 (défaut : script/dialogues2_fr.txt puis ..._jap.txt)")
    ap.add_argument("--ref2", help="script japonais de référence du bloc 2 (défaut : script/dialogues2_jap.txt)")
    ap.add_argument("--sans-bloc2", action="store_true", help="ne déplace pas le bloc 2")
    ap.add_argument("--garder-ancien2", action="store_true", help="n'efface pas l'ancien bloc 2")
    ap.add_argument("--intro", help="texte FR de l'intro (défaut : script/intro_fr.txt s'il existe)")
    ap.add_argument("--police-intro", help="police de l'intro décompressée (défaut : blocs/police_intro_fr.bin "
                    "s'il existe, sinon générée depuis la police FR)")
    ap.add_argument("--sans-intro", action="store_true", help="garde l'intro japonaise")
    ap.add_argument("--sans-titre", action="store_true", help="garde les graphismes japonais de l'écran-titre")
    ap.add_argument("--sans-vwf", action="store_true", help="pas de police à largeur variable (largeur fixe d'origine)")
    ap.add_argument("--cartes", help="noms des cartes (défaut : script/cartes_fr.txt puis script/cartes_jap.txt)")
    ap.add_argument("--sans-cartes", action="store_true", help="noms des cartes laissés en place")
    ap.add_argument("--garder-ancien-cartes", action="store_true", help="n'efface pas l'ancienne zone des noms de cartes")
    ap.add_argument("--menus", help="textes des menus (défaut : script/menus_fr.txt s'il existe)")
    ap.add_argument("--sans-menus", action="store_true", help="menus japonais d'origine")
    ap.add_argument("--ennemis", help="noms des ennemis (défaut : script/ennemis_fr.txt s'il existe)")
    ap.add_argument("--sans-ennemis", action="store_true", help="noms des ennemis d'origine")
    ap.add_argument("--persos", help="noms des personnages et textes courts (défaut : script/persos_fr.txt s'il existe)")
    ap.add_argument("--sans-persos", action="store_true", help="noms des personnages et textes courts d'origine")
    ap.add_argument("--attaques", help="noms des attaques (défaut : script/attaques_fr.txt s'il existe)")
    ap.add_argument("--sans-attaques", action="store_true", help="noms des attaques d'origine")
    a = ap.parse_args()

    rom = bytearray(open(a.rom, "rb").read())
    if len(rom) != ROM_SIZE:
        print(f"ROM de {len(rom)} octets, {ROM_SIZE} attendus (ROM japonaise d'origine, sans en-tête).")
        sys.exit(1)
    crc = zlib.crc32(rom) & 0xFFFFFFFF
    if crc != ROM_CRC:
        print(f"Attention : CRC32 {crc:08X}, {ROM_CRC:08X} attendu (ROM d'origine ?).")
    if rom[BANK_BYTE] != 0x06:
        print(f"Octet en 0x{BANK_BYTE:X} = ${rom[BANK_BYTE]:02X}, $06 attendu. Arrêt.")
        sys.exit(1)

    tbl = Table(a.tbl)
    for w in tbl.warnings:
        print("Table :", w)
    try:
        msgs = parse_script(a.script)
        ref = parse_script(a.ref) if a.ref else None
    except (ValueError, StopIteration, IndexError, OSError) as e:
        print(f"Script illisible ou en-tête @M mal formé : {e!r}")
        sys.exit(1)

    jtbl = None
    if ref is not None and os.path.exists(a.jap_table) and os.path.abspath(a.jap_table) != os.path.abspath(a.tbl):
        jtbl = Table(a.jap_table)

    if not a.skip_check:
        larg = None if a.sans_vwf else largeurs_vwf(a.font)        # controle en pixels si VWF
        err, info = run_checks(msgs, tbl, ref, a.width, a.lines, a.max_bytes, jtbl, larg)
        for line in info:
            print(line)
        if err:
            for e in err[:40]:
                print("ERREUR", e)
            if len(err) > 40:
                print(f"... et {len(err) - 40} autre(s) erreur(s).")
            print(f"\nÉCHEC : {len(err)} erreur(s) dans le script. ROM non construite.")
            sys.exit(1)

    try:
        data, places = rebuild(msgs, tbl, jtbl, ref)
    except ValueError as e:
        print(f"ÉCHEC à l'encodage : {e}")
        sys.exit(1)
    if len(data) > BANK_SIZE:
        print(f"ÉCHEC : table + textes = {len(data)} octets, {BANK_SIZE} maximum (une banque).")
        sys.exit(1)

    # ---- bloc 2 : lecture du script, controles, encodage (rien n'est ecrit ici) ----------------------------
    data2 = entries2 = None
    bloc2_msg = "Bloc 2 : laisse en place (--sans-bloc2 ou aucun script2)."
    s2 = a.script2
    if s2 is None and not a.sans_bloc2:
        for cand in (os.path.join("script", "dialogues2_fr.txt"), os.path.join("script", "dialogues2_jap.txt")):
            if os.path.exists(cand):
                s2 = cand
                break
    if s2 is not None and not a.sans_bloc2:
        ref2_path = a.ref2 or os.path.join("script", "dialogues2_jap.txt")
        try:
            msgs2 = parse_script(s2)
            ref2 = parse_script(ref2_path) if os.path.exists(ref2_path) else None
        except (ValueError, StopIteration, IndexError, OSError) as e:
            print(f"Script du bloc 2 illisible ou en-tête @M mal formé : {e!r}")
            sys.exit(1)
        jtbl2 = None
        if ref2 is not None and os.path.exists(a.jap_table) and os.path.abspath(a.jap_table) != os.path.abspath(a.tbl):
            jtbl2 = Table(a.jap_table)
        if not a.skip_check:
            err2, info2 = bloc2.check(msgs2, tbl, ref2, jtbl2, BANK_SIZE - bloc2.N2 * 2)
            larg2 = None if a.sans_vwf else largeurs_vwf(a.font)
            if larg2 is not None and jtbl2 is not None:          # script FR : mise en page en pixels
                err2 += bloc2.check_layout(msgs2, tbl, larg2, untranslated(msgs2, ref2))
            for line in info2:
                print(line)
            if err2:
                for e in err2[:40]:
                    print("ERREUR", e)
                if len(err2) > 40:
                    print(f"... et {len(err2) - 40} autre(s) erreur(s).")
                print(f"\nÉCHEC : {len(err2)} erreur(s) dans le script du bloc 2. ROM non construite.")
                sys.exit(1)
        try:
            data2, places2 = bloc2.rebuild(msgs2, tbl, jtbl2, ref2, base=0x8000)
            entries2 = bloc2.new_entries(rom, NEW_BANK2, 0x8000)
            ident, _ = bloc2.rebuild(msgs2, tbl, jtbl2, ref2, base=bloc2.BASE2_OLD)
        except ValueError as e:
            print(f"ÉCHEC bloc 2 : {e}")
            sys.exit(1)
        if len(data2) > BANK_SIZE:
            print(f"ÉCHEC : bloc 2 = {len(data2)} octets, {BANK_SIZE} maximum (une banque).")
            sys.exit(1)
        original2 = bytes(rom[bloc2.PTR2:bloc2.END2 + 1])
        bloc2_msg = (f"Bloc 2 : {len(data2)} octets en ${NEW_BANK2:02X}:8000 (reste {BANK_SIZE - len(data2)} libres), "
                     f"7 entrées de sous-tables réécrites en 0x{bloc2.ENTRIES:X}"
                     + (" ; texte japonais IDENTIQUE à la ROM d'origine (déplacement seul)." if ident == original2 else "."))

    font_data = None
    font_msg = "Police : japonaise d'origine, inchangée."
    if not a.sans_police and os.path.exists(a.font):
        try:
            old_font, fend = decompress(rom, FONT_OFFSET)
            space = fend - FONT_OFFSET
            font_data = open(a.font, "rb").read()
            if len(font_data) != len(old_font):
                raise ValueError(f"police de {len(font_data)} octets, {len(old_font)} attendus "
                                 "(la taille décompressée ne doit pas changer).")
            block = compress(font_data)
            if len(block) > space:
                raise ValueError(f"police compressée de {len(block)} octets, {space} de place "
                                 f"({len(block) - space} de trop).")
        except (ValueError, RuntimeError) as e:
            print(f"ÉCHEC police : {e}")
            sys.exit(1)
        # Organisation : 16 octets par glyphe, le glyphe du code c est aux octets 16c a 16c+15 (384 glyphes).
        changed = [c for c in range(len(old_font) // 16) if old_font[c * 16:c * 16 + 16] != font_data[c * 16:c * 16 + 16]]
        touches = [c for c in PROTEGES if c in changed]
        rom[FONT_OFFSET:FONT_OFFSET + len(block)] = block
        font_msg = (f"Police FR : {len(block)} octets compressés (place : {space}), "
                    f"{len(changed)} glyphes sur {len(old_font) // 16} différents de la japonaise.")
        if touches:
            print("Attention : glyphes d'interface modifiés par la police FR (menus, objets...) : "
                  + " ".join(f"{c:02X}" for c in touches))
    elif not a.sans_police:
        font_msg = f"Police FR introuvable ({a.font}) : police japonaise d'origine conservée."

    original = bytes(rom[PTR:END + 1])
    rom += b"\xff" * (OUT_SIZE - len(rom))
    rom[DEST:DEST + len(data)] = data
    if not a.garder_ancien:
        rom[PTR:END + 1] = b"\x00" * len(original)
    if data2 is not None:
        rom[DEST2:DEST2 + len(data2)] = data2
        rom[bloc2.ENTRIES:bloc2.ENTRIES + len(entries2)] = entries2   # (l'entree 2 = bloc 1 y est recopiee telle quelle)
        if not a.garder_ancien2:
            rom[bloc2.PTR2:bloc2.END2 + 1] = b"\x00" * (bloc2.END2 - bloc2.PTR2 + 1)
    rom[BANK_BYTE] = NEW_BANK        # APRES l'ecriture des entrees du bloc 2 (meme zone : entree 2 = 0x38F1C-0x38F1E)

    if bytes(rom[FRAME:FRAME + 4]) != FRAME_OLD:
        print(f"Cadre en 0x{FRAME:X} = {bytes(rom[FRAME:FRAME + 4]).hex(' ').upper()}, "
              f"{FRAME_OLD.hex(' ').upper()} attendu. Arrêt.")
        sys.exit(1)
    rom[FRAME:FRAME + 4] = FRAME_NEW

    # Curseur de la boutique d'Uranai Baba (Achat/Vente) : 1 colonne a gauche (voir CURSOR plus haut).
    if bytes(rom[CURSOR:CURSOR + len(CURSOR_OLD)]) != CURSOR_OLD:
        print(f"Curseur boutique en 0x{CURSOR:X} = {bytes(rom[CURSOR:CURSOR + len(CURSOR_OLD)]).hex(' ').upper()}, "
              f"{CURSOR_OLD.hex(' ').upper()} attendu. Arrêt.")
        sys.exit(1)
    rom[CURSOR:CURSOR + len(CURSOR_NEW)] = CURSOR_NEW

    # Curseur du menu d'entrainement (Yamcha) : valeur d'origine pour l'instant (voir CURSOR_ENTR plus haut).
    if bytes(rom[CURSOR_ENTR:CURSOR_ENTR + len(CURSOR_ENTR_OLD)]) != CURSOR_ENTR_OLD:
        print(f"Curseur entraînement en 0x{CURSOR_ENTR:X} = "
              f"{bytes(rom[CURSOR_ENTR:CURSOR_ENTR + len(CURSOR_ENTR_OLD)]).hex(' ').upper()}, "
              f"{CURSOR_ENTR_OLD.hex(' ').upper()} attendu. Arrêt.")
        sys.exit(1)
    rom[CURSOR_ENTR:CURSOR_ENTR + len(CURSOR_ENTR_NEW)] = CURSOR_ENTR_NEW

    # Cadres des menus de la carte (voir CADRES_MENUS plus haut).
    for o, ancien, nouveau in CADRES_MENUS:
        if bytes(rom[o:o + len(ancien)]) != ancien:
            print(f"Cadre de menu en 0x{o:X} = {bytes(rom[o:o + len(ancien)]).hex(' ').upper()}, "
                  f"{ancien.hex(' ').upper()} attendu. Arrêt.")
            sys.exit(1)
        rom[o:o + len(nouveau)] = nouveau

    # Intro (texte defilant apres l'ecran-titre) : voir intro.py.
    intro_verif = None
    intro_msg = "Intro : japonaise d'origine, inchangée."
    intro_path = a.intro or os.path.join("script", "intro_fr.txt")
    if a.sans_intro:
        intro_msg += " (--sans-intro)"
    elif not os.path.exists(intro_path):
        intro_msg += f" ({intro_path} introuvable)"
    elif font_data is None:
        intro_msg += " (pas de police FR)"
    elif os.path.abspath(a.tbl) == os.path.abspath(a.jap_table):
        intro_msg += " (build en japonais)"
    else:
        pi_path = a.police_intro or os.path.join("blocs", "police_intro_fr.bin")
        try:
            pi = open(pi_path, "rb").read() if os.path.exists(pi_path) else None
            msgs_intro, intro_verif = intro.appliquer(rom, intro.lire_lignes(intro_path), a.tbl, font_data,
                                                      police_intro=pi)
        except (ValueError, OSError) as e:
            print(f"ÉCHEC intro ({intro_path}) :\n{e}")
            sys.exit(1)
        intro_msg = "\n".join(msgs_intro) + (f" ({pi_path})" if pi is not None else "")

    # Ecran-titre (超サイヤ伝説 jaune, boules roses) : voir titre.py.
    titre_verif = None
    titre_msg = "Écran-titre : japonais d'origine (--sans-titre)."
    if not a.sans_titre:
        try:
            msgs_titre, titre_verif = titre.appliquer(rom, "blocs")
        except (ValueError, OSError) as e:
            print(f"ÉCHEC écran-titre :\n{e}")
            sys.exit(1)
        titre_msg = "\n".join(msgs_titre)

    # VWF (police a largeur variable des boites de texte) : voir vwf.py.
    vwf_verif = None
    vwf_msg = "VWF : non (largeur fixe d'origine)"
    if a.sans_vwf:
        vwf_msg += " (--sans-vwf)."
    elif font_data is None:
        vwf_msg += " (pas de police FR)."
    elif os.path.abspath(a.tbl) == os.path.abspath(a.jap_table):
        vwf_msg += " (build en japonais)."
    else:
        try:
            vwf_msg, vwf_verif = vwf.appliquer(rom, font_data)
        except (ValueError, OSError, KeyError) as e:
            print(f"ÉCHEC VWF :\n{e}")
            sys.exit(1)

    # Noms des cartes : voir cartes.py.
    cartes_verif = None
    cartes_msg = "Cartes : noms laissés en place (--sans-cartes)."
    if not a.sans_cartes:
        en_jap = os.path.abspath(a.tbl) == os.path.abspath(a.jap_table)
        c_path, c_tbl = a.cartes, a.tbl
        if c_path is None:
            c_fr, c_jap = os.path.join("script", "cartes_fr.txt"), os.path.join("script", "cartes_jap.txt")
            if os.path.exists(c_fr) and not en_jap:
                c_path = c_fr
            else:
                if not os.path.exists(c_jap):
                    cartes.extraire(rom, Table(a.jap_table), c_jap)
                c_path, c_tbl = c_jap, a.jap_table
        try:
            cartes_msg, cartes_verif = cartes.appliquer(rom, c_path, Table(c_tbl),
                                                         effacer=not a.garder_ancien_cartes)
        except (ValueError, OSError) as e:
            print(f"ÉCHEC noms des cartes ({c_path}) :\n{e}")
            sys.exit(1)

    # Textes des menus : voir menus.py.
    menus_verif = None
    menus_msg = "Menus : japonais d'origine, inchangés."
    m_path = a.menus or os.path.join("script", "menus_fr.txt")
    m_ref = os.path.join("script", "menus_jap.txt")
    if a.sans_menus:
        menus_msg += " (--sans-menus)"
    elif not os.path.exists(m_path):
        menus_msg += f" ({m_path} introuvable)"
    elif os.path.abspath(a.tbl) == os.path.abspath(a.jap_table):
        menus_msg += " (build en japonais)"
    else:
        try:
            if not os.path.exists(m_ref):
                menus.ecrire_fichier(menus.lire_rom(rom), Table(a.jap_table), m_ref, menus.ENTETE_JAP)
            menus_msg, m_avert, menus_verif = menus.appliquer(rom, m_path, Table(a.tbl), m_ref)
            for x in m_avert:
                print("Attention :", x)
        except (ValueError, OSError) as e:
            print(f"ÉCHEC menus ({m_path}) :\n{e}")
            sys.exit(1)

    # Noms des ennemis : voir ennemis.py.
    ennemis_verif = None
    ennemis_msg = "Ennemis : noms japonais d'origine, inchangés."
    e_path = a.ennemis or os.path.join("script", "ennemis_fr.txt")
    e_ref = os.path.join("script", "ennemis_jap.txt")
    if a.sans_ennemis:
        ennemis_msg += " (--sans-ennemis)"
    elif not os.path.exists(e_path):
        ennemis_msg += f" ({e_path} introuvable)"
    elif os.path.abspath(a.tbl) == os.path.abspath(a.jap_table):
        ennemis_msg += " (build en japonais)"
    else:
        try:
            if not os.path.exists(e_ref):
                ennemis.extraire(rom, Table(a.jap_table), e_ref)
            ennemis_msg, ennemis_verif = ennemis.appliquer(rom, e_path, Table(a.tbl), e_ref)
        except (ValueError, OSError) as e:
            print(f"ÉCHEC noms des ennemis ({e_path}) :\n{e}")
            sys.exit(1)

    # Noms des personnages et textes courts : voir persos.py.
    persos_verif = None
    persos_msg = "Personnages / textes courts : japonais d'origine, inchangés."
    p_path = a.persos or os.path.join("script", "persos_fr.txt")
    p_ref = os.path.join("script", "persos_jap.txt")
    if a.sans_persos:
        persos_msg += " (--sans-persos)"
    elif not os.path.exists(p_path):
        persos_msg += f" ({p_path} introuvable)"
    elif os.path.abspath(a.tbl) == os.path.abspath(a.jap_table):
        persos_msg += " (build en japonais)"
    else:
        try:
            if not os.path.exists(p_ref):
                persos.extraire(rom, Table(a.jap_table), p_ref)
            persos_msg, persos_verif = persos.appliquer(rom, p_path, Table(a.tbl), p_ref)
        except (ValueError, OSError) as e:
            print(f"ÉCHEC personnages / textes courts ({p_path}) :\n{e}")
            sys.exit(1)

    # Noms des attaques : voir attaques.py.
    attaques_verif = None
    attaques_msg = "Attaques : noms japonais d'origine, inchangés."
    t_path = a.attaques or os.path.join("script", "attaques_fr.txt")
    t_ref = os.path.join("script", "attaques_jap.txt")
    if a.sans_attaques:
        attaques_msg += " (--sans-attaques)"
    elif not os.path.exists(t_path):
        attaques_msg += f" ({t_path} introuvable)"
    elif os.path.abspath(a.tbl) == os.path.abspath(a.jap_table):
        attaques_msg += " (build en japonais)"
    else:
        try:
            if not os.path.exists(t_ref):
                attaques.extraire(rom, Table(a.jap_table), t_ref)
            attaques_msg, attaques_verif = attaques.appliquer(rom, t_path, Table(a.tbl), t_ref)
        except (ValueError, OSError) as e:
            print(f"ÉCHEC noms des attaques ({t_path}) :\n{e}")
            sys.exit(1)

    rom[0x7FD7] = 0x0B                                   # taille 2 Mo
    rom[0x7FDC:0x7FE0] = b"\x00\x00\x00\x00"
    chk = (sum(rom) + 0x1FE) & 0xFFFF                    # +0x1FE : octets complement + checksum
    rom[0x7FDE:0x7FE0] = chk.to_bytes(2, "little")
    rom[0x7FDC:0x7FDE] = (chk ^ 0xFFFF).to_bytes(2, "little")

    folder = os.path.dirname(a.out)
    if folder:
        os.makedirs(folder, exist_ok=True)
    open(a.out, "wb").write(rom)

    back = open(a.out, "rb").read()
    ok = back[DEST:DEST + len(data)] == data and back[BANK_BYTE] == NEW_BANK and len(back) == OUT_SIZE
    ok = ok and back[CURSOR:CURSOR + len(CURSOR_NEW)] == CURSOR_NEW
    if data2 is not None:
        ok = ok and back[DEST2:DEST2 + len(data2)] == data2
        expected = bytearray(entries2)
        expected[BANK_BYTE - bloc2.ENTRIES] = NEW_BANK            # entree 2 (bloc 1) : banque $20
        ok = ok and back[bloc2.ENTRIES:bloc2.ENTRIES + len(entries2)] == bytes(expected)
    ok = ok and back[CURSOR_ENTR:CURSOR_ENTR + len(CURSOR_ENTR_NEW)] == CURSOR_ENTR_NEW
    ok = ok and all(back[o:o + len(n)] == n for o, _, n in CADRES_MENUS)
    if font_data is not None:
        ok = ok and decompress(back, FONT_OFFSET)[0] == font_data
    if intro_verif is not None:
        ok = ok and intro_verif(back)
    if titre_verif is not None:
        ok = ok and titre_verif(back)
    if vwf_verif is not None:
        ok = ok and vwf_verif(back)
    if cartes_verif is not None:
        ok = ok and cartes_verif(back)
    if menus_verif is not None:
        ok = ok and menus_verif(back)
    if ennemis_verif is not None:
        ok = ok and ennemis_verif(back)
    if persos_verif is not None:
        ok = ok and persos_verif(back)
    if attaques_verif is not None:
        ok = ok and attaques_verif(back)
    print(f"\nÉcrit : {a.out} ({len(back)} octets).")
    print(f"Table + textes : {len(data)} octets en ${NEW_BANK:02X}:8000, "
          f"reste {BANK_SIZE - len(data)} octets libres dans la banque.")
    print(f"Octet de banque 0x{BANK_BYTE:X} : $06 -> ${NEW_BANK:02X}"
          + " ; cadre des dialogues élargi.")
    print("Curseur de la boutique d'Uranai Baba (Achat/Vente) décalé d'une colonne à gauche (LDX #$062E en $01:D607).")
    print(f"Curseur du menu d'entraînement (Yamcha) : LDX #${CURSOR_ENTR_NEW[1] | (CURSOR_ENTR_NEW[2] << 8):04X} en $01:D54C.")
    print("Cadres des menus de la carte : menu principal 12 cases, sous-menu de « Menu » 21 cases, menu en vol 11 cases, sauvegarde : message 18 cases, choix du numéro 14 cases ; menu de combat élargi vers le bord gauche, confirmation (M73) 17 cases, messages de combat 22 cases.")
    print(bloc2_msg)
    print(font_msg)
    print(intro_msg)
    print(titre_msg)
    print(vwf_msg)
    print(cartes_msg)
    print(menus_msg)
    print(ennemis_msg)
    print(persos_msg)
    print(attaques_msg)
    if data == original:
        print("Le bloc construit est IDENTIQUE à celui de la ROM japonaise (aller-retour complet).")
    print("Relecture du fichier écrit : " + ("OK." if ok else "ÉCHEC."))
    if not ok:
        sys.exit(1)


if __name__ == "__main__":
    main()
