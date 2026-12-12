# Journal des modifications

Traduction française de **Dragon Ball Z : Super Saiya Densetsu** (Super Famicom, 1992).
Ce journal résume, en mots simples, ce qui a changé à chaque envoi sur GitHub (le plus récent en haut).
Les lignes « Technique » donnent le détail pour les curieux (adresses dans la ROM, format des données).

Qui a fait quoi :
- **Hiei-** : traductions (menus, noms, textes repris de l'ancienne traduction), choix des textes et des noms, tests en jeu.
- **Kogami** : police à largeur variable d'origine (`dbz_fr.py`, écrit avec Claude de son côté).
- **Claude** : outils Python, modifications du code du jeu (cadres, positions, police), traduction automatique
  provisoire des dialogues (pour tester l'affichage, à remplacer).

La ROM n'est jamais dans ce dépôt : seulement les outils et les textes.

---

## 12 décembre 2026

**Suite de la traduction : messages de combat** (`0494b6e`)

![Avancement de la traduction : 14,5 % traduit (115 messages sur 791)](captures/avancement_2026-12-12b.png)

- Bloc 2 : messages de combat traduits ou revus (M068, M073, M075, M079, M083, M084, M089, M115, M118, M120, M121,
  M123, M125, M131, M133, M134, M182, M372). (Hiei-)
- *Technique* : `script/dialogues2_fr.txt` ; barre d'avancement du README mise à jour.

**Avancement de la traduction dans le README** (`98a6d83`)

![Avancement de la traduction : 8,2 % traduit (65 messages sur 791)](captures/avancement_2026-12-12.png)

- Le README affiche la barre d'avancement de l'éditeur (8,2 % traduit : 65 messages sur 791), mise à jour à chaque
  nouvelle série de traductions. (Hiei- ; Claude)
- *Technique* : `captures/avancement_traduction.png` (remplacée à chaque fois), `README.md`.

---

## 11 décembre 2026

**Suite de la traduction** (`b16406d`)
- Bloc 1 : M009 et M010 traduits. Bloc 2 : descriptions de cartes revues (M007-M009, M013, M014, M017, M020-M027),
  M032, Freeza et Goku Super Saiyajin (M308-M310), noms des Ginyu (M466-M470), messages de combat et de cartes
  (M471, M472, M483-M487, M489). (Hiei-)
- *Technique* : `script/dialogues_fr.txt`, `script/dialogues2_fr.txt`.

**Traduction des premiers dialogues, éditeur : copier le japonais et passer au message suivant** (`7f6dda8`)
- Premiers dialogues du bloc 1 traduits (M000 à M008 : Kame Sennin, Bulma, Krilin...), à la place de la traduction
  automatique de test. (Hiei-)
- Éditeur visuel : un bouton à droite du texte japonais le copie d'un clic, et deux flèches ◀ ▶ à droite de « Insérer »
  passent au message précédent ou suivant (comme Alt+↑ / Alt+↓, en suivant les filtres de la liste). (demandé par
  Hiei- ; Claude)
- *Technique* : `script/dialogues_fr.txt` ; `editeur/editeur.html` (bouton `#bCopier` : presse-papier, avec repli
  sur `execCommand` ; `#bPrec` / `#bSuiv` -> `naviguer()`). Vérifié dans Chromium : copie identique au texte japonais,
  navigation OK, aucune erreur JavaScript.

**Polunga en combat : liste des trois vœux corrigée, description retraduite** (`b8cd4ce`)

![Japonais / avant / après : la liste des vœux de Polunga en combat](captures/M482_polunga_avant_apres.png)

- Carte Polunga utilisée en combat : la liste des trois vœux (message M482, dont on ne savait pas où il s'affichait)
  avait sa 4e ligne écrite par-dessus la 1re. Cette boîte est en haut de l'écran, où la police à largeur variable a
  peu de place : le texte est raccourci à 3 lignes, « 1. Cartes [Z] + Techs / 2. Allié : NV +1 / 3. HP ennemis /2 ».
  Les trois choix testés : cartes transformées, un allié gagne un niveau, HP des ennemis divisés par 2. (texte :
  Hiei- ; cause trouvée et tests : Claude)
- Description de la carte Polunga plus fidèle au japonais : « Polunga exaucera / trois de tes voeux ! » (avant
  « Exauce trois voeux ! », raccourci à cause de l'ancien hack). (Hiei-, sur proposition de Claude)
- *Technique* : `script/dialogues2_fr.txt` (M482 ptr 560, M015 ptr 15 ajouté à `MANUELS` dans `bloc2.py`). Boîtes du
  haut de l'écran : tuiles VWF `$48`-`$7F`, une nouvelle ligne ne démarre que si la tuile courante est < `$65`, sinon
  la VWF repart de `$48` et écrase la 1re ligne -> lignes 1 + 2 = 26 tuiles maximum (~200 px). Si d'autres cas
  apparaissent au bêta-test, une correction dans la VWF (mesure de la ligne avant de la placer) est possible.

**Tests des 40 cartes en combat (aucune modification du jeu)** (`b8cd4ce`)

![« Utiliser » sur les 40 cartes en combat](captures/combat_utiliser_40_cartes.png)

![« Jeter » sur les 40 cartes en combat](captures/combat_jeter_40_cartes.png)

- Les 40 cartes testées une par une en combat (sauvegarde fournie par Hiei-), « Utiliser » puis « Jeter ». Les cas
  curieux sont identiques au japonais : Vegeta (19) lance une animation, Envol (22) ne fait rien, les étoiles (33 à
  35) donnent un écran noir, et en combat toutes les cartes proposent « Le jeter ? Oui / Non » (même le Radar et les
  étoiles). Seul problème trouvé : la liste des vœux de Polunga (ci-dessus). (Claude)

**Tests des 40 cartes en intérieur (caverne, aucune modification du jeu)** (`b8cd4ce`)
- Les 40 cartes testées une par une dans une caverne, avec « Utiliser » puis « Jeter » : même comportement que sur la
  carte du monde, rien à corriger. Envol (22) fait bien sortir de la grotte, Radar (23) s'affiche ; les cartes
  « Impossible à jeter !! » sont les mêmes (23, 24, 26, 27, 31, 32, 33-39). Le cadre de description coupé en bas de
  l'écran est pareil en japonais. (sauvegarde fournie par Hiei- ; tests : Claude)

![« Utiliser » sur les 40 cartes en caverne](captures/caverne_utiliser_40_cartes.png)

![« Jeter » sur les 40 cartes en caverne](captures/caverne_jeter_40_cartes.png)

- *Technique* : cartes mises en mémoire à l'émulateur (liste en `$7E:0100`, 2 octets par carte, nombre de cartes
  en `$7E:01B2`).

**Correction : le nombre de zénis disparaissait du premier dialogue** (`fbad869`)

![Avant / après : « Vous obtenez 40 zenis pour acheter des cartes ! »](captures/M365_zenis_avant_apres.png)

- Au début du jeu, « Vous obtenez 40 zenis pour acheter des cartes ! » : le « 40 » s'affichait une fraction de
  seconde puis disparaissait, laissant un trou (pas de souci sur la ROM japonaise). (signalé par Hiei-)
- Cause : les nombres et noms insérés dans un texte ([Valeur], [Nom], [Ennemi]) n'étaient pas gérés par la police à
  largeur variable ; la suite du texte était dessinée par-dessus. Ils passent maintenant par la VWF, comme les
  autres lettres (dialogues de la carte et scènes ; en combat, rien ne change). (Claude)
- *Technique* : `vwf.py`, nouvelle accroche en `$01:CEDB` (routine `$01:CEC6` qui écrit le texte inséré de
  `$7E:1600` dans la tilemap, mêmes octets qu'en `$01:D000`) -> `VWF_Glyph` ; 19 accroches. Vérifié à l'émulateur
  (M365 forcé, puis un combat complet sans régression).

**La police française des dialogues en image** (`790d52a`)
- Nouvelle image `blocs/police_dialogues_fr.bmp` : toute la police FR des dialogues (lettres, accents, chiffres,
  icônes), pour la consulter ou la réutiliser ailleurs. (demandé par Hiei- ; Claude)
- *Technique* : BMP 8 bits 128×192 tirée de `font_decompresse_fr_v2.bin` (384 tuiles 2bpp 8×8, 16 par ligne,
  n° de tuile = code de `table_fr.tbl`, « ! » CC dessiné en tuile 0x151) ; index de palette = valeur du pixel
  (1 fond, 3 encre, 2 gris, 0 noir). Pas utilisée par le build.

## 8 décembre 2026

**Deux messages de combat recoupés** (`7859dd5`)
- « Vague d'énergie de [Nom] ! » : « de » touchait le bord droit de la boîte de duel (avec portraits) ; coupé en
  « Vague d'énergie / de [Nom] ! ». (signalé par Hiei- ; Claude)
- « Vous gagnez [Valeur] EXP ! » : la valeur passe sur la 2e ligne (« Vous gagnez / 960 EXP ! »), pour laisser de
  la place si l'EXP gagnée a 5 chiffres ; vérifié en jeu après un combat. (idée : Hiei- ; Claude)
- *Technique* : `script/dialogues2_fr.txt` (M043 ptr 50, M132 ptr 139) ; ptr 50 et 139 ajoutés à `MANUELS`
  (`bloc2.py`) pour que `mise_en_page.py` ne refasse pas la coupe.

**Traduction des narrations de la carte du monde** (`c8e08a3` et suivant)
- Message M392 (Raditz emmène Son Gohan en otage) traduit ; M391 à M393 marqués « traduit » dans l'éditeur. (Hiei-)
- *Technique* : `script/dialogues2_fr.txt` (M392, ptr 443) ; build vérifié sans erreur.

**Éditeur visuel : pages, statuts et avancement** (`edeb246` et suivant)
- Dans le cadre de traduction, chaque page commence sur sa propre ligne après `[Pause]` ; un retour à la ligne
  tapé juste après `[Pause]` n'est plus enregistré (avant, il créait une ligne vide et le jeu coupait le message).
  (signalé par Hiei- ; Claude)
- Nouvelle alerte : `[Pause]` à la fin d'un message = page vide en plus dans le jeu. (Claude)
- Statuts simplifiés : « à traduire » (rond rouge) et « traduit » (rond vert), « relu » supprimé ; pourcentage
  d'avancement avec une barre en haut de la liste, pour les deux blocs ou un seul. (idée : Hiei- ; Claude)
- Capture de l'éditeur mise à jour. (Claude)
- Message de la carte du monde M391 (arrivée de Raditz) traduit. (Hiei-)
- *Technique* : `editeur/editeur.html` (`versAffichage` / `versScript` : le saut de ligne après `[Pause]` n'existe qu'à
  l'écran ; ancien statut `relu` lu comme `traduit` dans `suivi.json`), `script/dialogues2_fr.txt` (M391, ptr 442).

**Nouvel outil : éditeur visuel des dialogues (`editeur/editeur.html`)** (`6e3b09a` et suivant)

![L'éditeur ouvert sur le premier dialogue (Kame Sennin), avec l'aperçu du jeu à droite](editeur/capture_editeur.png)

- Une page à ouvrir dans le navigateur (Opera, Chrome, Edge) pour traduire les dialogues des blocs 1 et 2 en voyant
  directement le rendu du jeu : japonais en référence, traduction, aperçu de chaque page dans la vraie boîte (police
  du jeu, VWF, portrait de celui qui parle, flèche), alertes (ligne trop longue, trop de lignes, caractère inconnu,
  espace manquante avant ! ? : ;), découpage automatique des lignes à corriger si besoin, statut (à traduire en
  rouge / traduit en vert, avec le pourcentage d'avancement) et notes par message, enregistrement direct dans `script/`. (idée et choix : Hiei- ; outil : Claude)
- Les 152 portraits du jeu (un par personnage qui parle) ont été extraits pour l'aperçu. (Claude)
- Aperçu vérifié au pixel près contre l'émulateur (dialogue, réplique de combat avec portrait, carte du monde) ;
  ouvrir puis enregistrer sans rien changer redonne des fichiers identiques. (Claude)
- Correction : le pseudo du traducteur s'écrit « Hiei- » (sans apostrophe) dans ce journal et le README. (Hiei-)
- *Technique* : `editeur/preparer.py` génère `editeur/donnees.js` (police FR, largeurs VWF, table, cadres du bloc 2) ;
  fonds de boîtes `editeur/fonds/*.png` et portraits `editeur/portraits.png` (16 x 10 cases de 32 px, n° = code F4xx)
  capturés à l'émulateur. Bloc 1 : portrait à gauche (x32 y159), texte à x72 ; bloc 2 combat avec locuteur : portrait
  à droite (x208 y183), texte à x64. Statuts et notes : `editeur/suivi.json`.

**VWF : plus d'effet bizarre en faisant défiler les cartes** (`d9f1798` et suivant)
- En faisant défiler les cartes (sur la carte du monde comme en combat), la nouvelle description s'affichait
  un court instant décalée (2e ligne poussée d'une case, « ! » remplacé par « . ») ou avec des restes de la
  description précédente quand le nombre de lignes changeait. C'est corrigé. (repéré par Hiei- ; cause trouvée
  et corrigée par Claude ; testé à part puis validé par Hiei-)
- *Technique* : les tuiles VWF partaient en VRAM tout de suite mais la rangée de tilemap seulement 5 images plus
  tard (envoi du jeu). `vwf.py` : nouvelle routine VWF_QueueMap, qui met dans la file DMA du jeu ($0800), en même
  temps que les tuiles, 7 rangées de tilemap à partir de la ligne en cours (carte et menus seulement, RAM
  $1F30/$1F32). Contrôle image par image : 18 passages bancals sur 26 avant, 0 après ; autres écrans identiques.

**Tests des cartes sur la carte du monde (aucune modification du jeu)** (`0d3a85c` et suivant)
- Cartes de soin utilisées sur un personnage blessé (00 à 04, 08, 14) : elles soignent bien les HP / le KI, comme le
  japonais. « Carte inutile ici !! » ne s'affiche que si le personnage n'a pas besoin de soin. (Claude)
- « Jeter » essayé sur les 40 cartes : « Le jeter ? Oui / Non » puis la carte disparaît ; « Impossible à jeter !! »
  pour le Radar, les Grenouilles, Gohan, Lunch (27) et les 7 cartes étoiles. Mise en page identique au japonais. (Claude)
- Les cartes sur la carte du monde sont toutes vérifiées : descriptions, « Utiliser » et « Jeter ». (demandé par Hiei-)
- *Technique* : pour tester, HP/KI de Gohan en WRAM $7E:0B03 / $7E:0B05 ; cartes jetables ou non = décidé par le
  jeu d'origine (rien de modifié).

**Les 40 cartes d'aide relues et testées en jeu** (`21969e8` et suivant)
- Descriptions des 40 cartes relues et redécoupées (mises en page, HP/KI/BP avec « / », « Son Gohan »,
  « Une fois les 7 réunies… », etc.). (Hiei- : textes et choix ; Claude : vérification à l'émulateur)
- Retraduites d'après le japonais : Scouters (« Repère l'ennemi avant lui et sonde ses capacités / pouvoirs et
  cartes »), Lunch 09 (« Un personnage peut attaquer tous les ennemis en un tour »), cartes Goku/Lunch 27-28
  (« Une carte de combat devient KI, étoiles et kanji à Z », effet vérifié en jeu). (Claude ; validé par Hiei-)
- Toutes les cartes utilisées sur la carte du monde : seul bug, le message des cartes de soin débordait du cadre,
  devenu « Carte / inutile / ici !! ». (Claude ; texte validé par Hiei-)
- Carte Lunch en combat : ses deux messages (« A... A... Atchoum ! », « Courage ! dit Lunch. ») tiennent dans la
  boîte du haut, et la description du bas n'est plus abîmée pendant ces messages. (Claude)
- Début de combat : « !!!!!!!! » s'affichait « ???????? », corrigé. (Claude)
- Vérifié, identique au japonais : la carte Grenouille (32) n'a pas d'effet utilisable, la carte Gohan (31) ne fait
  rien hors combat, et Lunch (27) partage la description de Goku (28). (Claude)
- *Technique* : `dialogues2_fr.txt` ptr 1-28, 33-39 ajoutés à MANUELS (`bloc2.py`) ; M483/M484 sur 2 lignes ;
  M123 = `[!!]` x4 (un message qui commence par l'icône CC sortait de mauvaises tuiles en VWF). `vwf.py` :
  1re ligne d'un message en haut de l'écran (X < $0300) -> tuiles à partir de $48 (TUILE_HAUT) au lieu de $10.
  `menus_fr.txt` M52/M65 (10 cases max en col 19). Test : inventaire des cartes en WRAM $7E:0100.

**Cartes d'aide spéciales vérifiées en combat (cartes Gohan et Goku)** (`920fb00` et suivant)
- L'ancien hack cassait tout l'affichage quand on utilisait la carte spéciale de Gohan ou de Goku. Testé à
  l'émulateur avec ces cartes débloquées : plus aucun problème d'affichage. (test demandé par Hiei- ; Claude)
- Quand on utilise une carte d'aide, la petite boîte affiche maintenant « Gohan / entre en jeu » (avant :
  « Gohanを / Utilise », coupé par le bord). Vaut pour toutes les cartes. (Claude ; validé par Hiei-)
- Description de la carte Goku : « Transforme 1 carte / combat en attaque / de ki, tout à Z ! » sur une seule
  page ; en combat la 2e page s'écrivait par-dessus la 1re. (Claude ; validé par Hiei-)
- *Technique* : $01:AB8C, le を ajouté après le nom (LDA #$2430, 0xAB8E) devient une espace (#$2401) et le texte
  persos 026 part de la colonne 16 (LDX #$022E -> #$0220, 0xAB97) ; patchs dans `cartes.py`. `dialogues2_fr.txt`
  M027 (ptr 27/28) sur 3 lignes, ajouté à MANUELS (`bloc2.py`). Pour tester : inventaire des cartes en WRAM
  $7E:0100, 2 octets par carte (n°, attribut), ex. Gohan = 1A D0, Goku = 1C D0.

**Petites retouches de cadres en combat et sur l'écran des cartes** (`50464bc` et suivant)
- Écran des cartes : la case « Zénis 002P » colle maintenant le P au nombre, comme le japonais ; avant, le P
  était caché sous les portraits de l'équipe. (Hiei- a choisi ; Claude a vérifié à l'émulateur)
- Combat : les deux messages de Lunch (« A... A... Atchoum ! » et « Courage ! Lunch vous encourage ! ») sont
  recoupés pour tenir dans la petite boîte à droite du menu Défier comme dans la grande. (Claude ; validé par Hiei-)
- Vérifiés à l'émulateur sans rien changer : « Le Ki de … augmente ! » en duel, cadre « Vitesse » (dépasse moins
  que le japonais), menu Combat / Extér. / Aide (bordure cachée par le portrait, comme le japonais). (Claude)
- *Technique* : `persos_fr.txt` 022 = `Zénis    [P]` (4 espaces, P en case 9 comme le JAP) ; `dialogues2_fr.txt`
  M483/M484 (ptr 561/562, sous-table 7, déjà dans MANUELS). Sous-table 7 : petite boîte ~13 cases / 3 lignes
  (M485, M488, M489), grande ~17 cases (M486, M487) ; M482 (4 lignes) s'affiche ailleurs, à trouver.
  README : retrait du patch IPS/BPS et des noms courts / objets de la liste à faire.

## 7 décembre 2026

**Noms de fichiers et de codes plus clairs** (`264478d` et suivant)
- La table japonaise s'appelle maintenant `table_jp.tbl` (avant `ma_table.tbl`), à côté de `table_fr.tbl`.
  (idée de Hiei- ; fait par Claude)
- Dans les textes, le code `[Carte]` devient `[Nom]` : il affiche un nom pris dans 4 listes (cartes, ennemis,
  attaques…), pas seulement une carte. Rien ne change dans le jeu. (Claude)
- *Technique* : `FB=[Nom]` dans les deux tables ; remplacé dans `dialogues*_fr/jap.txt` (7 + 96) et dans les
  commentaires des outils ; valeur par défaut `--table` / `--jap-table` = `table_jp.tbl` (`build.py`, `build.bat`,
  `cartes.py`, `menus.py`, `ennemis.py`, `persos.py`, `attaques.py`…). ROM construite identique octet pour octet.

**Encore quelques messages de combat recoupés** (`9ea4b90` et suivant)
- Recoupés pour ne plus dépasser des boîtes de duel : « Triple attaque / de [Carte] ! », « [Carte] a vaincu /
  le dernier / ennemi ! », « Vous obtenez / la carte / [Carte] ! », « [Carte] atteint / le NV… ! ».
  (repérés par Hiei- ; corrigés par Claude)
- *Technique* : M085, M131, M133, M134 du bloc 2 ; pointeurs 92, 138, 140, 143 ajoutés à `MANUELS` (`bloc2.py`).
  Les restes de texte à droite de la boîte (« rte ») venaient d'une ligne précédente trop longue : la boîte n'est
  effacée qu'à l'intérieur.

**Liste des persos en combat, messages recoupés, « Impossible à jeter »** (`673f6e3` et suivant)
- Combat : la liste des persos en haut à gauche affiche maintenant « Piccolo » et « Tenshin » en entier. (Claude)
- Messages de combat qui dépassaient de leur boîte recoupés à la main : « Fuite ratée ! », « Bien ! Fuite
  réussie ! », « [Carte] attaque de nouveau », « Le Ki de [Carte] augmente », « Vegeta attaque le premier »,
  « Vegeta n'a pas envie de se battre ». (repérés par Hiei- ; corrigés par Claude)
- Des découpages faits à la main (petites boîtes de combat) avaient été écrasés par la mise en page automatique ;
  remis et protégés. (Claude)
- Message « Impossible à jeter !! » (au lieu de « Impossible de la jeter », qui ne convenait pas aux objets). (Hiei-)
- *Technique* : cadre $26 (liste des persos en combat) en col. 1-10, noms en col. 3 (`$01:AD64`), flèche en col. 2
  (curseur $26 en `0x162A4`) ; `bloc2.py` : liste `MANUELS` (pointeurs 560-567, 47, 191, 274, 276) que
  `mise_en_page.py` ne recoupe plus ; boîtes de duel ≈ 110 px par ligne (largeur prévue laissée à 18 cases) ;
  M51 dans `menus_fr.txt`.

**Journal des modifications** (`7cdf6c3` et suivant)
- Création de ce journal (`CHANGELOG.md`) avec l'historique de tous les envois et qui a fait quoi ; lignes
  « Technique » détaillées ; crédit à Kogami pour la police à largeur variable (README aussi). (Claude)

**Cadres : « Quel fichier ? », « Modifier l'ordre », menu intérieur** (`d6227c1`)
- Écran de chargement : la question « Quel fichier ? » dépassait du cadre ; cadre élargi et texte décalé. (Claude)
- « Modifier l'ordre » : les deux listes de noms élargies, « Piccolo » et « Tenshin » ne touchent plus les bordures. (Claude)
- Menu à l'intérieur des bâtiments (Discuter / Inspecter / Cartes / Menu) élargi. (Claude)
- « Atterir » corrigé en « Atterrir ». (Hiei-)
- *Technique* : cadre $41 de 13 à 16 cases (col. 14-29), question (texte persos 040) décalée de la col. 18 à la 15
  (`LDX` en `$01:B351`) ; listes de « Modifier l'ordre » : largeur des cadres $02/$03 écrite en dur dans le code
  (`$01:B771`, 9 → 10), cadre $02 en col. 1, noms en col. 3 (`$01:A5E8`), flèche en col. 2 (table des curseurs
  `0x16238`) ; cadre $47 de 8 à 12 cases. Cadres trouvés dans l'émulateur (n° de cadre écrit en `$0D66`).

**Écran Statistiques, cadres, lettres en gras, noms complets** (`d54c174`)
- Écran Statistiques d'un personnage : le « m » parasite après le nom a disparu ; on lit maintenant
  « Techniques de » puis le nom complet (Son Gokû, Son Gohan, Tenshinhan…), cadres élargis pour que
  « Vague Energie » rentre. (idée et choix : Hiei- ; code : Claude)
- Nouvelles lettres en gras T, U, S ; « LV » devient « NV » partout ; libellés « VIT » et « AU NV SUIV ». (Claude)
- Plusieurs cadres de menus raccourcis ou élargis pour ne plus dépasser derrière les autres écrans
  (« Vitesse du texte », boîte « Sauvegarder ? », écran des stats de l'équipe). (Claude)
- « Tenshin. » devient « Tenshin ». (Hiei-)
- *Technique* : routine `$01:A976` réécrite (nom = entrée 44 + n° du perso, écrit avant le texte du menu M14,
  plus de の qui donnait le « m ») ; entrées 044-056 ajoutées à la liste des persos ; cadres $11/$12/$13 à
  16 cases ; `menus.py` : M14 peut avoir plus de lignes que le japonais. Police : glyphes 05/06/07 (anciens kana)
  redessinés en T, U, S gras, glyphe EE (L gras) redessiné en N. Cadres $01 (19 cases) et $24 (20), $0F et $10
  élargis d'une case à gauche, $06 (« Sauvegarder ? ») élargi de 2 cases à gauche et question décalée
  (`$01:A66C`).

**Noms des personnages, textes d'interface et attaques traduits** (`b1f6478`)
- Traduction des noms des personnages, des petits textes d'interface et des 69 noms d'attaques. (Hiei-)
- Les noms trop longs ne bloquent plus la construction de la ROM : simple avertissement à vérifier en jeu. (Claude)
- *Technique* : `attaques.py` : plus de 16 glyphes = avertissement, refus au-delà de 20.

**Textes de l'ancienne traduction repris, noms des ennemis traduits, caractère %** (`b1c8912`)
- Reprise de l'ancienne traduction (« textes annexes ») : descriptions des 42 cartes d'aide, 112 messages de combat
  et d'entraînement, 28 messages de personnages et de narration. (traduction : Hiei- ; intégration et corrections
  de quelques contresens : Claude)
- Noms des 105 ennemis traduits. (Hiei-)
- Ajout du caractère « % » dans la police. (Claude)
- « Saibaiman » harmonisé partout. (Hiei-)
- *Technique* : anciens fichiers `<PTnnnn>` convertis au format `@M` du bloc 2 (Annexes-01 PT n → ptr n−1,
  Annexes-02 PT n → ptr n+41, Annexes-03 PT n → ptr n+379), puis redécoupés en pixels (`mise_en_page.py`).
  « % » au code 7D (ancien « ‥ » japonais) : glyphe, table et largeur VWF. `ennemis.py` : plus de 8 glyphes =
  avertissement, 12 maximum.

**Correspondance avec l'ancienne traduction** (`e0be301`)
- Le README explique où retrouver les anciens « textes annexes » dans les nouveaux fichiers. (Claude)

**Listes de noms** (`2f29ae1`)
- Outils pour traduire les listes de noms (ennemis, personnages, attaques) et les remettre dans le jeu. (Claude)
- *Technique* : chaque liste = table de pointeurs 16 bits + noms (1 octet de longueur puis les lettres).
  Ennemis (105, `$02:ACE8`) recopiés en `$22:8400`, persos et textes courts (44, `$02:AB66`) en `$22:A000`,
  attaques (69, `$02:AEA6`) en `$22:B000` ; lectures du code patchées (`$01:BC4D`, `$01:D145`, `$01:BC0D`,
  `$03:86FB`, `$01:D138`).

**Symbole [Z] et messages de combat** (`4871d09`)
- Le symbole [Z] se place correctement à la suite du texte ; messages de combat redécoupés. (Claude)
- *Technique* : le code FC ([Z]) est placé par la VWF (accroche en `$01:D013`).

## 6 décembre 2026

**Menus de combat, vitesse, écran des cartes** (`8160a17`, `691e490`)
- Sous-menus de combat, réglage de la vitesse et écran des cartes ajustés. (Claude)
- *Technique* : table des cadres `$02:E0F2` (4 octets : largeur, hauteur, position) : menu de combat
  ($22/$37/$23) en col. 1-9, sous-menu « Menu » en combat ($24), « Vitesse » ($05) ; curseurs (`$02:E232`)
  décalés ; M488/M489 recoupés à la main.

**Correction de la police à largeur variable** (`2f1c5c6`)
- Les lettres de la police s'écrivaient sur des données du combat (écran de duel abîmé) ; corrigé. (Claude)
- *Technique* : le jeu range des données de combat en `$7E:1700-17FF` ; le tampon des lettres VWF est limité
  à `$7E:1800-1F2D` (tuiles 16 à 127).

**Écran de sauvegarde** (`dab6c94`)
- Cadres et curseur de l'écran de sauvegarde ajustés. (Claude)
- *Technique* : cadre $07 (« partie sauvegardée ») 18 cases centré entre les portraits, cadre $40 (choix du
  numéro) 14 cases, flèche déplacée (table des curseurs `$02:E232`).

**Menus traduits** (`ff07d6a`, `d4b5f37`)
- Les 31 menus du jeu (carte, combat, sauvegarde, options…) traduits. (Hiei-)
- Menus déplacés dans la ROM et cadres élargis pour les mots français. (Claude)
- *Technique* : table de 80 blocs `$02:DA16` recopiée en `$22:9000` (lecture patchée en `$00:9C75`) ; chaque bloc
  = largeur, hauteur, position puis le texte (1 ligne toutes les 2 rangées) ; codes A0-E7 interdits (découpés
  en lettre + dakuten). Cadre $0A (menu en vol) élargi.

**Menus de la carte** (`635dada`)
- Cadres du menu principal et du sous-menu élargis. (Claude)
- *Technique* : cadre $00 de 8 à 12 cases, cadre $01 de 10 à 21 cases (table `$02:E0F2`).

**Écran des cartes** (`abcd137`, `705f22f`)
- Noms des 40 cartes d'aide traduits. (Hiei-)
- Écran des cartes adapté : liste et cadres élargis, portrait décalé. (Claude)
- *Technique* : table des 40 noms (`$02:B0D9`) recopiée en `$22:8000`, lectures patchées (`$01:C51B` écran des
  cartes, `$01:D152` code [Carte]) ; liste de 10 à 12 cases (`$01:B782`), effacement de la description sur
  17 colonnes (`$01:8EF9`), portrait (sprite) décalé (`$01:8B6D`, `$01:A769`), case Pt (`$01:8B48`).

**Bloc 2 des textes** (`947f7a9`)
- Messages de combat, objets, personnages de la carte et narration : traduction automatique provisoire et mise en
  page selon chaque cadre. (Claude)
- *Technique* : 490 messages (table de 576 pointeurs en `0x38F2E`, 7 sous-tables décrites en `0x38F16`)
  recopiés en `$21:8000` ; largeur et nombre de lignes selon le cadre de chaque sous-table (`CADRES2` dans
  `bloc2.py`) ; code locuteur F4 xx suivi d'un paramètre.

**Mise en page en pixels** (`03df49e`)
- Les lignes de dialogue sont découpées selon leur vraie largeur à l'écran ; menu de l'écran-titre réparé. (Claude)
- *Technique* : `check.py` mesure les lignes en pixels (une lettre commence avant le pixel 160) ;
  `mise_en_page.py` redécoupe ; tuiles 90-D9 (GAME START / CONTINUE) protégées dans la police de l'intro.

**Police à largeur variable** (`bfc9d16`)
- Les lettres n'ont plus toutes la même largeur dans les dialogues (plus lisible, plus de texte par ligne).
  Code repris du travail de **Kogami** (`dbz_fr.py`, écrit avec Claude de son côté) et intégré au projet. (Claude)
- *Technique* : code en banque `$38` (`0x1C0000`), 18 accroches dans le code du jeu (dialogues, NMI `$00:8380`,
  réglages BG3) ; corrections : accroche `$05:F856` → `$05:F855`, 1re ligne après un nom de locuteur qui
  disparaissait. Active sur la carte et dans les scènes ; largeurs réglables (`blocs/largeurs_vwf.txt`).

**Écran-titre** (`e0c095b`)
- Images de l'écran-titre modifiables (BMP) et remises dans le jeu ; « DRAGONBALL Z » en 12 boules. Images
  provisoires, les définitives seront faites par Hiei-. (Claude)
- *Technique* : titre jaune (101 tuiles 4bpp, LZSS en `0x56400`) et boules roses (84 tuiles, LZSS en `0x674A`)
  décompressés, convertis en BMP 8 bits (palette du jeu), recompressés au build ; trop gros → `0x1E0000` ;
  12 boules au lieu de 10 : table en `$00:FCF0`, routine `$00:ACCE` patchée.

**Intro** (`b7278fc`)
- Le texte qui défile après l'écran-titre est remis dans le jeu en français (traduction provisoire, le texte
  définitif sera écrit par Hiei-). (Claude)
- *Technique* : 2 tilemaps 32×32 compressées en LZSS (`0x7130`) et police de l'intro (256 tuiles 2bpp, LZSS en
  `0x5F39`, partagée avec l'écran-titre) : décompressées, texte réécrit avec les lettres françaises copiées de
  la police des dialogues, recompressées (`lzss.py`, compression optimale) et réinsérées à leur place
  (ou en `0x1D0000` si trop gros).

**Curseurs** (`ee188d2`)
- Curseurs de la boutique et du menu d'entraînement ajustés. (Claude)
- *Technique* : boutique d'Uranai Baba `LDX #$0630` → `#$062E` (`$01:D607`) ; entraînement `$01:D54C`.

**Premier envoi** (`5637eea`)
- Outils, tables de caractères, textes et police du projet. (Hiei- et Claude)
- *Technique* : bloc 1 des dialogues (301 messages, table de 366 pointeurs en `0x30000`) recopié en `$20:8000`
  (octet de banque `0x38F1E` : $06 → $20), ROM étendue à 2 Mo, checksum recalculé ; police (LZSS en
  `0x40000`, 384 tuiles 2bpp) décompressée, lettres françaises et accents ajoutés, recompressée ; cadre des
  dialogues élargi à 21 cases × 5 lignes (`0x16112`).
