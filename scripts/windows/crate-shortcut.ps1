<#
.SYNOPSIS
Puts Crate in the Start menu.

.DESCRIPTION
Creates one shortcut for this user, with the icon of Crate. Nothing else on the
computer is changed. Run it again after moving the folder.

.PARAMETER Desktop
Also puts the shortcut on the desktop.

.PARAMETER Remove
Removes the shortcuts again.

.EXAMPLE
powershell -ExecutionPolicy Bypass -File scripts\windows\crate-shortcut.ps1
#>
[CmdletBinding(SupportsShouldProcess)]
param(
    [switch]$Desktop,
    [switch]$Remove
)

$ErrorActionPreference = 'Stop'

function Find-WindowedPython {
    # Python writes down where it is installed. The windowed one runs without a
    # black console window.
    $keys = 'HKCU:\Software\Python\PythonCore', 'HKLM:\Software\Python\PythonCore'
    $found = foreach ($entry in Get-ChildItem -Path $keys -ErrorAction SilentlyContinue) {
        $version = $null
        $name = $entry.PSChildName -replace '[^0-9.].*$'
        if (-not [version]::TryParse($name, [ref]$version)) { continue }
        $install = Get-ItemProperty -Path "$($entry.PSPath)\InstallPath" -ErrorAction SilentlyContinue
        $path = $install.WindowedExecutablePath
        if ($version -ge [version]'3.12' -and $path -and (Test-Path -LiteralPath $path)) {
            [pscustomobject]@{ Version = $version; Path = $path }
        }
    }
    ($found | Sort-Object -Property Version -Descending | Select-Object -First 1).Path
}

$root = (Resolve-Path -LiteralPath (Join-Path $PSScriptRoot '..\..')).Path
$places = @([Environment]::GetFolderPath('Programs'))
if ($Desktop -or $Remove) { $places += [Environment]::GetFolderPath('Desktop') }
$shortcuts = $places | ForEach-Object { Join-Path $_ 'Crate.lnk' }

if ($Remove) {
    foreach ($shortcut in $shortcuts | Where-Object { Test-Path -LiteralPath $_ }) {
        if ($PSCmdlet.ShouldProcess($shortcut, 'Remove')) {
            Remove-Item -LiteralPath $shortcut
            Write-Output "Removed $shortcut"
        }
    }
    return
}

$python = Find-WindowedPython
if (-not $python) {
    if ($WhatIfPreference) { $python = 'pythonw.exe' }
    else { throw 'Crate needs Python 3.12 or newer. Install it from the Microsoft Store or python.org.' }
}

$shell = New-Object -ComObject WScript.Shell
foreach ($shortcut in $shortcuts) {
    if ($PSCmdlet.ShouldProcess($shortcut, 'Create')) {
        $link = $shell.CreateShortcut($shortcut)
        $link.TargetPath = $python
        $link.Arguments = '"{0}"' -f (Join-Path $root 'Crate.pyw')
        $link.WorkingDirectory = $root
        $link.IconLocation = Join-Path $root 'crate\static\crate.ico'
        $link.Description = 'Copy albums from Plex to an MP3 player'
        $link.Save()
        Write-Output "Created $shortcut"
    }
}
