"""Contenu du journal d'installation (utilise par generer_pdf_installation.py)."""

TITRE = "Journal d'installation de l'environnement de développement"

INTRO = [
    "Projet : <b>Gestion des absences par reconnaissance faciale</b> (application mobile Flutter, "
    "Firebase, application desktop Python et PostgreSQL).",
    "Machine : Windows 11 Home. Installation réalisée le <b>08/12/2026</b>. Toutes les commandes "
    "sont à lancer dans <b>PowerShell</b>. Les sources sont les sites officiels listés dans "
    "TELECHARGEMENTS.pdf.",
    "Après une modification du PATH, il faut <b>ouvrir un nouveau terminal</b> pour que les "
    "nouvelles commandes (gh, flutter, psql, flutterfire) soient reconnues.",
]

ETAT_FINAL = [
    ["Outil", "Version", "Statut"],
    ["Git", "2.53.0", "Déjà installé"],
    ["GitHub CLI", "2.106.1", "Installé (winget)"],
    ["Python", "3.11.9", "Installé (winget, portée utilisateur). Python 3.12 et 3.14 restent présents."],
    ["Visual Studio Build Tools", "2022 (charge C++)", "Installé (winget), nécessaire pour compiler InsightFace"],
    ["Environnement virtuel", "desktop\\.venv", "Créé avec Python 3.11, 76 paquets"],
    ["InsightFace", "2.1", "Compilé et installé dans la venv"],
    ["PySide6 / OpenCV / onnxruntime", "6.12.1 / 5.1.0 / 1.32.0", "Installés dans la venv"],
    ["SQLAlchemy / psycopg", "2.1.10 / 3.3.10", "Installés dans la venv"],
    ["PostgreSQL", "18.4", "Déjà installé, service actif. Gardé à la place de la v17 (compatible)."],
    ["Node.js / npm", "20.20.2 / 10.8.2", "Déjà installé"],
    ["Firebase CLI", "15.38.1", "Installé (npm)"],
    ["Flutter / Dart", "3.50.2 / 3.14.2", "Installé dans C:\\src\\flutter (git, branche stable)"],
    ["FlutterFire CLI", "1.5.0", "Installé (dart pub global)"],
    ["Android Studio / SDK", "2026.2.3 / SDK 36.0.0", "Installé, SDK, Command-line Tools et licences OK. flutter doctor : No issues found."],
    ["Projet Firebase", "gestion-absences-faciale-2026", "Créé sur le compte pythonitirc4@gmail.com (sans Google Analytics). Firebase CLI connecté à ce compte. Auth e-mail/mot de passe activé, Firestore eur3 créé et règles déployées, clé de service en place. Storage en attente du forfait Blaze."],
    ["PowerShell", "RemoteSigned (CurrentUser)", "Autorise les scripts locaux (Activate.ps1, firebase, flutterfire) ; les scripts téléchargés doivent être signés."],
    ["Docker Desktop", "4.87.0", "Déjà installé (optionnel)"],
    ["IDE", "IntelliJ IDEA 2026.1.3", "Déjà installé, utilisable à la place de PyCharm (plugin Python)"],
]

ETAPES = [
    (
        "Vérifier ce qui est déjà installé",
        ["Avant d'installer quoi que ce soit, on regarde les outils déjà présents pour ne pas les "
         "installer deux fois."],
        r"""
$tools = 'git','gh','python','py','psql','node','npm','flutter','dart','docker','firebase'
foreach ($t in $tools) {
  $c = Get-Command $t -ErrorAction SilentlyContinue
  if ($c) { "$t -> $($c.Source)" } else { "$t -> ABSENT" }
}
py -0p                                   # versions de Python installées
winget list | Select-String 'Python|Git|PostgreSQL|Node|Android|Visual Studio|Docker'
Get-Service *postgres*                   # service PostgreSQL
""",
        "Résultat : Git, Node.js 20, Docker et PostgreSQL 18 étaient déjà présents. "
        "Il manquait Python 3.11, les Build Tools, Flutter, Android Studio, Firebase CLI et GitHub CLI.",
    ),
    (
        "Installer Python 3.11 et GitHub CLI",
        ["Python 3.11 est la version demandée par le projet (compatibilité InsightFace et onnxruntime). "
         "Il est installé à côté des autres versions de Python, sans les remplacer."],
        r"""
winget install --id Python.Python.3.11 -e --scope user --silent --accept-package-agreements --accept-source-agreements
winget install --id GitHub.cli -e --silent --accept-package-agreements --accept-source-agreements

py -3.11 --version                       # -> Python 3.11.9
""",
        None,
    ),
    (
        "Installer Visual Studio Build Tools (compilateur C++)",
        ["InsightFace contient du code C++/Cython qui doit être compilé à l'installation. "
         "On installe uniquement la charge de travail « Développement Desktop en C++ » (environ 6 Go). "
         "Windows demande une autorisation administrateur."],
        r"""
winget install --id Microsoft.VisualStudio.2022.BuildTools -e --accept-package-agreements --accept-source-agreements `
  --override "--wait --passive --norestart --add Microsoft.VisualStudio.Workload.VCTools --includeRecommended"

# Vérification
& "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe" `
  -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property displayName
""",
        None,
    ),
    (
        "PostgreSQL : utiliser la version 18 déjà installée",
        ["PostgreSQL 18 était déjà installé et son service démarre automatiquement. Il est compatible "
         "avec SQLAlchemy 2 et psycopg 3, donc la version 17 n'est pas installée en plus. "
         "On ajoute seulement le dossier bin au PATH pour avoir la commande psql."],
        r"""
Get-Service postgresql-x64-18            # Status : Running

$pg = 'C:\Program Files\PostgreSQL\18\bin'
$p  = [Environment]::GetEnvironmentVariable('Path','User')
[Environment]::SetEnvironmentVariable('Path', "$p;$pg", 'User')

psql --version                           # -> psql (PostgreSQL) 18.4
""",
        "Si PostgreSQL n'était pas installé : winget install --id PostgreSQL.PostgreSQL.17 -e",
    ),
    (
        "Créer l'environnement virtuel Python de l'application desktop",
        ["Les bibliothèques sont isolées dans une venv propre au projet (dossier desktop\\.venv). "
         "La liste est dans desktop\\requirements.txt."],
        r"""
cd C:\projet-ITIRC4\desktop
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip setuptools wheel
.\.venv\Scripts\python.exe -m pip install PySide6 onnxruntime opencv-python numpy SQLAlchemy `
  "psycopg[binary]" alembic firebase-admin APScheduler reportlab openpyxl python-dotenv pytest cython
""",
        "Pour activer la venv dans un terminal : .\\.venv\\Scripts\\Activate.ps1",
    ),
    (
        "Installer InsightFace et vérifier les imports",
        ["InsightFace s'installe une fois les Build Tools en place. On vérifie ensuite que toutes les "
         "bibliothèques s'importent, puis on fige les versions exactes dans requirements-lock.txt."],
        r"""
.\.venv\Scripts\python.exe -m pip install insightface

.\.venv\Scripts\python.exe -c "import insightface, onnxruntime, cv2, PySide6, sqlalchemy, psycopg, firebase_admin, apscheduler, reportlab, openpyxl; print('OK')"

.\.venv\Scripts\python.exe -m pip freeze | Out-File -Encoding utf8 requirements-lock.txt

# Réinstaller à l'identique sur une autre machine :
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt
""",
        "Le modèle buffalo_l (environ 300 Mo) se téléchargera automatiquement au premier lancement de la reconnaissance.",
    ),
    (
        "Installer le SDK Flutter",
        ["Flutter est récupéré depuis le dépôt officiel (branche stable) dans C:\\src\\flutter, "
         "puis ajouté au PATH utilisateur. Le premier lancement télécharge le SDK Dart."],
        r"""
New-Item -ItemType Directory -Force C:\src
git clone --depth 1 https://github.com/flutter/flutter.git -b stable C:\src\flutter

$p = [Environment]::GetEnvironmentVariable('Path','User')
[Environment]::SetEnvironmentVariable('Path', "$p;C:\src\flutter\bin", 'User')

flutter config --no-analytics
flutter --version                        # -> Flutter 3.50.2, Dart 3.14.2
""",
        None,
    ),
    (
        "Installer Firebase CLI et FlutterFire CLI",
        ["Firebase CLI s'installe avec npm (Node.js déjà présent). FlutterFire CLI s'installe avec Dart "
         "et sert à relier l'application Flutter au projet Firebase."],
        r"""
npm install -g firebase-tools
firebase --version                       # -> 15.38.1

dart pub global activate flutterfire_cli
$p = [Environment]::GetEnvironmentVariable('Path','User')
[Environment]::SetEnvironmentVariable('Path', "$p;$env:LOCALAPPDATA\Pub\Cache\bin", 'User')
flutterfire --version                    # -> 1.5.0
""",
        None,
    ),
    (
        "Installer Android Studio",
        ["Android Studio fournit le SDK Android, l'émulateur et le JDK utilisés par Flutter."],
        r"""
winget install --id Google.AndroidStudio -e --silent --accept-package-agreements --accept-source-agreements

# Vérification (installé dans C:\Program Files\Android\Android Studio)
Test-Path "$env:ProgramFiles\Android\Android Studio\bin\studio64.exe"   # -> True
""",
        "Le SDK Android n'est téléchargé qu'au premier lancement d'Android Studio (étape suivante).",
    ),
    (
        "Configurer le SDK Android et valider Flutter",
        ["Premier lancement d'Android Studio : assistant en mode « Standard » (télécharge le SDK Android, "
         "les outils et l'émulateur). Puis <i>More Actions &gt; SDK Manager &gt; SDK Tools</i> : cocher "
         "<b>Android SDK Command-line Tools (latest)</b> &gt; Apply. Enfin, accepter les licences Android et "
         "vérifier toute la chaîne avec flutter doctor."],
        r"""
flutter doctor --android-licenses        # répondre y à chaque licence
flutter doctor
# [OK] Flutter (Channel stable, 3.50.2)
# [OK] Android toolchain (Android SDK version 36.0.0)
# [OK] Visual Studio (Build Tools 2022 17.14.45)
# -> No issues found!
""",
        None,
    ),
    (
        "Firebase : connexion et création du projet",
        ["Le projet est créé dans la console Firebase avec le compte dédié <b>pythonitirc4@gmail.com</b> : "
         "<i>Créer un projet</i>, nom « Gestion absences faciale », identifiant "
         "<b>gestion-absences-faciale-2026</b> (crayon sous le nom), acceptation des conditions Firebase, "
         "Google Analytics désactivé, puis <i>Créer un projet</i>.",
         "Firebase CLI est ensuite reconnecté à ce compte. Sous PowerShell, on utilise <b>firebase.cmd</b> "
         "si l'exécution des scripts .ps1 est désactivée."],
        r"""
firebase.cmd logout
firebase.cmd login                       # répondre n, n puis autoriser dans le navigateur

firebase.cmd login:list                  # -> Logged in as pythonitirc4@gmail.com
firebase.cmd projects:list               # -> gestion-absences-faciale-2026 (n° 932211927315)
""",
        "Historique : un premier projet (gestion-absences-faciale) avait été créé sur un autre compte, il "
        "n'est plus utilisé. Un identifiant de projet ne peut jamais être réutilisé, d'où le suffixe -2026. "
        "Si plusieurs comptes Google sont ouverts dans le navigateur, forcer le bon avec "
        "https://console.firebase.google.com/?authuser=&lt;adresse du compte&gt;",
    ),
    (
        "Firebase : Authentication et Firestore (console)",
        ["<b>Authentication</b> : Créer &gt; Authentication &gt; Commencer, puis Mode de connexion &gt; "
         "Adresse e-mail/Mot de passe &gt; activer le premier interrupteur &gt; Enregistrer.",
         "<b>Firestore</b> : Créer &gt; Firestore Database &gt; Créer une base de données. Édition Standard, "
         "ID (default), emplacement <b>eur3 (Europe)</b> (définitif), mode production, pas de sauvegardes "
         "planifiées, puis Créer."],
        None,
        None,
    ),
    (
        "Firebase : règles de sécurité (ligne de commande)",
        ["Les règles sont versionnées dans le dossier <b>firebase\\</b> du projet (firestore.rules, "
         "storage.rules, firebase.json, .firebaserc) et déployées avec Firebase CLI. Un prof connecté ne peut "
         "créer que ses propres séances au statut « en_attente » et ne lit que les siennes. Le desktop "
         "utilise le SDK Admin, qui n'est pas soumis aux règles."],
        r"""
cd C:\projet-ITIRC4\firebase
firebase deploy --only firestore:rules --project gestion-absences-faciale-2026
# -> rules file firestore.rules compiled successfully
# -> released rules firestore.rules to cloud.firestore

# Plus tard, une fois Storage créé :
firebase deploy --only storage --project gestion-absences-faciale-2026
""",
        None,
    ),
    (
        "Clé de compte de service et test de connexion du desktop",
        ["Console Firebase : <i>Paramètres du projet &gt; Comptes de service &gt; Générer une nouvelle clé "
         "privée</i>. Le fichier JSON téléchargé est renommé et placé dans desktop\\secrets\\ (exclu de Git). "
         "Un petit script Python vérifie ensuite que le SDK Admin accède bien à Firestore et à Authentication."],
        r"""
Move-Item <dossier>\gestion-absences-faciale-2026-firebase-adminsdk-*.json `
          C:\projet-ITIRC4\desktop\secrets\service-account.json

# test (dans la venv)
import firebase_admin
from firebase_admin import auth, credentials, firestore
firebase_admin.initialize_app(credentials.Certificate(r"desktop\secrets\service-account.json"))
# -> Projet : gestion-absences-faciale-2026
# -> Firestore OK / Authentication OK
""",
        "Ne jamais envoyer ni publier cette clé. En cas de fuite : la supprimer dans Google Cloud "
        "(IAM &gt; Comptes de service &gt; Clés) puis en générer une nouvelle.",
    ),
    (
        "Autoriser les scripts PowerShell",
        ["Par défaut, Windows bloque les scripts .ps1 (politique Restricted) : l'activation de la venv et les "
         "commandes npm comme firebase échouent avec « l'exécution de scripts est désactivée ». On autorise les "
         "scripts locaux pour le compte utilisateur uniquement."],
        r"""
Set-ExecutionPolicy -Scope CurrentUser -ExecutionPolicy RemoteSigned -Force
Get-ExecutionPolicy                      # -> RemoteSigned
firebase --version                       # -> 15.38.1 (sans .cmd)
""",
        None,
    ),
    (
        "Protéger les secrets",
        ["Création du dossier desktop\\secrets\\ (destiné à la clé de compte de service) et d'un "
         ".gitignore à la racine qui exclut ce dossier, les fichiers .env, la venv et les fichiers de build."],
        r"""
New-Item -ItemType Directory -Force C:\projet-ITIRC4\desktop\secrets
# .gitignore : desktop/secrets/, .env, service-account*.json, desktop/.venv/, ...
""",
        None,
    ),
]

RESTE_A_FAIRE = [
    "Se connecter à GitHub : <font face='Courier'>gh auth login</font>.",
    "Firebase, <b>Authentication</b> : ajouter un utilisateur prof de test (onglet Utilisateurs).",
    "Firebase, <b>forfait Blaze</b> (carte bancaire) puis <b>alerte de budget</b> sur "
    "console.cloud.google.com/billing, prérequis pour Storage.",
    "Firebase, <b>Storage</b> : Créer &gt; Storage &gt; Commencer, mode production, puis "
    "<font face='Courier'>firebase deploy --only storage</font> depuis le dossier firebase\\.",
    "Une fois le projet Flutter créé : <font face='Courier'>flutterfire configure "
    "--project=gestion-absences-faciale-2026 --platforms=android</font>.",
    "Créer la base PostgreSQL du projet (le mot de passe de l'utilisateur postgres est celui choisi à "
    "l'installation de PostgreSQL 18) : <font face='Courier'>psql -U postgres -c \"CREATE DATABASE absences;\"</font>",
    "Activer la validation en deux étapes Google et créer un <b>mot de passe d'application Gmail</b> pour les "
    "alertes e-mail (SMTP).",
    "Optionnel : installer le plugin Python dans IntelliJ IDEA (ou PyCharm) et choisir "
    "desktop\\.venv comme interpréteur du projet.",
]
