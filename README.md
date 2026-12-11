# Dragon Ball Z : Super Saiya Densetsu (SNES) - traduction française

Projet de traduction française du RPG SNES *Dragon Ball Z : Super Saiya Densetsu* (1992).
Travail en cours. Traduction : **Hiei-** ; outils et modifications du code : Claude.
L'historique des changements, expliqué simplement, est dans [`CHANGELOG.md`](CHANGELOG.md).

**La ROM n'est pas fournie.** Il faut sa propre copie japonaise : `DBZ-RPG1-JAP.sfc`,
1 048 576 octets, sans header, CRC32 `ADE7B968`. Elle n'est jamais modifiée : le build
produit `out/DBZ-FR.sfc` (ROM étendue à 2 Mo).

## Avancement

**Traduction des dialogues** (blocs 1 et 2, d'après l'éditeur visuel, mis à jour au fil des traductions) :

![Avancement de la traduction](captures/avancement_traduction.png)

La chaîne complète (extraction → vérification → build → test en jeu sous Mesen-S) fonctionne.

**Fait**
- **Police française** : 384 glyphes 8×16, recompressée en LZSS (3163 octets au lieu de 3352). Ajout des
  minuscules accentuées (â à é ê è î ï ô ù û ç), des guillemets « », de « ... » en un seul glyphe et des
  signes ! et ?. Le jeu n'a pas de majuscules accentuées.
- **Dialogues, bloc 1** (366 pointeurs, 301 messages) : extraits, déplacés dans une banque ajoutée
  (`$20:8000`, ROM étendue à 2 Mo), place disponible passée de 20 Ko à 32 Ko. Cadre des dialogues
  élargi à **21 caractères × 5 lignes**. Script entièrement passé en français (traduction automatique
  de test) et testé en jeu, y compris les cas particuliers (message en plusieurs pages, message qui
  enchaîne sur le suivant, pointeurs partagés).
- **Messages, bloc 2** (576 pointeurs, 490 messages : combat, objets, PNJ de la carte, menus,
  narration, Shenron) : structure décodée (table d'entrées à 8 contextes en `$07:8F16`), bloc déplacé
  en `$21:8000` et testé en jeu (texte japonais inchangé).
  Ce sont les anciens « textes annexes » (fichiers `Textes_Annexes-01` à `04`), avec une numérotation
  par sous-table. Correspondance avec les `ptr=` de `script/dialogues2_fr.txt` :
  Annexes-01 (descriptions des cartes d'aide) PT n → ptr n−1 ; Annexes-02 (combat) PT n → ptr n+41 ;
  Annexes-03 (PNJ, narration) PT n → ptr n+379 ; Annexes-04 (Shenron, petits messages de combat)
  PT n → ptr n+546. La sous-table restante (e2) correspond au bloc 1.
- **Intro** (texte défilant après l'écran-titre) : texte et police de l'intro décodés, recompressés et
  réinsérés par le build ; cadrage comme le japonais (marge 6, 20 caractères par ligne, 32 lignes).
  Testée en jeu (texte de test).
- **Écran-titre** : le titre jaune (超サイヤ伝説) et les boules roses en katakana sont extraits en BMP
  modifiables, puis recompressés et réinsérés par le build (déplacés si trop gros). Les boules passent
  de 10 à 12 (une de plus de chaque côté) pour écrire « DRAGONBALL Z ». Images actuelles = provisoires.
- **Curseurs de menu** (patchés par le build et testés en jeu) :
  - boutiques : premier menu (Achat / Vente), flèche décalée d'une colonne pour ne plus recouvrir le texte ;
  - menu d'entraînement (Yamcha).
- **Police à largeur variable (VWF)** dans les boîtes de dialogue (carte et scènes) : chaque lettre prend
  sa largeur réelle au lieu d'une case fixe de 8 pixels. Code repris de l'outil de Kogami (`dbz_fr.py`, écrit avec Claude de son côté), avec
  trois corrections : une accroche décalée d'un octet (`$05:F855`), la 1re ligne d'un message qui commence
  par un nom de locuteur, qui disparaissait, et le tampon des lettres réduit à `$7E:1800-1EFF` (le jeu range des
  données de combat en `$1700-17FF` : sur l'écran de duel, le cadre gauche était décalé et le niveau s'affichait
  sur la bordure). Le symbole [Z] (code FC) est aussi posé à la suite du texte en VWF (il restait à sa position
  en largeur fixe, au milieu de la phrase suivante). Testée en jeu (dialogues, scènes, descriptions de cartes, messages
  de combat). Les menus restent en largeur fixe (VWF impossible sans limite de mots : essai abandonné).
- **Mise en page en pixels** : `check.py` mesure les lignes en pixels (limite 160 sur 21 cases) au lieu de
  compter les caractères ; `script/dialogues_fr.txt` a été redécoupé pour remplir les cadres (227 lignes de moins).
- **Bloc 2 en français** (`script/dialogues2_fr.txt`, traduction automatique de test) : contrôlé et mis en page en
  pixels selon le cadre de chaque message (cartes 17 cases, combat 18, carte du monde 25 ; 3 lignes par page, les
  pages trop hautes sont coupées avec [Pause]). Dans le bloc 2, un code locuteur est suivi d'un paramètre (« 0 »).
  Caractère « + » ajouté à la police (code 4C).
- **Noms des cartes d'aide** (40 noms : Dieu, Kame Sennin, Bulma… boules à 1-7 étoiles) : table et noms déplacés
  en `$22:8000` (les 2 lectures du code patchées), noms jusqu'à 10 caractères acceptés pour l'instant
  (`script/cartes_fr.txt`). Écran des cartes : cadre de la liste élargi de 10 à 12 cases, et cadre de
  description effacé sur 17 colonnes au lieu de 16 (il restait des caractères fantômes avec la VWF) ; cadre
  en haut à droite élargi de 10 à 12 cases, portrait de la carte (2 placements dans le code) et case « xxPt »
  décalés de 2 colonnes ; « Utiliser / Jeter » déplacé (col. 15-25) pour ne plus passer sur les portraits. Testé en jeu.
- **Menus** (31 menus de texte : carte, combat, sauvegarde, options…) : traduits (`script/menus_fr.txt`), table et
  blocs déplacés en `$22:9000` (lecture patchée en `$00:9C75`), en largeur fixe. Cadres élargis : menu principal
  8 → 12 cases, sous-menu de « Menu » 10 → 21, menu en vol 8 → 11 ; sauvegarde : message « partie sauvegardée »
  12 → 18 cases (centré entre les portraits), choix du numéro 9 → 14 cases avec numéros centrés (flèche déplacée,
  table des curseurs `$02:E232`) ; confirmation « Confirmer ? Oui / Non » 16 → 17 cases ; « Vitesse des textes »
  13 → 14 cases (aligné sur le sous-menu). Combat : menu (Défier / Cartes / Fuir / Menu) et « Manuel / Auto »
  élargis vers le bord gauche (8 pixels de marge), sous-menu « Menu » 9 → 21 cases, boîte « Un ennemi apparaît !! »
  élargie d'une case à droite. Pas de « ! » dans les menus (écrire `[!!]`).
- **Listes de noms (traduites)** : noms des ennemis (105, `$22:8400`), personnages et petits textes
  d'interface (44, `$22:A000`), attaques et entraînements (69, `$22:B000`) : chaque liste est recopiée dans la ROM FR et
  ses lectures sont patchées ; un nom laissé en japonais reste en japonais. Plusieurs entrées des ennemis et des cartes
  reprennent des noms de personnages : les traduire pareil dans les trois fichiers.
- **Traductions reprises des anciens textes annexes** dans `script/dialogues2_fr.txt` (elles remplacent la traduction
  automatique) : les 42 descriptions de cartes d'aide (Annexes-01), 112 messages de combat et d'entraînement
  (Annexes-02), 28 messages de PNJ, de narration et du tournoi (Annexes-03). Les menus à choix (Oui / Non…) gardent leur
  mise en page actuelle (alignement sur le curseur). Caractère « % » ajouté à la police (code 7D, à la place du « ‥ »
  japonais, inutilisé en français).
- **Noms des ennemis, personnages / textes d'interface et attaques traduits** (`script/ennemis_fr.txt`,
  `persos_fr.txt`, `attaques_fr.txt`). Noms trop longs : simple avertissement au build (à vérifier en jeu, cadres à
  agrandir) ; refus au-delà de 12 (ennemis) ou 20 (attaques). Textes 034 / 035 de `persos_fr.txt` (« Mou », « ni wa »)
  laissés en romaji pour les repérer en jeu.
- **Écran Statistiques** : cadre en haut à droite « Techniques de » / nom du perso (le japonais « [nom]の / ひっさつわざ »
  donnait un « m » : routine `$01:A976` réécrite, nom écrit avant le texte du menu M14, sans le の) ; noms complets
  propres à cet écran (`persos_fr.txt` 044-056 : Son Gokû, Son Gohan, Tenshinhan…) ; cadres $11 / $12 / $13 élargis
  à 16 cases (col. 15-30, « Vague Energie » rentre). Libellés en gras : VIT (`[V][I][T]`) et AU NV SUIV.
- **Police** : lettres grasses ajoutées [T] (code 05), [U] (06), [S] (07) ; le L gras (EE) devient un N : « LV » s'affiche
  « NV » partout ; « % » au code 7D.
- **Cadres de menus** : sous-menus « Menu » (carte 19 cases, combat 20) raccourcis pour être cachés par l'écran des
  stats (« Vitesse du texte ») ; écran des stats de l'équipe ($0F) et cadre de gauche des Statistiques ($10) élargis
  d'une case à gauche (recouvrent le menu de combat) ; boîte « Sauvegarder ? » (cadre $06) élargie de 2 cases à gauche,
  question décalée (`$01:A66C`). `menus.py` : M14 peut avoir plus de lignes que le japonais (hauteur du bloc écrite).
  Écran de chargement : « Quel fichier ? » (cadre $41) élargi de 3 cases à gauche, question décalée (`$01:B351`).
  « Modifier l'ordre » : listes $02 (col. 1-10, noms et flèche décalés d'une colonne) et $03 (col. 20-29) élargies
  (largeur en dur en `$01:B771`). Menu à l'intérieur des bâtiments (cadre $47, M74) : 8 → 12 cases. « Atterrir ».
- **Correction** : le menu GAME START / CONTINUE de l'écran-titre était abîmé par la police FR de l'intro
  (tuiles partagées) ; ces tuiles sont maintenant protégées.

**En cours / à faire**
- Relecture du bloc 2 (`script/dialogues2_fr.txt`). Attention aux petites boîtes de combat : la sous-table 7
  (`CADRES2`, 23 cases) contient aussi des messages affichés dans de petites boîtes, et les boîtes de duel (avec
  portraits) ne laissent qu'environ 110 pixels par ligne, contre 136 prévus pour la sous-table de combat. Les messages
  qui dépassent sont recoupés à la main au fur et à mesure et listés dans `MANUELS` (`bloc2.py`) :
  `mise_en_page.py` n'y touche plus (sous-table 7, M040, M085, M131, M133, M134, M182, M253, M255…).
- Agrandir les cadres trop petits du bloc 2, puis mettre à jour `CADRES2` (`bloc2.py`) et relancer la mise en page.
- Relecture globale et cohérence des noms.
- Curseurs des autres menus à choix : menus suivants des boutiques, Oui / Non, fusion.
- Traduction définitive du texte de l'intro (`script/intro_fr.txt`).
- Images définitives de l'écran-titre ; texte « PUSH START!! » et copyright (composés avec la police
  de l'intro, sans dessin à refaire).
- Traduction des noms des ennemis, des personnages / textes courts et des attaques (fichiers prêts) ; textes
  d'interface plus longs que le japonais : élargir leurs cadres au cas par cas.

## Éditeur visuel des dialogues

![L'éditeur ouvert sur le premier dialogue (Kame Sennin), avec l'aperçu du jeu à droite](editeur/capture_editeur.png)

Ouvrir `editeur/editeur.html` dans le navigateur (Opera, Chrome ou Edge), cliquer sur « Ouvrir le dossier du
projet » et choisir le dossier qui contient `script/`. Chaque message des blocs 1 et 2 s'affiche avec le japonais,
la traduction et un aperçu fidèle de la boîte du jeu (police, VWF, portrait) ; les erreurs de mise en page sont
signalées, le découpage des lignes peut être automatique, et l'enregistrement se fait directement dans `script/`.
Si la police, les largeurs VWF ou la table changent : `py editeur\preparer.py`.

## Utilisation

Sous Windows, avec Python (`py`) : placer la ROM japonaise à la racine, puis lancer
`build.bat`. Le résultat est `out\DBZ-FR.sfc`.

## Fichiers

### Construction de la ROM
| Fichier | Rôle |
|---|---|
| `build.bat` | Lance le build en double-clic (script FR s'il existe, sinon JAP). |
| `build.py` | Construit la ROM FR : vérifie la ROM, encode les textes, déplace le bloc 1 en `$20:8000` et le bloc 2 en `$21:8000`, élargit le cadre des dialogues (21×5), insère la police FR, applique les patchs de curseur (boutique, entraînement), insère l'intro et l'écran-titre, ajoute la VWF, déplace les noms des cartes en `$22:8000`, recalcule le checksum et relit le résultat. |
| `check.py` | Vérifie un script de dialogues avant le build : structure, pointeurs, codes, largeur des lignes en pixels (VWF ; `--sans-vwf` = en caractères), lignes par page, place disponible. |
| `mise_en_page.py` | Redécoupe les lignes d'un script pour remplir les cadres en pixels (VWF), sans toucher aux [Pause], aux locuteurs ni aux menus à choix. `--essai` montre les changements sans rien écrire ; `--bloc2` pour le bloc 2 (cadre de chaque message). |
| `intro.py` | Intro : extraction du texte japonais, contrôle du texte FR, police de l'intro, recompression et insertion (appelé par `build.py`). |
| `titre.py` | Écran-titre : export des graphismes en BMP, conversion BMP → tuiles, recompression, insertion, passage à 12 boules (appelé par `build.py`). |
| `vwf.py` | Police à largeur variable des boîtes de dialogue : code 65816 ajouté en banque `$38`, police et largeurs (appelé par `build.py` ; `--sans-vwf` pour s'en passer). `py vwf.py largeurs` affiche la largeur de chaque caractère. |
| `cartes.py` | Noms des cartes d'aide : extraction (`py cartes.py extraire ROM script\cartes_jap.txt`), contrôle (`py cartes.py verifier script\cartes_fr.txt`), déplacement en `$22:8000` et patchs de l'écran des cartes (appelé par `build.py`). |
| `ennemis.py` | Noms des ennemis : extraction, contrôle (`py ennemis.py verifier script\ennemis_fr.txt`), déplacement en `$22:8400` (appelé par `build.py`). |
| `persos.py` | Noms des personnages et petits textes d'interface : extraction, contrôle, déplacement en `$22:A000` (appelé par `build.py`). |
| `attaques.py` | Noms des attaques et des entraînements (aussi dans Statistiques) : extraction, contrôle, déplacement en `$22:B000` (appelé par `build.py`). |
| `menus.py` | Textes des menus : extraction (`py menus.py extraire ROM script\menus_jap.txt`), contrôle (`py menus.py verifier script\menus_fr.txt`), déplacement en `$22:9000` (appelé par `build.py`). |
| `bloc2.py` | Bloc de messages n°2 (combat, objets, PNJ de la carte, menus, narration) : extraction, contrôle, reconstruction et déplacement. |
| `tbl.py` | Table de caractères : conversion octets ↔ texte (utilisé par tous les autres scripts). |
| `lzss.py` | Compression / décompression LZSS du jeu (police). |

### Extraction et analyse (lecture seule)
| Fichier | Rôle |
|---|---|
| `extract_dialogues.py` | Extrait les dialogues du bloc 1 dans un script texte et vérifie l'aller-retour. |
| `analyse_bloc2.py` | Mesure la table de pointeurs et les messages du bloc 2. |
| `cherche_texte.py` | Cherche dans la ROM un texte vu en jeu pour retrouver son adresse. |
| `find_ptr.py` | Cherche les pointeurs (16/24 bits) qui visent une adresse. |
| `rom.py` | Hexdump d'une ROM LoROM. |
| `rom_info.py` | Diagnostic d'une ROM SNES (header, taille, checksum). |
| `diff_roms.py` | Liste les zones qui diffèrent entre deux ROM. |
| `diag_dialogues.py` | Diagnostic de la table de pointeurs des dialogues (ancien outil). |
| `stats_dialogues.py` | Statistiques sur les codes de contrôle des dialogues (ancien outil). |

### ROM de test (jetables)
| Fichier | Rôle |
|---|---|
| `test_message.py` | ROM JAP de test : le premier dialogue du jeu affiche le message choisi. |
| `test_message_fr.py` | Même chose pour la ROM FR étendue. |
| `test_largeur.py` | ROM de test pour mesurer la largeur réelle d'une ligne de dialogue. |
| `test_banque.py` | Test du déplacement des dialogues dans une banque étendue. |
| `test_curseur_entrainement.py` | Décale le curseur du menu d'entraînement (Yamcha) pour vérification. |

### Tables de caractères
| Fichier | Rôle |
|---|---|
| `table_jp.tbl` | Table japonaise (kana, codes de contrôle). |
| `table_fr.tbl` | Table française (correspond à la police FR). Lettres grasses : [A]…[V], [T] 05, [U] 06, [S] 07, [N] EE (ancien L : « NV »). |

### Scripts de texte (`script/`)
| Fichier | Rôle |
|---|---|
| `dialogues_jap.txt` | Dialogues du bloc 1 extraits de la ROM japonaise (référence). |
| `dialogues2_jap.txt` | Messages du bloc 2 extraits de la ROM japonaise (référence). |
| `cartes_jap.txt` | Noms des 40 cartes d'aide extraits de la ROM japonaise (référence). |
| `cartes_fr.txt` | Noms des cartes en français (une ligne `NN=nom`, 10 caractères maximum). |
| `menus_jap.txt` | Textes des 31 menus extraits de la ROM japonaise (référence). |
| `ennemis_jap.txt` / `ennemis_fr.txt` | Noms des 105 ennemis (`NNN=nom`, 8 caractères conseillés : au-delà, avertissement au build ; 12 maximum). Traduits. |
| `persos_jap.txt` / `persos_fr.txt` | Noms des personnages (000-012), petits textes d'interface (013-043), et dans le FR seulement : noms complets pour l'écran Statistiques (044-056, 13 caractères max). Traduits. |
| `attaques_jap.txt` / `attaques_fr.txt` | Noms des attaques (000-062), entraînements (063-067) et 068. Traduits (16 caractères conseillés, 20 maximum). |
| `menus_fr.txt` | Textes des menus en français (blocs `@Mnn ligne= col=` ... `@@`, une ligne = une ligne du menu). |
| `intro_jap.txt` | Texte de l'intro extrait de la ROM japonaise (référence). |
| `intro_fr.txt` | Texte de l'intro en français. ⚠️ **Traduction automatique (Claude), uniquement pour tester l'affichage.** |
| `dialogues2_fr.txt` | Messages du bloc 2 en français. ⚠️ **Traduction automatique (Claude), uniquement pour tester l'affichage**, sauf les messages repris des anciens textes annexes (descriptions des cartes, combat, entraînements, quelques PNJ). |
| `dialogues_fr.txt` | Dialogues du bloc 1 en français. ⚠️ **Traduction automatique (Claude), uniquement pour tester l'affichage (indiqué en tête du fichier). Pas la traduction définitive.** |

### Police et données binaires
| Fichier | Rôle |
|---|---|
| `font_decompresse_fr_v2.bin` | Police FR décompressée (384 glyphes 8×16, 1 bpp), insérée par `build.py`. |
| `font.bin` | Police japonaise décompressée (référence). |
| `blocs/police_dialogues_fr.bmp` | Police FR des dialogues en image (128×192, 384 tuiles 8×8 sur 16 colonnes, n° de tuile = code de la table ; « ! » CC en tuile 0x151) ; palette 8 bits = valeurs 2bpp (1 fond, 3 encre, 2 gris, 0 noir). Pour consulter ou réutiliser la police : pas lue par le build. |
| `blocs/police_intro_jap.bin` | Police de l'intro d'origine, décompressée (référence). |
| `blocs/police_intro_fr.bin` | Police française de l'intro, décompressée et modifiable ; recompressée et insérée par le build. |
| `blocs/titre_jaune_jap.bmp`, `blocs/titre_jaune_jap.bin` | Titre jaune 超サイヤ伝説 d'origine (image 160×40 et bloc décompressé, référence). |
| `blocs/titre_jaune_fr.bmp` | Titre jaune en français (160×40), réinséré par le build. ⚠️ **Image provisoire, uniquement pour tester.** |
| `blocs/titre_roses_jap.bmp`, `blocs/titre_roses_jap.bin` | Boules roses d'origine (10 boules, image 160×16 et bloc décompressé, référence). |
| `blocs/titre_roses_fr.bmp` | Boules roses en français (12 boules, 192×16), réinsérées par le build. ⚠️ **Image provisoire, uniquement pour tester.** |
| `blocs/largeurs_vwf.txt` | Largeur de chaque caractère en VWF (pixels, espace compris), modifiable : `XX=n` (code hexa). Une ligne supprimée = largeur recalculée depuis la police. |
| `blocs/police_jap.bin`, `blocs/police_fr.bin` | Polices décompressées (essais). |
| `blocs/bloc_*.bin` | Blocs extraits de la ROM pendant des essais (intro, graphismes) ; `bloc_005EA7_fr.bin` = version modifiée. |

### Divers
| Fichier | Rôle |
|---|---|
| `editeur_police.html` | Éditeur de police dans le navigateur (non testé). |
