<#
.SYNOPSIS
  Copies the EVO plugin from this repository into the game's plugins folder.

.DESCRIPTION
  Double-click update-plugin.cmd, or run it from a terminal. Windows asks for
  permission when the game is in Program Files. Afterwards every file is
  compared with the repository, so "Done" means the game has this version.
  Only .lua files in the game's plugins\EVO folder are changed. Your settings
  and unsent updates are kept elsewhere and are not touched.

.EXAMPLE
  .\tools\update-plugin.cmd
  .\tools\update-plugin.cmd -GameFolder "D:\Games\Vendetta Online"
#>
param(
    [string]$GameFolder = "C:\Program Files (x86)\Vendetta Online",
    [switch]$CopyOnly  # used by the script itself for the step that needs permission
)
$ErrorActionPreference = "Stop"

$GameFolder = $GameFolder.TrimEnd("\", "/")
$source = Join-Path (Split-Path $PSScriptRoot -Parent) (Join-Path "plugins" "EVO")
$plugins = Join-Path $GameFolder "plugins"
$target = Join-Path $plugins "EVO"

function Get-LuaFiles([string]$folder) {
    if (-not (Test-Path -LiteralPath $folder)) { return @() }
    return @(Get-ChildItem -LiteralPath $folder -File | Where-Object { $_.Extension -eq ".lua" })
}

# Makes the .lua files in the game's folder the same as the repository's.
function Copy-Plugin {
    if (-not (Test-Path -LiteralPath $target)) {
        New-Item -ItemType Directory -Path $target | Out-Null
    }
    $names = @(Get-LuaFiles $source | ForEach-Object { $_.Name })
    foreach ($name in $names) {
        Copy-Item -LiteralPath (Join-Path $source $name) -Destination (Join-Path $target $name) -Force
    }
    # A file that a newer version no longer has.
    foreach ($file in (Get-LuaFiles $target)) {
        if ($names -notcontains $file.Name) { Remove-Item -LiteralPath $file.FullName -Force }
    }
}

# The names of files that are missing, different or left over.
function Get-Differences {
    $names = @(Get-LuaFiles $source | ForEach-Object { $_.Name })
    foreach ($name in $names) {
        $copy = Join-Path $target $name
        if (-not (Test-Path -LiteralPath $copy)) { $name; continue }
        $a = (Get-FileHash -LiteralPath (Join-Path $source $name)).Hash
        $b = (Get-FileHash -LiteralPath $copy).Hash
        if ($a -ne $b) { $name }
    }
    foreach ($file in (Get-LuaFiles $target)) {
        if ($names -notcontains $file.Name) { $file.Name }
    }
}

function Get-PluginVersion([string]$folder) {
    $main = Join-Path $folder "main.lua"
    if (-not (Test-Path -LiteralPath $main)) { return "none" }
    $found = Select-String -LiteralPath $main -Pattern 'EVO\.version = "([^"]+)"' | Select-Object -First 1
    if ($found) { return $found.Matches[0].Groups[1].Value }
    return "unknown"
}

function Stop-WithError([string]$text) {
    Write-Host $text -ForegroundColor Red
    exit 1
}

if (-not (Test-Path -LiteralPath (Join-Path $source "main.lua"))) {
    Stop-WithError "The plugin is not at $source. Run this script from the repository's tools folder."
}
if (-not (Test-Path -LiteralPath $GameFolder)) {
    Stop-WithError "The game is not at $GameFolder. Give its folder with -GameFolder `"D:\...\Vendetta Online`"."
}

if ($CopyOnly) {
    try { Copy-Plugin; exit 0 } catch { Write-Host $_ -ForegroundColor Red; exit 1 }
}

Write-Host "Repository: $(Get-PluginVersion $source)  ($source)"
Write-Host "Game:       $(Get-PluginVersion $target)  ($target)"

if (@(Get-Differences).Count -eq 0) {
    Write-Host "The game already has these files."
} else {
    try {
        Copy-Plugin
    } catch {
        # Normal for Program Files; any other problem shows up in the check below.
        Write-Host "Windows will ask for permission to change the game's folder."
        $arguments = "-NoProfile -ExecutionPolicy Bypass -File `"$PSCommandPath`" -CopyOnly -GameFolder `"$GameFolder`""
        try {
            Start-Process -FilePath "powershell.exe" -Verb RunAs -Wait -ArgumentList $arguments
        } catch {
            Stop-WithError "Permission was not given, so the plugin was not updated."
        }
    }
    $left = @(Get-Differences)
    if ($left.Count -gt 0) {
        Stop-WithError "Not updated. These files still differ: $($left -join ', ')"
    }
    Write-Host "Done: the game now has EVO $(Get-PluginVersion $target)." -ForegroundColor Green
}

# Windows can keep a private copy of files in Program Files, which an older
# program then reads instead of the real ones.
if ($env:LOCALAPPDATA -and $target -match '^[A-Za-z]:\\') {
    $private = Join-Path (Join-Path $env:LOCALAPPDATA "VirtualStore") $target.Substring(3)
    if (@(Get-LuaFiles $private).Count -gt 0) {
        Write-Host "Warning: Windows also has plugin files in $private" -ForegroundColor Yellow
        Write-Host "The game may use those instead. If /evo status shows an old version, delete that EVO folder." -ForegroundColor Yellow
    }
}
if (Test-Path -LiteralPath (Join-Path $plugins "VendettaTrade")) {
    Write-Host "Warning: the old VendettaTrade folder is still in $plugins. Delete it, or both plugins run." -ForegroundColor Yellow
}

Write-Host ""
Write-Host "In game, type /lua ReloadInterface() and then /evo status."
