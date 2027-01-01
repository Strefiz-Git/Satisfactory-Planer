@echo off
rem Cria Satisfactory-Planer.zip para enviar ao agente, sem pastas grandes, caches nem ficheiros pessoais.
setlocal
cd /d "%~dp0"
set "ZIP=Satisfactory-Planer.zip"
if exist "%ZIP%" del /f /q "%ZIP%"

powershell -NoProfile -ExecutionPolicy Bypass -Command ^
  "$root = (Get-Location).Path;" ^
  "$zip = Join-Path $root '%ZIP%';" ^
  "$skipDirs = @('.git', 'dist', 'images', 'build', '.pytest_cache', '__pycache__', '.cache', 'node_modules', 'projects', 'out', '_capturas');" ^
  "$skipFiles = @('%ZIP%', 'en-US.json');" ^
  "$ErrorActionPreference = 'Stop';" ^
  "Add-Type -AssemblyName System.IO.Compression;" ^
  "Add-Type -AssemblyName System.IO.Compression.FileSystem;" ^
  "$archive = [System.IO.Compression.ZipFile]::Open($zip, [System.IO.Compression.ZipArchiveMode]::Create);" ^
  "$n = 0;" ^
  "foreach ($f in Get-ChildItem -Path $root -Recurse -File -Force) {" ^
  "  $rel = $f.FullName.Substring($root.Length + 1);" ^
  "  $parts = $rel.Split('\');" ^
  "  if ($parts | Where-Object { $skipDirs -contains $_ }) { continue }" ^
  "  if ($skipFiles -contains $f.Name -or $f.Extension -eq '.pyc') { continue }" ^
  "  [System.IO.Compression.ZipFileExtensions]::CreateEntryFromFile($archive, $f.FullName, ($rel -replace '\\','/'), [System.IO.Compression.CompressionLevel]::Optimal) | Out-Null;" ^
  "  $n++" ^
  "}" ^
  "$archive.Dispose();" ^
  "Write-Host ('Ficheiros no zip: ' + $n + ' | ' + [math]::Round((Get-Item $zip).Length / 1MB, 2) + ' MB')"

if errorlevel 1 exit /b 1
echo Zip criado: %~dp0%ZIP%
endlocal