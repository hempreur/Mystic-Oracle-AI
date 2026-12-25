# Signe un fichier avec le certificat fourni par les secrets SIGNATURE_PFX (base64) et SIGNATURE_MOT_DE_PASSE.
param([Parameter(Mandatory)][string]$Fichier)
$ErrorActionPreference = "Stop"
$outil = Get-ChildItem "${env:ProgramFiles(x86)}\Windows Kits\10\bin\*\x64\signtool.exe" | Sort-Object FullName | Select-Object -Last 1
if (-not $outil) { throw "signtool.exe est introuvable" }
$pfx = Join-Path ([IO.Path]::GetTempPath()) "$([guid]::NewGuid()).pfx"
try {
    [IO.File]::WriteAllBytes($pfx, [Convert]::FromBase64String($env:SIGNATURE_PFX))
    & $outil.FullName sign /f $pfx /p $env:SIGNATURE_MOT_DE_PASSE /fd SHA256 /tr http://timestamp.digicert.com /td SHA256 $Fichier
    if ($LASTEXITCODE) { throw "La signature a échoué" }
    & $outil.FullName verify /pa $Fichier
    if ($LASTEXITCODE) { throw "La signature n'est pas reconnue" }
} finally { Remove-Item $pfx -ErrorAction SilentlyContinue }
