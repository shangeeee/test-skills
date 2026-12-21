$ErrorActionPreference = 'Stop'
$SkillDir = Split-Path -Parent $PSScriptRoot
$BinDir = Join-Path $SkillDir 'bin'
New-Item -ItemType Directory -Force -Path $BinDir | Out-Null

foreach ($Command in @('git', 'cmake')) {
    if (-not (Get-Command $Command -ErrorAction SilentlyContinue)) {
        throw "Missing required tool: $Command"
    }
}

$TempDir = Join-Path ([System.IO.Path]::GetTempPath()) ([System.IO.Path]::GetRandomFileName())
try {
    New-Item -ItemType Directory -Path $TempDir | Out-Null
    $SourceDir = Join-Path $TempDir 'pict'
    git clone --depth 1 https://github.com/microsoft/pict.git $SourceDir
    if ($LASTEXITCODE -ne 0) { throw 'PICT clone failed' }
    cmake -S $SourceDir -B (Join-Path $TempDir 'build')
    if ($LASTEXITCODE -ne 0) { throw 'PICT CMake configuration failed' }
    cmake --build (Join-Path $TempDir 'build') --config Release
    if ($LASTEXITCODE -ne 0) { throw 'PICT build failed' }
    $Executable = Get-ChildItem -Path (Join-Path $TempDir 'build') -Filter pict.exe -Recurse |
        Select-Object -First 1
    if (-not $Executable) { throw 'Built pict.exe not found' }
    Copy-Item $Executable.FullName (Join-Path $BinDir 'pict.exe') -Force
    Write-Host "Installed PICT: $(Join-Path $BinDir 'pict.exe')"
}
finally {
    if (Test-Path $TempDir) { Remove-Item -Recurse -Force $TempDir }
}

if (Get-Command java -ErrorAction SilentlyContinue) {
    & java -version
} else {
    Write-Warning 'Java is required to run ACTS; install a Java runtime.'
}

$ActsDestination = Join-Path $BinDir 'acts.jar'
if ($env:ACTS_JAR) {
    if (-not (Test-Path -PathType Leaf $env:ACTS_JAR)) {
        throw "ACTS_JAR does not point to a file: $env:ACTS_JAR"
    }
    if ((Resolve-Path $env:ACTS_JAR).Path -ne $ActsDestination) {
        Copy-Item $env:ACTS_JAR $ActsDestination -Force
    }
    Write-Host "Installed ACTS: $ActsDestination"
} elseif (-not (Test-Path -PathType Leaf $ActsDestination)) {
    Write-Host 'ACTS requires a manual download/registration from NIST:'
    Write-Host 'https://csrc.nist.gov/projects/automated-combinatorial-testing-for-software/downloadable-tools'
    Write-Host "Place the official Advanced ACTS JAR at $ActsDestination, or set ACTS_JAR and rerun."
}
