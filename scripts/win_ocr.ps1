# Windows built-in OCR (Windows.Media.Ocr) for a batch of image files.
# Reads one image path per line from stdin, writes "<index>`t<text>" per line (UTF-8).
# Uses the user's profile languages (e.g. ja); digits and "/" are recognised reliably.
# Usage: Get-Content paths.txt | powershell -NoProfile -ExecutionPolicy Bypass -File win_ocr.ps1 [-Lang zh-Hans-CN]
# -Lang picks an installed recognizer language (e.g. zh-Hans-CN for CN recruitment tags).
# -Lines writes one row per recognised line instead: "<index>`t<top y>`t<bottom y>`t<text>" (several names stacked on one sheet).
param([string]$Lang = '', [switch]$Lines)
[Console]::OutputEncoding = [System.Text.Encoding]::UTF8
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime]
$null = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType = WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics, ContentType = WindowsRuntime]

$asTask = ([System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object {
        $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and
        $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1'
    })[0]
function Wait-Op($op, [Type]$t) {
    $task = $asTask.MakeGenericMethod($t).Invoke($null, @($op))
    $task.Wait() | Out-Null
    $task.Result
}

if ($Lang) {
    $null = [Windows.Globalization.Language, Windows.Globalization, ContentType = WindowsRuntime]
    $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage([Windows.Globalization.Language]::new($Lang))
}
else { $engine = [Windows.Media.Ocr.OcrEngine]::TryCreateFromUserProfileLanguages() }
if ($null -eq $engine) { Write-Error "no OCR engine for user profile languages"; exit 3 }

$paths = [Console]::In.ReadToEnd() -split "`r?`n" | Where-Object { $_.Trim() -ne '' }
$i = 0
foreach ($p in $paths) {
    $text = ''
    try {
        $f = Wait-Op ([Windows.Storage.StorageFile]::GetFileFromPathAsync($p.Trim())) ([Windows.Storage.StorageFile])
        $s = Wait-Op ($f.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
        $d = Wait-Op ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($s)) ([Windows.Graphics.Imaging.BitmapDecoder])
        $b = Wait-Op ($d.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
        $r = Wait-Op ($engine.RecognizeAsync($b)) ([Windows.Media.Ocr.OcrResult])
        $text = ($r.Text -replace "[`r`n`t]", ' ')
        if ($Lines) {
            foreach ($ln in $r.Lines) {
                $ys = @($ln.Words | ForEach-Object { $_.BoundingRect.Y })
                $ye = @($ln.Words | ForEach-Object { $_.BoundingRect.Y + $_.BoundingRect.Height })
                $t = (@($ln.Words | ForEach-Object { $_.Text }) -join '')
                "$i`t$([int](($ys | Measure-Object -Minimum).Minimum))`t$([int](($ye | Measure-Object -Maximum).Maximum))`t$t"
            }
        }
        $s.Dispose()
    }
    catch { $text = '' }
    if (-not $Lines) { "$i`t$text" }
    $i++
}
