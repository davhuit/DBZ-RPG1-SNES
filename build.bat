@echo off
rem build.bat - Construit la ROM en une commande (double-clic ou "build.bat") -> out\DBZ-FR.sfc
rem Cadre des dialogues elargi (21 glyphes par ligne, 5 lignes), police FR et intro (script\intro_fr.txt) appliques automatiquement.
rem Utilise script\dialogues_fr.txt + table_fr.tbl s'ils existent, sinon le japonais (test de la chaine).
rem Noms des cartes : script\cartes_fr.txt s'il existe (sinon noms japonais deplaces), 10 glyphes max.
cd /d "%~dp0"

rem --- Reglages ---------------------------------------------------------------
set ROM=DBZ-RPG1-JAP.sfc
rem Chemin complet de Mesen-S.exe pour lancer le jeu automatiquement (laisser vide sinon) :
set MESEN=
rem -----------------------------------------------------------------------------

set OUT=out\DBZ-FR.sfc

if not exist script\dialogues_jap.txt py extract_dialogues.py "%ROM%" table_jp.tbl script\dialogues_jap.txt
if not exist script\intro_jap.txt py intro.py extraire "%ROM%" script\intro_jap.txt
if not exist blocs\titre_jaune_jap.bmp py titre.py extraire "%ROM%" blocs

set SCRIPT=script\dialogues_jap.txt
set TBL=table_jp.tbl
if exist script\dialogues_fr.txt set SCRIPT=script\dialogues_fr.txt
if exist script\dialogues_fr.txt set TBL=table_fr.tbl
if "%SCRIPT%"=="script\dialogues_jap.txt" echo [Pas de dialogues_fr.txt : build avec le japonais]

if not exist "%TBL%" echo Table introuvable : %TBL%
if not exist "%TBL%" pause
if not exist "%TBL%" exit /b 1

py build.py "%ROM%" "%TBL%" "%SCRIPT%" --ref script\dialogues_jap.txt -o "%OUT%"
if errorlevel 1 echo.
if errorlevel 1 echo ECHEC du build, voir les messages ci-dessus.
if errorlevel 1 pause
if errorlevel 1 exit /b 1

if defined MESEN start "" "%MESEN%" "%OUT%"
echo.
echo Termine : %OUT%
pause
