<#
  Verification de l'environnement de developpement (projet Gestion des absences).
  A lancer depuis la racine du projet, par chacun des deux membres du binome :

      powershell -ExecutionPolicy Bypass -File .\outils\verifier_env.ps1
      powershell -ExecutionPolicy Bypass -File .\outils\verifier_env.ps1 -Complet   # + flutter doctor (plus lent)

  Ou plus simplement : double-cliquer sur outils\verifier_env.cmd

  Chaque ligne affiche OK, ATTENTION ou A FAIRE.
  L'EMPREINTE en fin de rapport resume les versions : elle doit etre identique sur les deux machines.
  Le rapport est aussi enregistre dans outils\rapports\rapport_<MACHINE>_<date>.txt
  et la fenetre attend Entree avant de se fermer (option -SansPause pour l'eviter).
#>
param([switch]$Complet, [switch]$SansPause)

$ErrorActionPreference = 'SilentlyContinue'
$racine = Split-Path -Parent $PSScriptRoot
$env:Path = [Environment]::GetEnvironmentVariable('Path','Machine') + ';' + [Environment]::GetEnvironmentVariable('Path','User')

# Versions de reference du projet (a mettre a jour ensemble si on change d'outil)
$PROJET_FIREBASE = 'gestion-absences-faciale-2026'
$ATTENDU = @{
    python      = '3.11.'
    flutter     = '3.50.2'
    dart        = '3.14.2'
    flutterfire = '1.5.0'
    node_min    = 20
    postgres_min = 17
}

$resultats = New-Object System.Collections.ArrayList
$empreinte = New-Object System.Collections.ArrayList
$nbAFaire = 0

function Ajouter($etat, $element, $detail) {
    [void]$script:resultats.Add([pscustomobject]@{ Etat = $etat; Element = $element; Detail = $detail })
    if ($etat -eq 'A FAIRE') { $script:nbAFaire++ }
}
function Premiere($bloc) { try { (& $bloc 2>&1 | Select-Object -First 1 | Out-String).Trim() } catch { '' } }

Write-Host "Verification en cours (environ 1 minute)..." -ForegroundColor Cyan

# --- 1. Outils communs ---------------------------------------------------------
$v = Premiere { git --version }
if ($v -match '(\d+\.\d+\.\d+)') { Ajouter 'OK' 'Git' $Matches[1] } else { Ajouter 'A FAIRE' 'Git' 'non installe' }

$v = Premiere { gh --version }
if ($v -match '(\d+\.\d+\.\d+)') { Ajouter 'OK' 'GitHub CLI' $Matches[1] } else { Ajouter 'ATTENTION' 'GitHub CLI' 'optionnel, non installe' }

$pol = Get-ExecutionPolicy -Scope CurrentUser
if ($pol -eq 'RemoteSigned' -or $pol -eq 'Unrestricted') { Ajouter 'OK' 'PowerShell scripts' "$pol (CurrentUser)" }
else { Ajouter 'A FAIRE' 'PowerShell scripts' "$pol -> Set-ExecutionPolicy -Scope CurrentUser RemoteSigned" }

# --- 2. Python / desktop -------------------------------------------------------
$v = Premiere { py -3.11 --version }
if ($v -match '3\.11\.\d+') { Ajouter 'OK' 'Python 3.11' $Matches[0]; [void]$empreinte.Add("python=" + $Matches[0]) }
else { Ajouter 'A FAIRE' 'Python 3.11' 'introuvable (py -3.11)' }

$vswhere = "${env:ProgramFiles(x86)}\Microsoft Visual Studio\Installer\vswhere.exe"
$bt = if (Test-Path $vswhere) { & $vswhere -products * -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property displayName | Select-Object -First 1 } else { '' }
if ($bt) { Ajouter 'OK' 'Build Tools C++' $bt } else { Ajouter 'A FAIRE' 'Build Tools C++' 'charge "Developpement Desktop en C++" absente' }

$py = Join-Path $racine 'desktop\.venv\Scripts\python.exe'
if (Test-Path $py) {
    $v = Premiere { & $py --version }
    if ($v -match '3\.11') { Ajouter 'OK' 'Venv desktop' $v } else { Ajouter 'A FAIRE' 'Venv desktop' "$v (doit etre 3.11)" }

    $imp = Premiere { & $py -c "import insightface, onnxruntime, cv2, PySide6, sqlalchemy, psycopg, alembic, firebase_admin, apscheduler, reportlab, openpyxl, dotenv, pytest; print('OK')" }
    if ($imp -eq 'OK') { Ajouter 'OK' 'Imports Python' '13 bibliotheques' } else { Ajouter 'A FAIRE' 'Imports Python' $imp }

    $lock = Join-Path $racine 'desktop\requirements-lock.txt'
    if (Test-Path $lock) {
        $norm = { param($l) ($l -replace '\s', '').ToLower() }
        $attendus = Get-Content $lock | Where-Object { $_ -match '==' } | ForEach-Object { & $norm $_ }
        $installes = & $py -m pip freeze 2>$null | Where-Object { $_ -match '==' } | ForEach-Object { & $norm $_ }
        $manquants = @($attendus | Where-Object { $installes -notcontains $_ })
        if ($manquants.Count -eq 0) { Ajouter 'OK' 'Versions pip' "identiques a requirements-lock.txt ($($attendus.Count) paquets)" }
        else { Ajouter 'A FAIRE' 'Versions pip' ("$($manquants.Count) differences, ex. " + (($manquants | Select-Object -First 3) -join ', ') + " -> pip install -r desktop\requirements-lock.txt") }
        $hash = [BitConverter]::ToString((New-Object Security.Cryptography.SHA1Managed).ComputeHash([Text.Encoding]::UTF8.GetBytes(($installes | Sort-Object) -join "`n"))).Replace('-','').Substring(0,8)
        [void]$empreinte.Add("pip=$hash")
    }
} else { Ajouter 'A FAIRE' 'Venv desktop' 'absente -> py -3.11 -m venv desktop\.venv puis pip install -r desktop\requirements-lock.txt' }

$cle = Join-Path $racine 'desktop\secrets\service-account.json'
if (Test-Path $cle) {
    $pid_cle = (Get-Content $cle -Raw | ConvertFrom-Json).project_id
    if ($pid_cle -eq $PROJET_FIREBASE) { Ajouter 'OK' 'Cle de service' "presente ($pid_cle)" } else { Ajouter 'A FAIRE' 'Cle de service' "mauvais projet : $pid_cle" }
} else { Ajouter 'A FAIRE' 'Cle de service' 'absente de desktop\secrets\ (a transmettre en prive, jamais par Git)' }

# --- 3. Base de donnees --------------------------------------------------------
$v = Premiere { psql --version }
if ($v -match '(\d+)\.(\d+)') {
    $maj = [int]$Matches[1]
    if ($maj -ge $ATTENDU.postgres_min) { Ajouter 'OK' 'PostgreSQL (psql)' "$($Matches[0])"; [void]$empreinte.Add("postgres=$maj") }
    else { Ajouter 'A FAIRE' 'PostgreSQL (psql)' "$($Matches[0]) (minimum $($ATTENDU.postgres_min))" }
} else { Ajouter 'A FAIRE' 'PostgreSQL (psql)' 'psql introuvable (installer PostgreSQL ou ajouter ...\PostgreSQL\<version>\bin au PATH)' }

$svc = Get-Service postgresql* | Select-Object -First 1
if ($svc -and $svc.Status -eq 'Running') { Ajouter 'OK' 'Service PostgreSQL' "$($svc.Name) demarre" }
elseif ($svc) { Ajouter 'A FAIRE' 'Service PostgreSQL' "$($svc.Name) : $($svc.Status)" }
else { Ajouter 'A FAIRE' 'Service PostgreSQL' 'aucun service trouve' }

# --- 4. Mobile -----------------------------------------------------------------
$v = Premiere { node -v }
if ($v -match 'v(\d+)\.') {
    if ([int]$Matches[1] -ge $ATTENDU.node_min) { Ajouter 'OK' 'Node.js' $v } else { Ajouter 'A FAIRE' 'Node.js' "$v (minimum $($ATTENDU.node_min))" }
} else { Ajouter 'A FAIRE' 'Node.js' 'non installe' }

$v = Premiere { firebase.cmd --version }
if ($v -match '^\d+\.\d+\.\d+') { Ajouter 'OK' 'Firebase CLI' $v } else { Ajouter 'A FAIRE' 'Firebase CLI' 'npm install -g firebase-tools' }

$v = Premiere { flutter --version }
if ($v -match 'Flutter (\d+\.\d+\.\d+)') {
    $fv = $Matches[1]
    if ($fv -eq $ATTENDU.flutter) { Ajouter 'OK' 'Flutter' $fv } else { Ajouter 'A FAIRE' 'Flutter' "$fv (attendu $($ATTENDU.flutter)) -> se mettre d'accord sur la version" }
    [void]$empreinte.Add("flutter=$fv")
} else { Ajouter 'A FAIRE' 'Flutter' 'flutter introuvable (C:\src\flutter\bin dans le PATH ?)' }

$v = Premiere { dart --version }
if ($v -match '(\d+\.\d+\.\d+)') {
    if ($Matches[1] -eq $ATTENDU.dart) { Ajouter 'OK' 'Dart' $Matches[1] } else { Ajouter 'ATTENTION' 'Dart' "$($Matches[1]) (attendu $($ATTENDU.dart))" }
} else { Ajouter 'A FAIRE' 'Dart' 'introuvable' }

$v = (flutterfire.bat --version 2>&1 | Out-String)
if ($v -match '(?m)^\s*(\d+\.\d+\.\d+)\s*$') {
    if ($Matches[1] -eq $ATTENDU.flutterfire) { Ajouter 'OK' 'FlutterFire CLI' $Matches[1] } else { Ajouter 'ATTENTION' 'FlutterFire CLI' "$($Matches[1]) (attendu $($ATTENDU.flutterfire))" }
} else { Ajouter 'A FAIRE' 'FlutterFire CLI' 'dart pub global activate flutterfire_cli' }

if (Test-Path "$env:ProgramFiles\Android\Android Studio\bin\studio64.exe") { Ajouter 'OK' 'Android Studio' 'installe' } else { Ajouter 'A FAIRE' 'Android Studio' 'non installe' }
if (Test-Path "$env:LOCALAPPDATA\Android\Sdk\platform-tools\adb.exe") { Ajouter 'OK' 'SDK Android' 'present' } else { Ajouter 'A FAIRE' 'SDK Android' 'lancer Android Studio une fois (assistant Standard)' }

if ($Complet) {
    $doc = (flutter doctor 2>&1 | Out-String)
    if ($doc -match 'No issues found') { Ajouter 'OK' 'flutter doctor' 'No issues found' }
    else { Ajouter 'A FAIRE' 'flutter doctor' (($doc -split "`n" | Where-Object { $_ -match '^\[[!X]\]' }) -join ' / ') }
}

# --- 5. Firebase et depot ------------------------------------------------------
$v = (firebase.cmd login:list 2>&1 | Out-String)
if ($v -match 'Logged in as (\S+)') { Ajouter 'OK' 'Firebase connecte' $Matches[1] } else { Ajouter 'A FAIRE' 'Firebase connecte' 'firebase login' }

$v = (firebase.cmd projects:list 2>&1 | Out-String)
if ($v -match [regex]::Escape($PROJET_FIREBASE)) { Ajouter 'OK' 'Acces projet Firebase' $PROJET_FIREBASE }
else { Ajouter 'A FAIRE' 'Acces projet Firebase' "$PROJET_FIREBASE invisible -> se faire ajouter comme membre du projet" }

Push-Location $racine
$commit = (git rev-parse --short HEAD 2>$null)
$branche = (git rev-parse --abbrev-ref HEAD 2>$null)
Pop-Location
if ($commit) { Ajouter 'OK' 'Depot Git' "branche $branche, commit $commit"; [void]$empreinte.Add("git=$commit") }
else { Ajouter 'ATTENTION' 'Depot Git' 'pas de depot Git dans ce dossier' }

# --- Rapport -------------------------------------------------------------------
$lignes = New-Object System.Collections.ArrayList
function Sortie($texte, $couleur = 'Gray') { Write-Host $texte -ForegroundColor $couleur; [void]$script:lignes.Add($texte) }

Sortie ""
Sortie "=== Rapport : $env:COMPUTERNAME, $(Get-Date -Format 'dd/MM/yyyy HH:mm') ===" 'Cyan'
foreach ($r in $resultats) {
    $couleur = switch ($r.Etat) { 'OK' { 'Green' } 'ATTENTION' { 'Yellow' } default { 'Red' } }
    Sortie ("[{0,-9}] {1,-22} {2}" -f $r.Etat, $r.Element, $r.Detail) $couleur
}
Sortie ""
$texte = ($empreinte | Sort-Object) -join ' | '
Sortie "EMPREINTE : $texte" 'Cyan'
Sortie "(comparez cette ligne entre les deux machines : elle doit etre identique)"
Sortie ""
if ($nbAFaire -eq 0) { Sortie "Environnement pret." 'Green' }
else { Sortie "$nbAFaire point(s) a corriger." 'Red' }

# Enregistrement du rapport dans un fichier texte
$dossier = Join-Path $PSScriptRoot 'rapports'
New-Item -ItemType Directory -Force $dossier | Out-Null
$fichier = Join-Path $dossier ("rapport_{0}_{1}.txt" -f $env:COMPUTERNAME, (Get-Date -Format 'yyyy-MM-dd_HHmm'))
$lignes | Set-Content -Path $fichier -Encoding UTF8
Write-Host ""
Write-Host "Rapport enregistre : $fichier" -ForegroundColor Cyan

if (-not $SansPause) {
    Write-Host ""
    [void](Read-Host "Appuyez sur Entree pour fermer")
}
