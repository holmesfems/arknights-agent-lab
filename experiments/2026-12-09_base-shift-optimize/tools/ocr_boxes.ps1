# Windows built-in OCR (Windows.Media.Ocr) for a batch of image files.
# Reads one image path per line from stdin, writes "<index>`t<text>" per line (UTF-8).
# Uses the user's profile languages (e.g. ja); digits and "/" are recognised reliably.
# Usage: Get-Content paths.txt | powershell -NoProfile -ExecutionPolicy Bypass -File win_ocr.ps1 [-Lang zh-Hans-CN]
# -Lang picks an installed recognizer language (e.g. zh-Hans-CN for CN recruitment tags).
param([string]$Lang = '')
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
$all = @()
foreach ($p in $paths) {
    $f = Wait-Op ([Windows.Storage.StorageFile]::GetFileFromPathAsync($p.Trim())) ([Windows.Storage.StorageFile])
    $s = Wait-Op ($f.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
    $d = Wait-Op ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($s)) ([Windows.Graphics.Imaging.BitmapDecoder])
    $b = Wait-Op ($d.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])
    $r = Wait-Op ($engine.RecognizeAsync($b)) ([Windows.Media.Ocr.OcrResult])
    $lines = @()
    foreach ($ln in $r.Lines) {
        $ws = @()
        foreach ($w in $ln.Words) { $ws += @{t=$w.Text; x=$w.BoundingRect.X; y=$w.BoundingRect.Y; w=$w.BoundingRect.Width; h=$w.BoundingRect.Height} }
        $lines += ,@{words=$ws}
    }
    $all += ,@{path=$p; lines=$lines}
}
ConvertTo-Json -InputObject $all -Depth 6 -Compress
