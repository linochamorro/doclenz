param(
  [Parameter(Mandatory = $true)][string]$AppRoot,
  [Parameter(Mandatory = $true)][string]$JobDir,
  [int]$ServerPid = 0,
  [int]$Port = 8000,
  [bool]$NoBrowser = $true
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'Stop'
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

function Set-UpdateStatus {
  param([string]$Root, [string]$Status)
  $statusPath = Join-Path $Root '.update-status.json'
  $text = '{"status":"' + $Status + '"}'
  $encoding = New-Object System.Text.UTF8Encoding -ArgumentList $false
  [System.IO.File]::WriteAllText($statusPath, $text, $encoding)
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

function Assert-SafeRelativePath {
  param([string]$Relative)
  if ([string]::IsNullOrWhiteSpace($Relative)) { throw 'Ruta relativa vacia.' }
  if ($Relative.Contains('\')) { throw 'Ruta relativa con separador invalido.' }
  if ($Relative.StartsWith('/')) { throw 'Ruta relativa absoluta.' }
  if ($Relative -match '^[A-Za-z]:') { throw 'Ruta relativa con unidad.' }
  $parts = $Relative.Split('/')
  $protectedSegments = @('data', '.backups', '.git', '.venv', 'node_modules', 'tests', 'reports', 'temporary', '.agents', '.pi', 'imp', 'imp2')
  foreach ($part in $parts) {
    if ($part -eq '' -or $part -eq '.' -or $part -eq '..') { throw 'Ruta relativa con traversal.' }
    $lowerPart = $part.ToLowerInvariant()
    if ($protectedSegments -contains $lowerPart) { throw 'Ruta protegida.' }
  }
  $lower = $Relative.ToLowerInvariant()
  $name = $parts[$parts.Length - 1].ToLowerInvariant()
  if ($name -eq '.env' -or ($name.StartsWith('.env.') -and $name -ne '.env.example')) { throw 'Ruta protegida.' }
  if ($name.EndsWith('.db') -or $name.Contains('.sqlite')) { throw 'Ruta protegida.' }
  if ($lower -eq 'docs/sdd' -or $lower.StartsWith('docs/sdd/')) { throw 'Ruta protegida.' }
  if ($lower -eq 'tools/dist/generar-release.bat') { throw 'Ruta protegida.' }
  if ($Relative -eq 'manifest.json') { throw 'Manifiesto no aplicable.' }
  $allowedExact = @('VERSION', 'backend/alembic.ini', 'backend/pyproject.toml', 'backend/uv.lock', '.env.example')
  $allowedPrefix = @('backend/app/', 'backend/alembic/', 'frontend/dist/', 'tools/dist/')
  $allowed = $allowedExact -contains $Relative
  if (-not $allowed) {
    foreach ($prefix in $allowedPrefix) {
      if ($Relative.StartsWith($prefix)) { $allowed = $true }
    }
  }
  if (-not $allowed) { throw 'Ruta fuera de la lista blanca.' }
}

function Assert-PayloadMatchesArchive {
  param([string]$ArchivePath, [string]$PayloadDir)
  if (-not (Test-Path -LiteralPath $ArchivePath -PathType Leaf)) {
    throw 'No se encontro el ZIP de actualizacion para reverificar el payload.'
  }
  $archive = [System.IO.Compression.ZipFile]::OpenRead($ArchivePath)
  try {
    $manifestEntry = $archive.GetEntry('manifest.json')
    if ($null -eq $manifestEntry) { throw 'El ZIP no contiene manifest.json.' }
    $stream = $manifestEntry.Open()
    $reader = New-Object System.IO.StreamReader -ArgumentList $stream, ([System.Text.Encoding]::UTF8)
    try {
      $manifestText = $reader.ReadToEnd()
    } finally {
      $reader.Dispose()
      $stream.Dispose()
    }
  } finally {
    $archive.Dispose()
  }
  $manifest = $manifestText | ConvertFrom-Json
  if ([string]$manifest.app -ne 'doclenz' -or [int]$manifest.format_version -ne 1) {
    throw 'Manifiesto de actualizacion invalido.'
  }
  $listed = @{}
  foreach ($item in @($manifest.files)) {
    $relative = [string]$item.path
    Assert-SafeRelativePath -Relative $relative
    if ($listed.ContainsKey($relative)) { throw 'Manifiesto con rutas duplicadas.' }
    $listed[$relative] = $item
  }
  $actual = @{}
  $payloadFiles = @(Get-ChildItem -LiteralPath $PayloadDir -Recurse -File)
  foreach ($file in $payloadFiles) {
    $relative = $file.FullName.Substring($PayloadDir.Length + 1).Replace('\', '/')
    $actual[$relative] = $file
  }
  if ($listed.Count -ne $actual.Count) {
    throw 'El payload no coincide con los archivos del manifiesto.'
  }
  foreach ($relative in $listed.Keys) {
    if (-not $actual.ContainsKey($relative)) { throw 'Falta un archivo del payload.' }
    $file = $actual[$relative]
    $hash = Get-Sha256Hex -FilePath $file.FullName
    $expectedHash = ([string]$listed[$relative].sha256).ToLowerInvariant()
    if ($hash -ne $expectedHash) { throw 'La reverificacion SHA-256 del payload fallo.' }
    if ([int64]$listed[$relative].size -ne $file.Length) {
      throw 'El tamano de un archivo del payload no coincide.'
    }
  }
  if (-not $actual.ContainsKey('VERSION')) { throw 'El payload no contiene VERSION.' }
  $versionText = [System.IO.File]::ReadAllText($actual['VERSION'].FullName).Trim()
  if ($versionText -ne [string]$manifest.version) {
    throw 'VERSION del payload no coincide con el manifiesto.'
  }
}

function Ensure-FastembedCachePath {
  param([string]$EnvPath, [string]$Root)
  $forwardRoot = [System.IO.Path]::GetFullPath($Root).Replace('\', '/').TrimEnd('/')
  $defaultValue = $forwardRoot + '/data/models/embeddings'
  if (-not (Test-Path -LiteralPath $EnvPath -PathType Leaf)) {
    [Environment]::SetEnvironmentVariable('FASTEMBED_CACHE_PATH', $defaultValue, 'Process')
    return $defaultValue
  }
  $raw = [System.IO.File]::ReadAllText($EnvPath, [System.Text.Encoding]::UTF8)
  foreach ($line in ($raw -split "\r?\n")) {
    $trimmed = $line.Trim()
    if ($trimmed.Length -eq 0 -or $trimmed.StartsWith('#')) { continue }
    $index = $trimmed.IndexOf('=')
    if ($index -lt 1) { continue }
    $key = $trimmed.Substring(0, $index).Trim()
    if ($key -eq 'FASTEMBED_CACHE_PATH') {
      $existing = $trimmed.Substring($index + 1).Trim().Trim('"').Trim("'")
      if (-not [string]::IsNullOrWhiteSpace($existing)) {
        [Environment]::SetEnvironmentVariable('FASTEMBED_CACHE_PATH', $existing, 'Process')
        return $existing
      }
    }
  }
  $encoding = New-Object System.Text.UTF8Encoding -ArgumentList $false
  $prefix = ''
  if ($raw.Length -gt 0 -and -not $raw.EndsWith("`n")) { $prefix = [Environment]::NewLine }
  $updated = $raw + $prefix + 'FASTEMBED_CACHE_PATH=' + $defaultValue + [Environment]::NewLine
  [System.IO.File]::WriteAllText($EnvPath, $updated, $encoding)
  [Environment]::SetEnvironmentVariable('FASTEMBED_CACHE_PATH', $defaultValue, 'Process')
  return $defaultValue
}

function Test-EmbeddingsCachePresent {
  param([string]$CacheDir)
  if (-not (Test-Path -LiteralPath $CacheDir -PathType Container)) { return $false }
  $onnxFiles = @(Get-ChildItem -LiteralPath $CacheDir -Recurse -File -Filter '*.onnx' -ErrorAction SilentlyContinue)
  return ($onnxFiles.Count -gt 0)
}

function Set-DocLenzLink {
  param([string]$LinkPath, [string]$TargetPath, [string]$WorkingDirectory, [string]$Description = 'DocLenz', [string]$Arguments = '', [int]$WindowStyle = 1)
  try {
    $shell = New-Object -ComObject WScript.Shell
    $shortcut = $shell.CreateShortcut($LinkPath)
    $shortcut.TargetPath = $TargetPath
    if (-not [string]::IsNullOrWhiteSpace($Arguments)) {
      $shortcut.Arguments = $Arguments
    } else {
      $shortcut.Arguments = ''
    }
    $shortcut.WorkingDirectory = $WorkingDirectory
    $shortcut.Description = $Description
    $shortcut.WindowStyle = $WindowStyle
    $shortcut.Save()
  } catch {
    Write-Warning ('No se pudo actualizar el acceso directo: ' + $_.Exception.Message)
  }
}

function Update-DocLenzShortcuts {
  param([string]$Root)
  try {
    $wscriptExe = Join-Path (Join-Path $env:SystemRoot 'System32') 'wscript.exe'
    $toolsDist = Join-Path (Join-Path $Root 'tools') 'dist'
    $vbsLauncher = Join-Path $toolsDist 'Iniciar-DocLenz.vbs'
    $stopLauncher = Join-Path $toolsDist 'Detener-DocLenz.bat'
    if (-not (Test-Path -LiteralPath $vbsLauncher -PathType Leaf)) {
      Write-Warning 'No se encontro Iniciar-DocLenz.vbs; no se actualizaron los accesos directos.'
      return
    }
    $vbsArguments = '"' + $vbsLauncher + '"'
    $desktopDir = $env:DOCLENZ_DESKTOP_DIR
    if ([string]::IsNullOrWhiteSpace($desktopDir)) { $desktopDir = [Environment]::GetFolderPath('Desktop') }
    if (-not [string]::IsNullOrWhiteSpace($desktopDir) -and (Test-Path -LiteralPath $desktopDir -PathType Container)) {
      Set-DocLenzLink -LinkPath (Join-Path $desktopDir 'DocLenz.lnk') -TargetPath $wscriptExe -Arguments $vbsArguments -WorkingDirectory $Root -Description 'DocLenz'
    }
    $programsDir = $env:DOCLENZ_PROGRAMS_DIR
    if ([string]::IsNullOrWhiteSpace($programsDir)) { $programsDir = [Environment]::GetFolderPath('Programs') }
    if (-not [string]::IsNullOrWhiteSpace($programsDir) -and (Test-Path -LiteralPath $programsDir -PathType Container)) {
      $group = Join-Path $programsDir 'DocLenz'
      if (-not (Test-Path -LiteralPath $group -PathType Container)) {
        New-Item -ItemType Directory -Path $group -Force | Out-Null
      }
      Set-DocLenzLink -LinkPath (Join-Path $group 'DocLenz.lnk') -TargetPath $wscriptExe -Arguments $vbsArguments -WorkingDirectory $Root -Description 'DocLenz'
      if (Test-Path -LiteralPath $stopLauncher -PathType Leaf) {
        Set-DocLenzLink -LinkPath (Join-Path $group 'Detener DocLenz.lnk') -TargetPath $stopLauncher -WorkingDirectory $Root -Description 'Detener DocLenz' -WindowStyle 7
      }
    }
  } catch {
    Write-Warning ('No se pudieron actualizar los accesos directos: ' + $_.Exception.Message)
  }
}

function Start-DocLenzServer {
  param([string]$Root, [int]$Port, [bool]$NoBrowser)
  $env:DOCLENZ_PORT = [string]$Port
  $vbs = Join-Path (Join-Path (Join-Path $Root 'tools') 'dist') 'Iniciar-DocLenz.vbs'
  if (Test-Path -LiteralPath $vbs -PathType Leaf) {
    $wscriptExe = Join-Path (Join-Path $env:SystemRoot 'System32') 'wscript.exe'
    $vbsArgument = '"' + $vbs + '"'
    if ($NoBrowser) { $vbsArgument = $vbsArgument + ' --no-browser' }
    Start-Process -FilePath $wscriptExe -ArgumentList $vbsArgument -WorkingDirectory $Root -WindowStyle Hidden | Out-Null
    return
  }
  $launcher = Join-Path $Root 'Iniciar-DocLenz.bat'
  if (-not (Test-Path -LiteralPath $launcher -PathType Leaf)) {
    $launcher = Join-Path (Join-Path (Join-Path $Root 'tools') 'dist') 'Iniciar-DocLenz.bat'
  }
  if (-not (Test-Path -LiteralPath $launcher -PathType Leaf)) { return }
  if ($NoBrowser) {
    Start-Process -FilePath $launcher -ArgumentList '--no-browser' -WorkingDirectory $Root -WindowStyle Hidden | Out-Null
  } else {
    Start-Process -FilePath $launcher -WorkingDirectory $Root -WindowStyle Hidden | Out-Null
  }
}

$root = [System.IO.Path]::GetFullPath($AppRoot)
$job = [System.IO.Path]::GetFullPath($JobDir)
$payload = Join-Path $job 'payload'
$previous = Join-Path $job 'previous'

if ($ServerPid -gt 0) {
  $deadline = (Get-Date).AddSeconds(12)
  while ((Get-Date) -lt $deadline) {
    if ($null -eq (Get-Process -Id $ServerPid -ErrorAction SilentlyContinue)) { break }
    Start-Sleep -Milliseconds 250
  }
  $remainingProcess = Get-Process -Id $ServerPid -ErrorAction SilentlyContinue
  if ($null -ne $remainingProcess) {
    $processPath = $null
    try {
      $processPath = [string]$remainingProcess.Path
    } catch {
      $processPath = $null
    }
    if ([string]::IsNullOrWhiteSpace($processPath)) {
      throw 'No se pudo verificar la ruta del proceso del servidor; no se forzo el cierre.'
    }
    $fullProcessPath = [System.IO.Path]::GetFullPath($processPath)
    $expectedVenv = [System.IO.Path]::GetFullPath((Join-Path (Join-Path $root 'backend') '.venv'))
    if (-not $expectedVenv.EndsWith('\')) { $expectedVenv = $expectedVenv + '\' }
    $fileName = [System.IO.Path]::GetFileName($fullProcessPath)
    $inVenv = $fullProcessPath.StartsWith($expectedVenv, [System.StringComparison]::OrdinalIgnoreCase)
    $isPython = [string]::Equals($fileName, 'python.exe', [System.StringComparison]::OrdinalIgnoreCase)
    if (-not $inVenv -or -not $isPython) {
      throw 'El proceso del servidor no pertenece al entorno .venv; no se forzo el cierre.'
    }
    Stop-Process -Id $ServerPid -Force -ErrorAction SilentlyContinue
    $forceDeadline = (Get-Date).AddSeconds(5)
    while ($null -ne (Get-Process -Id $ServerPid -ErrorAction SilentlyContinue)) {
      if ((Get-Date) -ge $forceDeadline) {
        throw 'El servidor no se detuvo tras forzar el cierre.'
      }
      Start-Sleep -Milliseconds 250
    }
  }
}

if (-not (Test-Path -LiteralPath $root -PathType Container)) { throw 'La carpeta de la aplicacion no existe.' }
if (-not (Test-Path -LiteralPath $payload -PathType Container)) { throw 'No se encontro el payload de la actualizacion.' }
New-Item -ItemType Directory -Path $previous -Force | Out-Null

$newFiles = New-Object System.Collections.Generic.List[string]
$savedFiles = New-Object System.Collections.Generic.List[string]
$lockChanged = $false
$currentStep = 'verify-payload'

try {
  Assert-PayloadMatchesArchive -ArchivePath (Join-Path $job 'archive.zip') -PayloadDir $payload
  $currentStep = 'copy-files'
  $payloadFiles = @(Get-ChildItem -LiteralPath $payload -Recurse -File | Sort-Object FullName)
  foreach ($file in $payloadFiles) {
    $attributes = [System.IO.File]::GetAttributes($file.FullName)
    if (($attributes -band [System.IO.FileAttributes]::ReparsePoint) -ne 0) { throw 'Payload con enlace no permitido.' }
    $relative = $file.FullName.Substring($payload.Length + 1).Replace('\', '/')
    Assert-SafeRelativePath -Relative $relative
    $relativeWin = $relative.Replace('/', '\')
    $target = Join-Path $root $relativeWin
    $targetParent = Split-Path -Parent $target
    if (-not (Test-Path -LiteralPath $targetParent -PathType Container)) {
      New-Item -ItemType Directory -Path $targetParent -Force | Out-Null
    }
    if (Test-Path -LiteralPath $target -PathType Leaf) {
      $previousTarget = Join-Path $previous $relativeWin
      $previousParent = Split-Path -Parent $previousTarget
      if (-not (Test-Path -LiteralPath $previousParent -PathType Container)) {
        New-Item -ItemType Directory -Path $previousParent -Force | Out-Null
      }
      Copy-Item -LiteralPath $target -Destination $previousTarget -Force
      $savedFiles.Add($relative)
      if ($relative -eq 'backend/uv.lock') {
        $oldHash = Get-Sha256Hex -FilePath $target
        $newHash = Get-Sha256Hex -FilePath $file.FullName
        if ($oldHash -ne $newHash) { $lockChanged = $true }
      }
    } else {
      $newFiles.Add($relative)
      if ($relative -eq 'backend/uv.lock') { $lockChanged = $true }
    }
    Copy-Item -LiteralPath $file.FullName -Destination $target -Force
  }

  if ($lockChanged) {
    $currentStep = 'uv-sync'
    $uvExe = Join-Path (Join-Path (Join-Path $root 'tools') 'uv') 'uv.exe'
    if (-not (Test-Path -LiteralPath $uvExe -PathType Leaf)) {
      $uvCommand = Get-Command -Name uv -ErrorAction SilentlyContinue
      if ($null -eq $uvCommand) { throw 'No se encontro uv para actualizar dependencias.' }
      $uvExe = $uvCommand.Source
    }
    $env:UV_PYTHON_INSTALL_DIR = Join-Path (Join-Path $root 'tools') 'python'
    $env:UV_CACHE_DIR = Join-Path (Join-Path $root 'tools') 'uv-cache'
    & $uvExe sync --project (Join-Path $root 'backend') --no-dev --frozen
    if ($LASTEXITCODE -ne 0) { throw 'uv sync fallo durante la actualizacion.' }
  }

  $currentStep = 'migrate'
  $envFile = Join-Path $root '.env'
  Import-DotEnvToProcess -Path $envFile
  $backendDir = Join-Path $root 'backend'
  $venvPython = Join-Path (Join-Path (Join-Path $backendDir '.venv') 'Scripts') 'python.exe'
  if (Test-Path -LiteralPath $venvPython -PathType Leaf) {
    Push-Location -LiteralPath $backendDir
    try {
      & $venvPython -m alembic upgrade head
      if ($LASTEXITCODE -ne 0) { throw 'alembic upgrade head fallo durante la actualizacion.' }
    } finally {
      Pop-Location
    }
  }

  $currentStep = 'provision-ocr'
  $ocrDir = Join-Path (Join-Path (Join-Path $root 'data') 'models') 'ocr'
  $ocrModel = Join-Path $ocrDir 'PP-OCRv6_rec_small.onnx'
  $ocrDictionary = Join-Path $ocrDir 'ppocrv6_dict.txt'
  if (-not (Test-Path -LiteralPath $ocrModel -PathType Leaf) -or -not (Test-Path -LiteralPath $ocrDictionary -PathType Leaf)) {
    if (-not (Test-Path -LiteralPath $venvPython -PathType Leaf)) {
      throw 'No se encontro el entorno Python para aprovisionar los modelos OCR.'
    }
    Push-Location -LiteralPath $backendDir
    try {
      & $venvPython -m app.adapters.ocr.model_assets
      if ($LASTEXITCODE -ne 0) { throw 'No se pudieron aprovisionar los modelos OCR locales durante la actualizacion.' }
    } finally {
      Pop-Location
    }
  }

  $currentStep = 'provision-embeddings'
  Ensure-FastembedCachePath -EnvPath $envFile -Root $root | Out-Null
  Import-DotEnvToProcess -Path $envFile
  $embeddingsCacheDir = [Environment]::GetEnvironmentVariable('FASTEMBED_CACHE_PATH', 'Process')
  if ([string]::IsNullOrWhiteSpace($embeddingsCacheDir)) {
    $embeddingsCacheDir = Join-Path (Join-Path (Join-Path $root 'data') 'models') 'embeddings'
  } elseif (-not [System.IO.Path]::IsPathRooted($embeddingsCacheDir)) {
    $embeddingsCacheDir = Join-Path $root $embeddingsCacheDir
  }
  if (-not (Test-EmbeddingsCachePresent -CacheDir $embeddingsCacheDir)) {
    if (Test-Path -LiteralPath $venvPython -PathType Leaf) {
      Push-Location -LiteralPath $backendDir
      try {
        & $venvPython -m app.adapters.embeddings.model_assets
        if ($LASTEXITCODE -ne 0) {
          Write-Warning 'No se pudo descargar el modelo local de busqueda semantica; DocLenz continuara en modo lexico.'
        }
      } catch {
        Write-Warning ('No se pudo ejecutar la provision de embeddings: ' + $_.Exception.Message)
      } finally {
        Pop-Location
      }
    }
  }
} catch {
  $failure = $_
  foreach ($relative in $newFiles) {
    $target = Join-Path $root ($relative.Replace('/', '\'))
    if (Test-Path -LiteralPath $target -PathType Leaf) {
      Remove-Item -LiteralPath $target -Force
    }
  }
  foreach ($relative in $savedFiles) {
    $target = Join-Path $root ($relative.Replace('/', '\'))
    $previousTarget = Join-Path $previous ($relative.Replace('/', '\'))
    if (Test-Path -LiteralPath $previousTarget -PathType Leaf) {
      Copy-Item -LiteralPath $previousTarget -Destination $target -Force
    }
  }
  Set-UpdateStatus -Root $root -Status 'failed'
  $logPath = Join-Path $job 'update-error.log'
  $logText = 'DocLenz update failed at step ' + $currentStep + ' (' + $failure.Exception.GetType().Name + ').' + [Environment]::NewLine
  $encoding = New-Object System.Text.UTF8Encoding -ArgumentList $false
  [System.IO.File]::WriteAllText($logPath, $logText, $encoding)
  foreach ($cleanupName in @('env.copy', 'archive.zip')) {
    $cleanupPath = Join-Path $job $cleanupName
    if (Test-Path -LiteralPath $cleanupPath -PathType Leaf) {
      Remove-Item -LiteralPath $cleanupPath -Force
    }
  }
  Start-DocLenzServer -Root $root -Port $Port -NoBrowser $true
  exit 1
}

Set-UpdateStatus -Root $root -Status 'applied'
try {
  $jobRemoved = -not (Test-Path -LiteralPath $job)
  if (-not $jobRemoved) {
    foreach ($attempt in 1..5) {
      try {
        if (Test-Path -LiteralPath $job) {
          Remove-Item -LiteralPath $job -Recurse -Force -ErrorAction Stop
        }
        if (-not (Test-Path -LiteralPath $job)) {
          $jobRemoved = $true
          break
        }
      } catch {
        if ($attempt -lt 5) {
          Start-Sleep -Milliseconds 250
        }
      }
    }
  }
  if ($jobRemoved) {
    $stagingParent = Split-Path -Parent $job
    if (Test-Path -LiteralPath $stagingParent) {
      $remaining = @(Get-ChildItem -LiteralPath $stagingParent -Force -ErrorAction SilentlyContinue)
      if ($remaining.Count -eq 0) {
        Remove-Item -LiteralPath $stagingParent -Force -ErrorAction Stop
      }
    }
  }
} catch {
}
try {
  Update-DocLenzShortcuts -Root $root
} catch {
  Write-Warning ('No se pudieron actualizar los accesos directos: ' + $_.Exception.Message)
}
try {
  Start-DocLenzServer -Root $root -Port $Port -NoBrowser $NoBrowser
} catch {
  Write-Warning ('No se pudo relanzar DocLenz: ' + $_.Exception.Message)
}
exit 0
