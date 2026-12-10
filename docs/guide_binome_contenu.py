"""Contenu du guide d'installation pour un nouveau PC (utilise par generer_pdf_installation.py)."""

TITRE = "Guide d'installation pas à pas — nouveau PC"
SORTIE = "guide_installation_binome.pdf"
PIED = "Guide d'installation — page"

INTRO = [
    "Projet : <b>Gestion des absences par reconnaissance faciale</b>. Ce guide reprend, dans l'ordre, tout "
    "ce qu'il faut faire sur un PC Windows neuf pour pouvoir développer : outils, base de données, "
    "Flutter, Android et Firebase. Compter environ 2 heures (surtout des téléchargements).",
    "Toutes les commandes se tapent dans <b>PowerShell</b>. Après chaque modification du PATH, "
    "<b>fermer et rouvrir PowerShell</b> pour que les nouvelles commandes soient reconnues.",
    "Les installations par <font face='Courier'>winget</font> peuvent afficher une fenêtre Windows demandant "
    "l'autorisation administrateur : il faut l'accepter.",
]

ETAT_FINAL = [
    ["Outil", "Version visée", "Rôle"],
    ["Git", "dernière", "Récupérer et versionner le code"],
    ["Python", "3.11.x", "Application desktop (obligatoire : 3.11, pas 3.12+)"],
    ["Visual Studio Build Tools", "2022, charge C++", "Compiler InsightFace"],
    ["PostgreSQL", "17 ou 18", "Base de données locale du desktop"],
    ["Node.js", "LTS", "Nécessaire pour Firebase CLI"],
    ["Firebase CLI / FlutterFire CLI", "dernières", "Projet Firebase, règles, liaison Flutter"],
    ["Flutter", "stable", "Application mobile"],
    ["Android Studio", "dernière", "SDK Android, émulateur, JDK"],
    ["Compte Google", "—", "Validation en deux étapes activée (obligatoire pour Firebase)"],
]

ETAPES = [
    (
        "Récupérer le projet",
        ["Copier le dossier du projet dans <b>C:\\projet-ITIRC4</b> (clé USB ou GitHub). <b>Ne pas copier</b> "
         "le dossier desktop\\.venv (il se recrée) ni desktop\\secrets\\ (chacun a ses propres clés).",
         "Le projet contient déjà : desktop\\requirements-lock.txt (versions exactes des bibliothèques), "
         "le dossier firebase\\ (règles de sécurité) et le .gitignore."],
        r"""
# Avec GitHub (une fois le dépôt créé) :
git clone <url-du-depot> C:\projet-ITIRC4
""",
        None,
    ),
    (
        "Vérifier ce qui est déjà installé",
        ["Pour ne rien installer deux fois. Noter les outils marqués ABSENT."],
        r"""
$tools = 'git','python','py','psql','node','npm','flutter','firebase'
foreach ($t in $tools) {
  $c = Get-Command $t -ErrorAction SilentlyContinue
  if ($c) { "$t -> $($c.Source)" } else { "$t -> ABSENT" }
}
py -0p                                   # versions de Python présentes
Get-Service *postgres*                   # PostgreSQL déjà installé ?
""",
        None,
    ),
    (
        "Installer Git et Python 3.11",
        ["Python 3.11 s'installe à côté des autres versions sans les remplacer."],
        r"""
winget install --id Git.Git -e --accept-package-agreements --accept-source-agreements
winget install --id Python.Python.3.11 -e --scope user --accept-package-agreements --accept-source-agreements

# Rouvrir PowerShell, puis :
git --version
py -3.11 --version                       # -> Python 3.11.x
""",
        None,
    ),
    (
        "Installer Visual Studio Build Tools (C++)",
        ["Obligatoire pour installer InsightFace (environ 6 Go, 10 à 20 minutes)."],
        r"""
winget install --id Microsoft.VisualStudio.2022.BuildTools -e --accept-package-agreements `
  --accept-source-agreements `
  --override "--wait --passive --norestart --add Microsoft.VisualStudio.Workload.VCTools --includeRecommended"
""",
        None,
    ),
    (
        "Installer PostgreSQL et créer la base",
        ["Pendant l'installation, <b>noter le mot de passe</b> choisi pour l'utilisateur postgres. "
         "Garder le port 5432. Si PostgreSQL est déjà installé, passer directement à l'ajout au PATH."],
        r"""
winget install --id PostgreSQL.PostgreSQL.17 -e --accept-package-agreements --accept-source-agreements

# Ajouter psql au PATH (adapter 17 ou 18 selon la version installée)
$pg = 'C:\Program Files\PostgreSQL\17\bin'
$p  = [Environment]::GetEnvironmentVariable('Path','User')
[Environment]::SetEnvironmentVariable('Path', "$p;$pg", 'User')

# Rouvrir PowerShell, puis (le mot de passe postgres est demandé) :
psql -U postgres -c "CREATE DATABASE absences;"
""",
        None,
    ),
    (
        "Créer l'environnement Python du desktop",
        ["On réinstalle exactement les mêmes versions que sur le premier PC grâce à requirements-lock.txt. "
         "InsightFace est compilé à cette étape (quelques minutes)."],
        r"""
cd C:\projet-ITIRC4\desktop
py -3.11 -m venv .venv
.\.venv\Scripts\python.exe -m pip install --upgrade pip setuptools wheel
.\.venv\Scripts\python.exe -m pip install -r requirements-lock.txt

# Vérification
.\.venv\Scripts\python.exe -c "import insightface, onnxruntime, cv2, PySide6, sqlalchemy, psycopg, firebase_admin; print('OK')"
""",
        "Le modèle buffalo_l (environ 300 Mo) se téléchargera tout seul au premier lancement de la reconnaissance.",
    ),
    (
        "Installer Node.js, Firebase CLI et Flutter",
        ["Flutter est cloné depuis le dépôt officiel dans C:\\src\\flutter puis ajouté au PATH."],
        r"""
winget install --id OpenJS.NodeJS.LTS -e --accept-package-agreements --accept-source-agreements
# Rouvrir PowerShell
npm install -g firebase-tools

New-Item -ItemType Directory -Force C:\src
git clone --depth 1 https://github.com/flutter/flutter.git -b stable C:\src\flutter
$p = [Environment]::GetEnvironmentVariable('Path','User')
[Environment]::SetEnvironmentVariable('Path', "$p;C:\src\flutter\bin;$env:LOCALAPPDATA\Pub\Cache\bin", 'User')

# Rouvrir PowerShell
flutter --version                        # télécharge le SDK Dart au premier lancement
dart pub global activate flutterfire_cli
firebase --version
flutterfire --version
""",
        None,
    ),
    (
        "Installer Android Studio et valider Flutter",
        ["1. Installer Android Studio. 2. L'ouvrir une première fois et suivre l'assistant en mode "
         "<b>Standard</b> (télécharge le SDK). 3. <i>More Actions &gt; SDK Manager &gt; onglet SDK Tools</i> : "
         "cocher <b>Android SDK Command-line Tools (latest)</b> &gt; Apply. 4. Accepter les licences."],
        r"""
winget install --id Google.AndroidStudio -e --accept-package-agreements --accept-source-agreements

# Après l'assistant et les Command-line Tools :
flutter doctor --android-licenses        # répondre y à chaque licence
flutter doctor                           # objectif : "No issues found!"
""",
        None,
    ),
    (
        "Préparer le compte Google (évite les erreurs 403)",
        ["Sur le premier PC, la création du projet a été bloquée trois fois. Faire ces trois actions "
         "<b>avant</b> de créer le projet, avec le compte Google qui possédera le projet :",
         "1. <b>Validation en deux étapes</b> : myaccount.google.com/security &gt; Validation en deux étapes "
         "&gt; Activer (numéro de téléphone + code SMS). Firebase l'exige désormais.",
         "2. <b>Conditions Google Cloud</b> : ouvrir console.cloud.google.com, choisir le pays, cocher "
         "l'acceptation des conditions, puis Accepter et continuer.",
         "3. <b>Navigateur</b> : si plusieurs comptes Google sont ouverts, toujours vérifier l'avatar en haut "
         "à droite de la console, ou forcer le compte avec "
         "console.firebase.google.com/?authuser=&lt;adresse du compte&gt;"],
        None,
        None,
    ),
    (
        "Connecter Firebase CLI et créer le projet",
        ["Création du projet dans la console : console.firebase.google.com &gt; <b>Créer un projet</b>. "
         "Saisir le nom, puis vérifier l'<b>identifiant</b> affiché en dessous (cliquer sur le crayon pour le "
         "changer). Il doit être unique au monde et ne pourra plus être modifié. Accepter les conditions "
         "Firebase, <b>désactiver Google Analytics</b>, puis Créer le projet.",
         "Attention : l'identifiant gestion-absences-faciale est déjà pris. En choisir un autre, par exemple "
         "absences-itirc4-&lt;initiales&gt;."],
        r"""
firebase logout                          # si un autre compte était connecté
firebase login                           # ouvre le navigateur : choisir le bon compte
firebase login:list                      # vérifier le compte connecté
firebase projects:list                   # le nouveau projet doit apparaître
""",
        None,
    ),
    (
        "Activer Authentication et créer Firestore",
        ["<b>Authentication</b> : menu Créer &gt; Authentication &gt; Commencer. Onglet Mode de connexion &gt; "
         "Adresse e-mail/Mot de passe &gt; activer le <b>premier</b> interrupteur &gt; Enregistrer. Onglet "
         "Utilisateurs &gt; Ajouter un utilisateur (un prof de test).",
         "<b>Firestore</b> : Créer &gt; Firestore Database &gt; Créer une base de données. Édition Standard &gt; "
         "Suivant. ID (default), emplacement <b>eur3 (Europe)</b> (définitif) &gt; Suivant. Mode production &gt; "
         "Suivant. Pas de sauvegardes planifiées &gt; Créer."],
        None,
        None,
    ),
    (
        "Déployer les règles Firestore",
        ["Les règles sont déjà écrites dans le dossier firebase\\ du projet. Il suffit d'y mettre le nouvel "
         "identifiant de projet, puis de les déployer."],
        r"""
cd C:\projet-ITIRC4\firebase
# Ouvrir .firebaserc et remplacer l'identifiant :
#   { "projects": { "default": "<nouvel-identifiant>" } }
notepad .firebaserc

firebase deploy --only firestore:rules
# -> released rules firestore.rules to cloud.firestore
""",
        None,
    ),
    (
        "Activer Blaze puis créer Storage",
        ["Storage (pour les photos) exige le forfait <b>Blaze</b>. Le niveau gratuit suffit au projet, mais "
         "une carte bancaire est demandée.",
         "1. En bas du menu de gauche : <b>Mettre à niveau</b> &gt; Blaze &gt; ajouter la carte. "
         "2. Sur console.cloud.google.com/billing &gt; Budgets et alertes &gt; Créer un budget (par exemple 1 €, "
         "alertes à 50, 90 et 100 %). 3. Créer &gt; Storage &gt; Commencer, même région que Firestore si "
         "possible, mode production."],
        r"""
cd C:\projet-ITIRC4\firebase
firebase deploy --only storage
""",
        None,
    ),
    (
        "Récupérer la clé de compte de service",
        ["Roue dentée à côté de « Vue d'ensemble du projet » &gt; Paramètres du projet &gt; onglet "
         "<b>Comptes de service</b> &gt; Générer une nouvelle clé privée &gt; Générer la clé.",
         "Renommer le fichier téléchargé en <b>service-account.json</b> et le placer dans "
         "C:\\projet-ITIRC4\\desktop\\secrets\\. Ne jamais l'envoyer ni le mettre sur GitHub : il donne un "
         "accès total au projet (le .gitignore l'exclut déjà)."],
        None,
        None,
    ),
    (
        "Relier l'application Flutter et préparer les e-mails",
        ["<b>Flutter</b> : une fois le projet mobile créé, lancer flutterfire configure dans son dossier. "
         "Il enregistre l'application Android et génère lib/firebase_options.dart.",
         "<b>E-mails d'alerte</b> : sur le compte Gmail qui enverra les alertes (validation en deux étapes "
         "activée), ouvrir myaccount.google.com/apppasswords et créer un mot de passe d'application. "
         "Le noter dans le fichier .env du desktop, jamais dans le code."],
        r"""
cd C:\projet-ITIRC4\mobile
flutterfire configure --project=<nouvel-identifiant> --platforms=android
""",
        None,
    ),
]

RESTE_A_FAIRE = [
    "<b>flutter doctor</b> affiche « No issues found! ».",
    "La commande Python de vérification (étape 6) affiche <b>OK</b>.",
    "<font face='Courier'>psql -U postgres -l</font> liste la base <b>absences</b>.",
    "<font face='Courier'>firebase projects:list</font> affiche le nouveau projet.",
    "Dans la console Firebase : Authentication activé avec un prof de test, Firestore en eur3, Storage créé.",
    "<b>desktop\\secrets\\service-account.json</b> est présent.",
]
TITRE_FIN = "Liste de contrôle finale"
