<#
.SYNOPSIS
Takes a picture of the installer, of the Crate it installed, and of the last question.

.DESCRIPTION
For a computer that GitHub lends. It opens the installer in both languages and
closes it again. Then it installs Crate, to see the progress, opens it as a new user
does, and removes it, up to the question about the sign-in. GitHub keeps the picture,
so that a person can look at it without a clean Windows at hand.

.PARAMETER Installer
The installer to open.

.PARAMETER Picture
The picture to write: English, French, the progress, the first page of Crate, and the
question, from left to right.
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

# It asks only when there is something to forget. The answer is no.
New-Item -ItemType Directory -Force -Path "$env:LOCALAPPDATA\Crate" | Out-Null
$removal = Start-Process -FilePath "$env:LOCALAPPDATA\Programs\Crate\unins000.exe" -PassThru -ArgumentList '/SILENT', '/NORESTART'
Start-Sleep -Seconds 8
$pictures += Get-Screen
[System.Windows.Forms.SendKeys]::SendWait('%n')
if (-not $removal.WaitForExit(20000)) {
    Write-Warning 'The question is still open.'
    Stop-Process -InputObject $removal -Force
}

$all = New-Object System.Drawing.Bitmap ($pictures.Count * $screen.Width), $screen.Height
$canvas = [System.Drawing.Graphics]::FromImage($all)
for ($i = 0; $i -lt $pictures.Count; $i++) {
    $canvas.DrawImageUnscaled($pictures[$i], $i * $screen.Width, 0)
}
$all.Save([System.IO.Path]::GetFullPath((Join-Path (Get-Location) $Picture)))
