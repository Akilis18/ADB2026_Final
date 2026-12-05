[CmdletBinding()]
param([string]$VisualStudioPath)

$ErrorActionPreference = 'Stop'
$root = Split-Path -Parent $PSScriptRoot
$source = Join-Path $root 'vendor/TPC-H V3.0.1/TPC-H V3.0.1/dbgen'
$build = Join-Path $root 'build/tpch'
$copy = Join-Path $build 'source'

if (-not $VisualStudioPath) {
    $vswhere = Join-Path ${env:ProgramFiles(x86)} 'Microsoft Visual Studio/Installer/vswhere.exe'
    $VisualStudioPath = & $vswhere -latest -products '*' -requires Microsoft.VisualStudio.Component.VC.Tools.x86.x64 -property installationPath
}
if (-not $VisualStudioPath) { throw 'No Visual Studio installation with x64 C tools was found.' }
$devCmd = Join-Path $VisualStudioPath 'Common7\Tools\VsDevCmd.bat'
if (-not (Test-Path -LiteralPath $devCmd -PathType Leaf)) { throw "Missing $devCmd" }

function Get-SourceInventory {
    Get-ChildItem -LiteralPath $source -File -Recurse | Sort-Object FullName | ForEach-Object {
        [pscustomobject]@{
            path = $_.FullName.Substring($source.Length + 1).Replace('\', '/')
            bytes = $_.Length
            sha256 = (Get-FileHash -LiteralPath $_.FullName).Hash.ToLowerInvariant()
        }
    }
}

$before = Get-SourceInventory | ConvertTo-Json
New-Item -ItemType Directory -Path $build,$copy -Force | Out-Null
$before | Set-Content -LiteralPath (Join-Path $build 'source-inventory.json') -Encoding UTF8
Get-ChildItem -LiteralPath $source | Copy-Item -Destination $copy -Recurse -Force

# Use the makefile's complete source lists and the Windows projects' dialect.
$common = 'build.c bm_utils.c rnd.c text.c bcd2.c permute.c speed_seed.c rng64.c'
$dbgen = "cl /nologo /TC /DWIN32 /DTPCH /DRNG_TEST /Fedbgen.exe driver.c print.c load_stub.c $common"
$qgen = "cl /nologo /TC /DWIN32 /DTPCH /DSQLSERVER /Feqgen.exe qgen.c varsub.c $common"
$batch = Join-Path $build 'build.cmd'
$buildLog = Join-Path $build 'build.log'
@"
@echo on
call "$devCmd" -arch=x64 -host_arch=x64
if errorlevel 1 exit /b 1
echo VCToolsVersion=%VCToolsVersion%
nmake /? > "%~dp0nmake.log" 2>&1
if errorlevel 1 exit /b 1
$dbgen
if errorlevel 1 exit /b 1
$qgen
exit /b %errorlevel%
"@ | Set-Content -LiteralPath $batch -Encoding ASCII

Push-Location $copy
try {
    # Keep compiler diagnostics in a single build log.
    & cmd.exe /d /c 'call ..\build.cmd > ..\build.log 2>&1'
    $buildExit = $LASTEXITCODE
} finally {
    Pop-Location
    if ($before -cne (Get-SourceInventory | ConvertTo-Json)) {
        throw 'The original vendor inventory changed during the build.'
    }
}
if ($buildExit -ne 0) { throw "MSVC build failed (exit $buildExit). See $buildLog" }
Get-FileHash -LiteralPath (Join-Path $copy 'dbgen.exe'),(Join-Path $copy 'qgen.exe')
