@echo off
rem Double-cliquer sur ce fichier pour verifier l'environnement de developpement.
rem Le rapport s'affiche, puis est enregistre dans outils\rapports\.
cd /d "%~dp0.."
powershell -NoProfile -ExecutionPolicy Bypass -File "%~dp0verifier_env.ps1" %*
