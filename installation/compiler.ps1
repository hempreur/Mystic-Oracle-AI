# Compile l'exécutable, le contrôle, puis crée l'installateur. À lancer depuis la racine du projet :
#   powershell -ExecutionPolicy Bypass -File installation\compiler.ps1
$ErrorActionPreference = "Stop"
Set-Location (Split-Path $PSScriptRoot)
function Verifier($etape) { if ($LASTEXITCODE -ne 0) { throw "Échec : $etape" } }

if (-not (Test-Path .venv)) { py -3.12 -m venv .venv; Verifier "environnement Python 3.12" }
$python = ".venv\Scripts\python.exe"
& $python -m pip install --quiet -r requirements-dev.txt; Verifier "installation des dépendances"
& $python -m pytest -q; Verifier "tests"
& $python -m PyInstaller installation\mystic_oracle.spec --noconfirm; Verifier "compilation"

$p = Start-Process dist\MysticOracleAI\MysticOracleAI.exe "--autotest", "build\autotest" -PassThru -Wait
if ($p.ExitCode -ne 0) { Get-Content build\autotest\rapport.json; throw "Échec : contrôle de l'exécutable" }

$iscc = @("${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe", "$env:ProgramFiles\Inno Setup 6\ISCC.exe",
          "$env:LOCALAPPDATA\Programs\Inno Setup 6\ISCC.exe") | Where-Object { Test-Path $_ } | Select-Object -First 1
if (-not $iscc) { throw "Inno Setup 6 est nécessaire pour l'installateur : https://jrsoftware.org/isdl.php" }
$version = & $python -c "import mystic_oracle; print(mystic_oracle.__version__)"
& $iscc "/DVersion=$version" installation\installateur.iss; Verifier "installateur"
Write-Host "Terminé : dist\MysticOracleAI-$version-Installation.exe"
