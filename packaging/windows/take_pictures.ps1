<#
.SYNOPSIS
Takes a picture of the installer, and of the first page of the Crate it installed.

.DESCRIPTION
For a computer that GitHub lends. It opens the installer in both languages and
closes it again. Then it installs Crate, to see the progress, opens it as a new user
does, and removes it. GitHub keeps the picture, so that a person can look at it
without a clean Windows at hand.

.PARAMETER Installer
The installer to open.

.PARAMETER Picture
The picture to write: English, French, the progress, and the first page of Crate, from
left to right.
#>
param(
    [Parameter(Mandatory)][string]$Installer,
    [Parameter(Mandatory)][string]$Picture
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
New-Item -ItemType Directory -Force -Path (Split-Path -Parent $Picture) | Out-Null
$screen = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds

function Get-Screen {
    $image = New-Object System.Drawing.Bitmap $screen.Width, $screen.Height
    $canvas = [System.Drawing.Graphics]::FromImage($image)
    $canvas.CopyFromScreen($screen.X, $screen.Y, 0, 0, $screen.Size)
    $canvas.Dispose()
    $image
}

$pictures = @()
foreach ($language in 'en', 'fr') {
    $before = @(Get-Process | ForEach-Object { $_.Id })
    Start-Process -FilePath $Installer -ArgumentList "/LANG=$language"
    Start-Sleep -Seconds 6
    $pictures += Get-Screen
    # The installer runs from a temporary copy of itself. Both are new since then.
    Get-Process |
        Where-Object { $before -notcontains $_.Id -and $_.ProcessName -like 'Crate-Setup*' } |
        Stop-Process -Force
    Start-Sleep -Seconds 1
}

# "Silent" shows the progress and nothing else. The best moment is in the middle.
$setup = Start-Process -FilePath $Installer -PassThru -ArgumentList '/SILENT', '/SUPPRESSMSGBOXES', '/NORESTART', '/LANG=fr'
$moments = @()
while (-not $setup.HasExited -and $moments.Count -lt 60) {
    $moments += Get-Screen
    Start-Sleep -Milliseconds 100
}
$pictures += $moments[[math]::Floor($moments.Count * 0.6)]

# Nobody has signed in here yet, so this is the page that a new user sees.
$env:CRATE_HOME = Join-Path ([System.IO.Path]::GetTempPath()) "crate-$([guid]::NewGuid())"
Start-Process -FilePath (Join-Path ([Environment]::GetFolderPath('Programs')) 'Crate.lnk')
Start-Sleep -Seconds 12
$pictures += Get-Screen
Start-Process -Wait -FilePath "$env:LOCALAPPDATA\Programs\Crate\unins000.exe" -ArgumentList '/VERYSILENT', '/SUPPRESSMSGBOXES'

$all = New-Object System.Drawing.Bitmap ($pictures.Count * $screen.Width), $screen.Height
$canvas = [System.Drawing.Graphics]::FromImage($all)
for ($i = 0; $i -lt $pictures.Count; $i++) {
    $canvas.DrawImageUnscaled($pictures[$i], $i * $screen.Width, 0)
}
$all.Save([System.IO.Path]::GetFullPath((Join-Path (Get-Location) $Picture)))
