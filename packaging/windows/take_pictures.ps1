<#
.SYNOPSIS
Takes pictures of the installer in both languages.

.DESCRIPTION
Opens the installer without installing anything, takes a picture of the screen,
and closes it again. GitHub keeps the pictures, so that a person can look at the
texts without a clean Windows at hand.

.PARAMETER Installer
The installer to open.

.PARAMETER Folder
Where the pictures go.
#>
param(
    [Parameter(Mandatory)][string]$Installer,
    [Parameter(Mandatory)][string]$Folder
)

$ErrorActionPreference = 'Stop'
Add-Type -AssemblyName System.Windows.Forms, System.Drawing
New-Item -ItemType Directory -Force -Path $Folder | Out-Null
$target = (Resolve-Path -LiteralPath $Folder).Path

foreach ($language in 'en', 'fr') {
    $before = @(Get-Process | ForEach-Object { $_.Id })
    Start-Process -FilePath $Installer -ArgumentList "/LANG=$language"
    Start-Sleep -Seconds 6
    $bounds = [System.Windows.Forms.Screen]::PrimaryScreen.Bounds
    $picture = New-Object System.Drawing.Bitmap $bounds.Width, $bounds.Height
    $canvas = [System.Drawing.Graphics]::FromImage($picture)
    $canvas.CopyFromScreen($bounds.Location, [System.Drawing.Point]::Empty, $bounds.Size)
    $picture.Save((Join-Path $target "installer-$language.png"))
    # The installer runs from a temporary copy of itself. Both are new since then.
    Get-Process | Where-Object { $before -notcontains $_.Id -and $_.ProcessName -like 'Crate-Setup*' } |
        Stop-Process -Force
    Start-Sleep -Seconds 1
}
