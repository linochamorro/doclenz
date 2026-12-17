Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'

Add-Type -AssemblyName System.Windows.Forms
Add-Type -AssemblyName System.IO.Compression.FileSystem

function Get-Sha256Hex {
  param([string]$FilePath)
  $sha = [System.Security.Cryptography.SHA256]::Create()
  try {
    $stream = [System.IO.File]::OpenRead($FilePath)
    try {
      $hashBytes = $sha.ComputeHash($stream)
    } finally {
      $stream.Dispose()
    }
  } finally {
    $sha.Dispose()
  }
  return (-join ($hashBytes | ForEach-Object { $_.ToString('x2') }))
}

function New-RandomHex {
  param([int]$ByteCount)
  $bytes = New-Object byte[] $ByteCount
  $rng = [System.Security.Cryptography.RandomNumberGenerator]::Create()
  try {
    $rng.GetBytes($bytes)
  } finally {
    $rng.Dispose()
  }
  return (-join ($bytes | ForEach-Object { $_.ToString('x2') }))
}

function Test-PathInsideOrEqual {
  param([string]$Candidate, [string]$Parent)
  if ([string]::IsNullOrWhiteSpace($Parent)) { return $false }
  $candidateFull = [System.IO.Path]::GetFullPath($Candidate).TrimEnd('\', '/')
  $parentFull = [System.IO.Path]::GetFullPath($Parent).TrimEnd('\', '/')
  if ([string]::Equals($candidateFull, $parentFull, [System.StringComparison]::OrdinalIgnoreCase)) { return $true }
  return $candidateFull.StartsWith($parentFull + '\', [System.StringComparison]::OrdinalIgnoreCase)
}

function Test-DevelopmentFolderOrAncestor {
  param([string]$Path)
  $full = [System.IO.Path]::GetFullPath($Path)
  $root = [System.IO.Path]::GetPathRoot($full).TrimEnd('\', '/')
  $current = $full.TrimEnd('\', '/')
  while (-not [string]::IsNullOrWhiteSpace($current)) {
    if ((Test-Path -LiteralPath (Join-Path $current '.git')) -or
        (Test-Path -LiteralPath (Join-Path $current 'frontend\src'))) {
      return $true
    }
    if ([string]::Equals($current, $root, [System.StringComparison]::OrdinalIgnoreCase)) { break }
    $parent = Split-Path -Parent $current
    if ([string]::IsNullOrWhiteSpace($parent)) { break }
    $current = $parent.TrimEnd('\', '/')
  }
  return $false
}

function Import-DotEnvToProcess {
  param([string]$Path)
  if (-not (Test-Path -LiteralPath $Path -PathType Leaf)) { return }
  foreach ($line in Get-Content -LiteralPath $Path -Encoding UTF8) {
    $trimmed = $line.Trim()
    if ($trimmed.Length -eq 0 -or $trimmed.StartsWith('#')) { continue }
    $index = $trimmed.IndexOf('=')
    if ($index -lt 1) { continue }
    $key = $trimmed.Substring(0, $index).Trim()
    $value = $trimmed.Substring($index + 1).Trim()
    [Environment]::SetEnvironmentVariable($key, $value, 'Process')
  }
}

function Assert-SafePayloadRelativePath {
  param([string]$Relative)
  if ([string]::IsNullOrWhiteSpace($Relative)) { throw 'Ruta de payload vacia.' }
  if ($Relative.Contains('\') -or $Relative.StartsWith('/') -or $Relative -match '^[A-Za-z]:') {
    throw 'Ruta de payload invalida.'
  }
  $parts = $Relative.Split('/')
  $protectedSegments = @('data', '.backups', '.git', '.venv', 'node_modules', 'tests', 'reports', 'temporary', '.agents', '.pi', 'imp', 'imp2')
  foreach ($part in $parts) {
    if ($part -eq '' -or $part -eq '.' -or $part -eq '..') { throw 'Ruta de payload con traversal.' }
    if ($protectedSegments -contains $part.ToLowerInvariant()) { throw 'Ruta de payload protegida.' }
  }
  $name = $parts[$parts.Length - 1].ToLowerInvariant()
  if ($name -eq '.env' -or ($name.StartsWith('.env.') -and $name -ne '.env.example')) { throw 'Ruta de payload protegida.' }
  if ($name.EndsWith('.db') -or $name.Contains('.sqlite')) { throw 'Ruta de payload protegida.' }
  $lower = $Relative.ToLowerInvariant()
  if ($lower -eq 'docs/sdd' -or $lower.StartsWith('docs/sdd/')) { throw 'Ruta de payload protegida.' }
  if ($Relative -eq 'manifest.json') { throw 'Manifiesto no aplicable.' }
  $allowedExact = @('VERSION', 'backend/alembic.ini', 'backend/pyproject.toml', 'backend/uv.lock', '.env.example', 'tools/dist/Iniciar-DocLenz.bat', 'tools/dist/apply-update.ps1', 'tools/dist/Iniciar-DocLenz.vbs', 'tools/dist/Detener-DocLenz.bat')
  $allowedPrefix = @('backend/app/', 'backend/alembic/', 'frontend/dist/')
  $allowed = $allowedExact -contains $Relative
  if (-not $allowed) {
    foreach ($prefix in $allowedPrefix) {
      if ($Relative.StartsWith($prefix)) { $allowed = $true }
    }
  }
  if (-not $allowed) { throw 'Ruta fuera de la lista blanca.' }
}

function New-DocLenzShortcut {
  param([string]$LinkPath, [string]$TargetPath, [string]$WorkingDirectory, [string]$Arguments = '', [int]$WindowStyle = 1)
  try {
    $linkDir = Split-Path -Parent $LinkPath
    if (-not (Test-Path -LiteralPath $linkDir -PathType Container)) {
      New-Item -ItemType Directory -Path $linkDir -Force | Out-Null
    }
    $shell = New-Object -ComObject WScript.Shell
    $shortcut = $shell.CreateShortcut($LinkPath)
    $shortcut.TargetPath = $TargetPath
    if (-not [string]::IsNullOrWhiteSpace($Arguments)) {
      $shortcut.Arguments = $Arguments
    }
    $shortcut.WorkingDirectory = $WorkingDirectory
    $shortcut.Description = 'DocLenz'
    $shortcut.WindowStyle = $WindowStyle
    $shortcut.Save()
  } catch {
    Write-Warning ("No se pudo crear el acceso directo: " + $_.Exception.Message)
  }
}

$installerRoot = Split-Path -Parent $PSScriptRoot
$payloadCandidates = @(Get-ChildItem -LiteralPath $installerRoot -Filter 'doclenz-update-v*.zip' -File)
if ($payloadCandidates.Count -ne 1) {
  throw 'No se encontro exactamente un paquete de actualizacion junto al instalador.'
}
$payloadZip = $payloadCandidates[0].FullName

$dialog = New-Object System.Windows.Forms.FolderBrowserDialog
$dialog.Description = 'Selecciona la carpeta donde instalar DocLenz'
$dialog.ShowNewFolderButton = $true
$defaultPath = Join-Path $env:LOCALAPPDATA 'DocLenz'
$dialog.SelectedPath = $defaultPath
$owner = New-Object System.Windows.Forms.Form
$owner.TopMost = $true
$owner.ShowInTaskbar = $false
$owner.StartPosition = 'CenterScreen'
$owner.Opacity = 0
$owner.Show()
$owner.Hide()
try {
  $dialogResult = $dialog.ShowDialog($owner)
} finally {
  $owner.Dispose()
}
if ($dialogResult -ne [System.Windows.Forms.DialogResult]::OK) {
  Write-Host 'Instalacion cancelada por el usuario.'
  exit 1
}
$selected = $dialog.SelectedPath
if ([string]::IsNullOrWhiteSpace($selected)) {
  throw 'No se selecciono una carpeta destino.'
}

$destination = [System.IO.Path]::GetFullPath($selected)
$trimmedDestination = $destination.TrimEnd('\', '/')
$volumeRoot = [System.IO.Path]::GetPathRoot($destination).TrimEnd('\', '/')
if ([string]::Equals($trimmedDestination, $volumeRoot, [System.StringComparison]::OrdinalIgnoreCase)) {
  throw 'No se puede instalar en la raiz de una unidad.'
}
foreach ($systemPath in @($env:SystemRoot, $env:ProgramFiles, ${env:ProgramFiles(x86)}, $env:ProgramData, $env:USERPROFILE, $env:LOCALAPPDATA)) {
  if ([string]::IsNullOrWhiteSpace($systemPath)) { continue }
  $normalizedSystem = [System.IO.Path]::GetFullPath($systemPath).TrimEnd('\', '/')
  if ([string]::Equals($trimmedDestination, $normalizedSystem, [System.StringComparison]::OrdinalIgnoreCase)) {
    throw 'No se puede instalar directamente en una carpeta del sistema o del perfil.'
  }
  if ([string]::Equals($systemPath, $env:SystemRoot, [System.StringComparison]::OrdinalIgnoreCase) -or
      [string]::Equals($systemPath, $env:ProgramFiles, [System.StringComparison]::OrdinalIgnoreCase) -or
      [string]::Equals($systemPath, ${env:ProgramFiles(x86)}, [System.StringComparison]::OrdinalIgnoreCase) -or
      [string]::Equals($systemPath, $env:ProgramData, [System.StringComparison]::OrdinalIgnoreCase)) {
    if (Test-PathInsideOrEqual -Candidate $destination -Parent $systemPath) {
      throw 'No se puede instalar dentro de una carpeta del sistema.'
    }
  }
}
if (Test-DevelopmentFolderOrAncestor -Path $destination) {
  throw 'La carpeta elegida o una carpeta padre parece una carpeta de desarrollo. Elige otra carpeta.'
}
if (Test-Path -LiteralPath $destination -PathType Container) {
  foreach ($existingName in @('.env', 'VERSION', 'backend', 'data', '.backups')) {
    if (Test-Path -LiteralPath (Join-Path $destination $existingName)) {
      throw 'Ya existe una instalacion de DocLenz en esa carpeta. Usa Configuracion > Sistema > Actualizacion del sistema para actualizar sin sobrescribir datos.'
    }
  }
}

$workRoot = Join-Path ([System.IO.Path]::GetTempPath()) ('doclenz-install-' + [Guid]::NewGuid().ToString('N'))
$payloadDir = Join-Path $workRoot 'payload'
New-Item -ItemType Directory -Path $workRoot -Force | Out-Null
New-Item -ItemType Directory -Path $payloadDir -Force | Out-Null

try {
  $zipArchive = [System.IO.Compression.ZipFile]::OpenRead($payloadZip)
  try {
    foreach ($entry in $zipArchive.Entries) {
      $entryName = $entry.FullName.Replace('\', '/')
      if ($entryName.StartsWith('/') -or $entryName -match '^[A-Za-z]:' -or $entryName.Contains('\')) {
        throw 'El paquete contiene una ruta insegura.'
      }
      foreach ($entryPart in $entryName.Split('/')) {
        if ($entryPart -eq '..') { throw 'El paquete contiene traversal.' }
      }
    }
  } finally {
    $zipArchive.Dispose()
  }
  [System.IO.Compression.ZipFile]::ExtractToDirectory($payloadZip, $payloadDir)

  $manifestPath = Join-Path $payloadDir 'manifest.json'
  if (-not (Test-Path -LiteralPath $manifestPath -PathType Leaf)) {
    throw 'El paquete no contiene manifest.json.'
  }
  $manifest = Get-Content -LiteralPath $manifestPath -Raw -Encoding UTF8 | ConvertFrom-Json
  if ([string]$manifest.app -ne 'doclenz' -or [int]$manifest.format_version -ne 1) {
    throw 'Manifiesto de actualizacion invalido.'
  }
  $listed = @{}
  foreach ($item in @($manifest.files)) {
    $relative = [string]$item.path
    Assert-SafePayloadRelativePath -Relative $relative
    if ($listed.ContainsKey($relative)) { throw 'Manifiesto con rutas duplicadas.' }
    $listed[$relative] = $item
  }
  $actual = @{}
  $actualFiles = @(Get-ChildItem -LiteralPath $payloadDir -Recurse -File)
  foreach ($file in $actualFiles) {
    $relative = $file.FullName.Substring($payloadDir.Length + 1).Replace('\', '/')
    if ($relative -eq 'manifest.json') { continue }
    $actual[$relative] = $file
  }
  if ($listed.Count -ne $actual.Count) {
    throw 'El manifiesto no coincide con los archivos extraidos.'
  }
  foreach ($relative in $listed.Keys) {
    if (-not $actual.ContainsKey($relative)) { throw 'Falta un archivo listado en el manifiesto.' }
    $file = $actual[$relative]
    $hash = Get-Sha256Hex -FilePath $file.FullName
    $expectedHash = ([string]$listed[$relative].sha256).ToLowerInvariant()
    if ($hash -ne $expectedHash) { throw 'La verificacion SHA-256 del paquete fallo.' }
    if ([int64]$listed[$relative].size -ne $file.Length) { throw 'El tamano de un archivo del paquete no coincide.' }
  }

  New-Item -ItemType Directory -Path $destination -Force | Out-Null
  foreach ($relative in $actual.Keys) {
    $relativeWin = $relative.Replace('/', '\')
    $target = Join-Path $destination $relativeWin
    $targetParent = Split-Path -Parent $target
    if (-not (Test-Path -LiteralPath $targetParent -PathType Container)) {
      New-Item -ItemType Directory -Path $targetParent -Force | Out-Null
    }
    Copy-Item -LiteralPath $actual[$relative].FullName -Destination $target -Force
  }
} finally {
  if (Test-Path -LiteralPath $workRoot) {
    Remove-Item -LiteralPath $workRoot -Recurse -Force
  }
}

$toolsDir = Join-Path $destination 'tools'
$uvDir = Join-Path $toolsDir 'uv'
$uvExe = Join-Path $uvDir 'uv.exe'
$uvDownloadUrl = 'https://github.com/astral-sh/uv/releases/download/0.13.15/uv-x86_64-pc-windows-msvc.zip'
$uvExpectedSha256 = 'acd56d3aa1f34368c52f7f5d3230abdf3e17f43247c396c0096821f5219b5c6c'
if (Test-Path -LiteralPath $uvDir) {
  Remove-Item -LiteralPath $uvDir -Recurse -Force
}
New-Item -ItemType Directory -Path $uvDir -Force | Out-Null
$uvZip = Join-Path ([System.IO.Path]::GetTempPath()) ('doclenz-uv-' + [Guid]::NewGuid().ToString('N') + '.zip')
try {
  Invoke-WebRequest -Uri $uvDownloadUrl -OutFile $uvZip -UseBasicParsing
  $actualUvSha256 = Get-Sha256Hex -FilePath $uvZip
  if ($actualUvSha256 -ne $uvExpectedSha256) {
    throw 'La verificacion SHA-256 de uv fallo.'
  }
  Expand-Archive -LiteralPath $uvZip -DestinationPath $uvDir -Force
} finally {
  if (Test-Path -LiteralPath $uvZip) { Remove-Item -LiteralPath $uvZip -Force }
}
if (-not (Test-Path -LiteralPath $uvExe -PathType Leaf)) {
  $foundUv = @(Get-ChildItem -LiteralPath $uvDir -Filter 'uv.exe' -Recurse -File)
  if ($foundUv.Count -lt 1) { throw 'No se encontro uv.exe tras la descarga.' }
  Copy-Item -LiteralPath $foundUv[0].FullName -Destination $uvExe -Force
}
$resolvedUv = $uvExe

$pythonInstallDir = Join-Path $toolsDir 'python'
$uvCacheDir = Join-Path $toolsDir 'uv-cache'
$env:UV_PYTHON_INSTALL_DIR = $pythonInstallDir
$env:UV_CACHE_DIR = $uvCacheDir
& $resolvedUv python install 3.12
if ($LASTEXITCODE -ne 0) { throw 'No se pudo instalar Python 3.12 con uv.' }
$backendDir = Join-Path $destination 'backend'
& $resolvedUv sync --project $backendDir --no-dev
if ($LASTEXITCODE -ne 0) { throw 'No se pudieron instalar las dependencias del backend.' }

$dataDir = Join-Path $destination 'data'
$documentsDir = Join-Path $dataDir 'documents'
New-Item -ItemType Directory -Path $documentsDir -Force | Out-Null

$envPath = Join-Path $destination '.env'
if (-not (Test-Path -LiteralPath $envPath -PathType Leaf)) {
  $authSecret = New-RandomHex -ByteCount 32
  $forwardRoot = $destination.Replace('\', '/')
  $envLines = @(
    '# DocLenz local production configuration generated by installer.',
    'DOCLENZ_ENV=production',
    'DOCLENZ_DB_BACKEND=sqlite',
    "DOCLENZ_DB_URL=sqlite+pysqlite:///$forwardRoot/data/doclenz.db",
    "DOCLENZ_AUTH_SECRET=$authSecret",
    'DOCLENZ_HOST=127.0.0.1',
    'DOCLENZ_PORT=8000',
    "DOCLENZ_STORAGE_PATH=$forwardRoot/data/documents",
    "FASTEMBED_CACHE_PATH=$forwardRoot/data/models/embeddings",
    'DOCLENZ_CORS_ALLOWED_ORIGINS=http://127.0.0.1:8000,http://localhost:8000',
    'DOCLENZ_MANAGED_RESTART=1',
    'LLM_ENABLED=false',
    'LLM_PROVIDER=disabled'
  )
  $utf8NoBom = New-Object System.Text.UTF8Encoding -ArgumentList $false
  [System.IO.File]::WriteAllLines($envPath, $envLines, $utf8NoBom)
}

Import-DotEnvToProcess -Path $envPath
$venvPython = Join-Path (Join-Path (Join-Path $backendDir '.venv') 'Scripts') 'python.exe'
if (-not (Test-Path -LiteralPath $venvPython -PathType Leaf)) {
  throw 'No se creo el entorno Python aislado del backend.'
}
Push-Location -LiteralPath $backendDir
try {
  & $venvPython -m alembic upgrade head
  if ($LASTEXITCODE -ne 0) { throw 'No se pudieron aplicar las migraciones.' }

  & $venvPython -m app.adapters.ocr.model_assets
  if ($LASTEXITCODE -ne 0) { throw 'No se pudieron aprovisionar los modelos OCR locales de DocLenz.' }
  & $venvPython -m app.adapters.embeddings.model_assets
  if ($LASTEXITCODE -ne 0) {
    Write-Host 'Aviso: no se pudo descargar el modelo local de busqueda semantica. DocLenz funcionara en modo lexico y volvera a intentarlo al actualizar.'
  }

  Write-Host ''
  Write-Host 'Crea el administrador inicial de DocLenz: usuario, nombre visible, email opcional y contrasena (minimo 12 caracteres, dos veces).'
  $bootstrapReady = $false
  for ($attempt = 1; $attempt -le 3; $attempt++) {
    & $venvPython -m app.modules.auth.bootstrap
    if ($LASTEXITCODE -eq 0) {
      $bootstrapReady = $true
      break
    }
    if ($attempt -lt 3) {
      Write-Host ('No se pudo crear el administrador inicial (intento ' + $attempt + ' de 3). Revisa los datos e intentalo de nuevo.')
    }
  }
  if (-not $bootstrapReady) {
    throw 'No se pudo crear el administrador inicial de DocLenz.'
  }
} finally {
  Pop-Location
}

$launcherContent = @'
@echo off
call "%~dp0tools\dist\Iniciar-DocLenz.bat" %*
'@
$launcherPath = Join-Path $destination 'Iniciar-DocLenz.bat'
Set-Content -LiteralPath $launcherPath -Value $launcherContent -Encoding ASCII

$wscriptExe = Join-Path (Join-Path $env:SystemRoot 'System32') 'wscript.exe'
$vbsLauncher = Join-Path (Join-Path $toolsDir 'dist') 'Iniciar-DocLenz.vbs'
$vbsArguments = '"' + $vbsLauncher + '"'
$stopLauncher = Join-Path (Join-Path $toolsDir 'dist') 'Detener-DocLenz.bat'
$desktopDir = [Environment]::GetFolderPath('Desktop')
if (-not [string]::IsNullOrWhiteSpace($desktopDir)) {
  New-DocLenzShortcut -LinkPath (Join-Path $desktopDir 'DocLenz.lnk') -TargetPath $wscriptExe -Arguments $vbsArguments -WorkingDirectory $destination
}
$programsDir = [Environment]::GetFolderPath('Programs')
if (-not [string]::IsNullOrWhiteSpace($programsDir)) {
  $startMenuGroup = Join-Path $programsDir 'DocLenz'
  New-DocLenzShortcut -LinkPath (Join-Path $startMenuGroup 'DocLenz.lnk') -TargetPath $wscriptExe -Arguments $vbsArguments -WorkingDirectory $destination
  New-DocLenzShortcut -LinkPath (Join-Path $startMenuGroup 'Detener DocLenz.lnk') -TargetPath $stopLauncher -WorkingDirectory $destination -WindowStyle 7
}

Write-Host ('DocLenz se instalo correctamente en: ' + $destination)
Write-Host 'Ya puedes iniciar sesion en DocLenz con el administrador inicial que acabas de crear.'
Write-Host 'Inicia DocLenz desde el acceso directo "DocLenz" del Escritorio o Menu Inicio. Para detenerlo usa "Detener DocLenz".'
exit 0
