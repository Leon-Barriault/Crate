<#
.SYNOPSIS
Takes a picture of the installer in both languages.

.DESCRIPTION
Opens the installer without installing anything, takes a picture of the screen,
and closes it again: first in English, then in French. GitHub keeps the picture,
so that a person can look at the texts without a clean Windows at hand.

.PARAMETER Installer
The installer to open.

.PARAMETER Picture
The picture to write: English on the left, French on the right.
#>
param(
    [Parameter(Mandatory)][string]$Installer,
    [Parameter(Mandatory)][string]$Picture
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $Picture) | Out-Null

$screen = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
$both = New-Object System.Drawing.Bitmap (2 * $screen.Width), $screen.Height
$canvas = [System.Drawing.Graphics]::FromImage($both)
$left = 0
foreach ($language in 'en', 'fr') {
    $before = @(Get-Process | ForEach-Object { $_.Id })
    Start-Process -FilePath $Installer -ArgumentList "/LANG=$language"
    Start-Sleep -Seconds 6
    $canvas.CopyFromScreen($screen.X, $screen.Y, $left, 0, $screen.Size)
    $left += $screen.Width
    # The installer runs from a temporary copy of itself. Both are new since then.
    Get-Process |
        Where-Object { $before -notcontains $_.Id -and $_.ProcessName -like 'Crate-Setup*' } |
        Stop-Process -Force
    Start-Sleep -Seconds 1
}
$both.Save([System.IO.Path]::GetFullPath((Join-Path (Get-Location) $Picture)))
