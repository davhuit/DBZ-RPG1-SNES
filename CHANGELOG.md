# Journal des modifications

Traduction française de **Dragon Ball Z : Super Saiya Densetsu** (Super Famicom, 1992).
Ce journal résume, en mots simples, ce qui a changé à chaque envoi sur GitHub (le plus récent en haut).

Qui a fait quoi :
- **Hiei-'** : traductions (menus, noms, textes repris de l'ancienne traduction), choix des textes et des noms, tests en jeu.
- **Claude** : outils Python, modifications du code du jeu (cadres, positions, police), traduction automatique
  provisoire des dialogues (pour tester l'affichage, à remplacer).

La ROM n'est jamais dans ce dépôt : seulement les outils et les textes.

---

## 7 décembre 2026

**Cadres : « Quel fichier ? », « Modifier l'ordre », menu intérieur** (`d6227c1`)
- Écran de chargement : la question « Quel fichier ? » dépassait du cadre ; cadre élargi et texte décalé. (Claude)
- « Modifier l'ordre » : les deux listes de noms élargies, « Piccolo » et « Tenshin » ne touchent plus les bordures. (Claude)
- Menu à l'intérieur des bâtiments (Discuter / Inspecter / Cartes / Menu) élargi. (Claude)
- « Atterir » corrigé en « Atterrir ». (Hiei-')

**Écran Statistiques, cadres, lettres en gras, noms complets** (`d54c174`)
- Écran Statistiques d'un personnage : le « m » parasite après le nom a disparu ; on lit maintenant
  « Techniques de » puis le nom complet (Son Gokû, Son Gohan, Tenshinhan…), cadres élargis pour que
  « Vague Energie » rentre. (idée et choix : Hiei-' ; code : Claude)
- Nouvelles lettres en gras T, U, S ; « LV » devient « NV » partout ; libellés « VIT » et « AU NV SUIV ». (Claude)
- Plusieurs cadres de menus raccourcis ou élargis pour ne plus dépasser derrière les autres écrans
  (« Vitesse du texte », boîte « Sauvegarder ? », écran des stats de l'équipe). (Claude)
- « Tenshin. » devient « Tenshin ». (Hiei-')

**Noms des personnages, textes d'interface et attaques traduits** (`b1f6478`)
- Traduction des noms des personnages, des petits textes d'interface et des 69 noms d'attaques. (Hiei-')
- Les noms trop longs ne bloquent plus la construction de la ROM : simple avertissement à vérifier en jeu. (Claude)

**Textes de l'ancienne traduction repris, noms des ennemis traduits, caractère %** (`b1c8912`)
- Reprise de l'ancienne traduction (« textes annexes ») : descriptions des 42 cartes d'aide, 112 messages de combat
  et d'entraînement, 28 messages de personnages et de narration. (traduction : Hiei-' ; intégration et corrections
  de quelques contresens : Claude)
- Noms des 105 ennemis traduits. (Hiei-')
- Ajout du caractère « % » dans la police. (Claude)
- « Saibaiman » harmonisé partout. (Hiei-')

**Correspondance avec l'ancienne traduction** (`e0be301`)
- Le README explique où retrouver les anciens « textes annexes » dans les nouveaux fichiers. (Claude)

**Listes de noms** (`2f29ae1`)
- Outils pour traduire les listes de noms (ennemis, personnages, attaques) et les remettre dans le jeu. (Claude)

**Symbole [Z] et messages de combat** (`4871d09`)
- Le symbole [Z] se place correctement à la suite du texte ; messages de combat redécoupés. (Claude)

## 6 décembre 2026

**Menus de combat, vitesse, écran des cartes** (`8160a17`, `691e490`)
- Sous-menus de combat, réglage de la vitesse et écran des cartes ajustés. (Claude)

**Correction de la police à largeur variable** (`2f1c5c6`)
- Les lettres de la police s'écrivaient sur des données du combat (écran de duel abîmé) ; corrigé. (Claude)

**Écran de sauvegarde** (`dab6c94`)
- Cadres et curseur de l'écran de sauvegarde ajustés. (Claude)

**Menus traduits** (`ff07d6a`, `d4b5f37`)
- Les 31 menus du jeu (carte, combat, sauvegarde, options…) traduits. (Hiei-')
- Menus déplacés dans la ROM et cadres élargis pour les mots français. (Claude)

**Menus de la carte** (`635dada`)
- Cadres du menu principal et du sous-menu élargis. (Claude)

**Écran des cartes** (`abcd137`, `705f22f`)
- Noms des 40 cartes d'aide traduits. (Hiei-')
- Écran des cartes adapté : liste et cadres élargis, portrait décalé. (Claude)

**Bloc 2 des textes** (`947f7a9`)
- Messages de combat, objets, personnages de la carte et narration : traduction automatique provisoire et mise en
  page selon chaque cadre. (Claude)

**Mise en page en pixels** (`03df49e`)
- Les lignes de dialogue sont découpées selon leur vraie largeur à l'écran ; menu de l'écran-titre réparé. (Claude)

**Police à largeur variable** (`bfc9d16`)
- Les lettres n'ont plus toutes la même largeur dans les dialogues (plus lisible, plus de texte par ligne).
  Reprise de l'outil d'un ami (dbz_fr.py). (Claude)

**Écran-titre** (`e0c095b`)
- Images de l'écran-titre modifiables (BMP) et remises dans le jeu ; « DRAGONBALL Z » en 12 boules. Images
  provisoires, les définitives seront faites par Hiei-'. (Claude)

**Intro** (`b7278fc`)
- Le texte qui défile après l'écran-titre est remis dans le jeu en français (traduction provisoire, le texte
  définitif sera écrit par Hiei-'). (Claude)

**Curseurs** (`ee188d2`)
- Curseurs de la boutique et du menu d'entraînement ajustés. (Claude)

**Premier envoi** (`5637eea`)
- Outils, tables de caractères, textes et police du projet. (Hiei-' et Claude)
