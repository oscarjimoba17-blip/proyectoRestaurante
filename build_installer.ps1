$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

$runningApp = Get-Process POSRestaurante -ErrorAction SilentlyContinue
if ($runningApp) {
    throw "Cierra POS Restaurante y vuelve a ejecutar este script. Windows no puede reemplazar los archivos mientras la aplicación está abierta."
}

$pythonCommand = Get-Command python -ErrorAction SilentlyContinue
$pythonLocal = "$env:LOCALAPPDATA\Programs\Python\Python314\python.exe"
$pythonExe = if (Test-Path $pythonLocal) { $pythonLocal } elseif ($pythonCommand) { $pythonCommand.Source } else { $null }
if (-not (Test-Path $pythonExe)) {
    throw "No encuentro Python. Instala Python o revisa la ruta configurada en build_installer.ps1."
}

Write-Host "Instalando dependencias y PyInstaller..."
& $pythonExe -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw "Falló la instalación de requirements.txt." }
& $pythonExe -m pip install pyinstaller
if ($LASTEXITCODE -ne 0) { throw "No se pudo instalar PyInstaller." }

Write-Host "Empaquetando el servidor y la interfaz..."
$buildRoot = Join-Path $env:TEMP ("POSRestaurante-build-" + [guid]::NewGuid().ToString("N"))
$pyinstallerWork = Join-Path $buildRoot "work"
$pyinstallerDist = Join-Path $buildRoot "dist"
New-Item -ItemType Directory -Path $buildRoot -Force | Out-Null
& $pythonExe -m PyInstaller --noconfirm --clean --onedir --name POSRestaurante `
    --workpath $pyinstallerWork `
    --distpath $pyinstallerDist `
    --add-data "index.html;." `
    main.py
if ($LASTEXITCODE -ne 0) { throw "PyInstaller no pudo empaquetar la aplicación." }
if (-not (Test-Path (Join-Path $pyinstallerDist "POSRestaurante\POSRestaurante.exe"))) {
    throw "No se encontró POSRestaurante.exe después del empaquetado."
}

$compiler = Get-Command ISCC.exe -ErrorAction SilentlyContinue
if (-not $compiler) {
    $knownPaths = @(
        "$env:ProgramFiles\Inno Setup 7\ISCC.exe",
        "${env:ProgramFiles(x86)}\Inno Setup 7\ISCC.exe",
        "${env:ProgramFiles(x86)}\Inno Setup 6\ISCC.exe",
        "$env:ProgramFiles\Inno Setup 6\ISCC.exe"
    )
    $compilerPath = $knownPaths | Where-Object { Test-Path $_ } | Select-Object -First 1
} else {
    $compilerPath = $compiler.Source
}

if (-not $compilerPath) {
    Write-Host "La aplicación quedó empaquetada en: $(Join-Path $pyinstallerDist 'POSRestaurante\POSRestaurante.exe')"
    Write-Host "Falta Inno Setup 6, por eso todavía no se generó Setup.exe."
    Write-Host "Instálalo desde https://jrsoftware.org/isinfo.php y vuelve a ejecutar este archivo."
    exit 0
}

Write-Host "Creando instalador de Windows..."
$env:POS_RESTAURANTE_BUILD = $buildRoot
try {
    & $compilerPath packaging\POSRestaurante.iss
} finally {
    Remove-Item Env:\POS_RESTAURANTE_BUILD -ErrorAction SilentlyContinue
}
if ($LASTEXITCODE -ne 0) { throw "Inno Setup no pudo crear el instalador. Revisa el error anterior." }
$setupPath = Join-Path $buildRoot "installer-output\POSRestaurante-Setup.exe"
if (-not (Test-Path $setupPath)) { throw "ISCC terminó, pero no se encontró el instalador: $setupPath" }
Write-Host "Aplicación empaquetada: $(Join-Path $pyinstallerDist 'POSRestaurante\POSRestaurante.exe')"
$projectInstallerDir = Join-Path $PSScriptRoot "installer-output"
New-Item -ItemType Directory -Path $projectInstallerDir -Force | Out-Null
$projectSetupPath = Join-Path $projectInstallerDir "POSRestaurante-Setup.exe"
Copy-Item -LiteralPath $setupPath -Destination $projectSetupPath -Force
Write-Host "Instalador listo: $projectSetupPath"
