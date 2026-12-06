# Paper to text: reads the text in a photo with the OCR built into Windows (offline, nothing is uploaded).
# Usage: powershell -File ocr.ps1 -Path photo.jpg [-Lang en-US|ar-SA|auto]
# Prints JSON: {"lang": "...", "text": "..."}; with auto it tries every installed language and keeps the best.
param([string]$Path, [string]$Lang = 'auto')
$ErrorActionPreference = 'Stop'
[Console]::OutputEncoding = [Text.Encoding]::UTF8
Add-Type -AssemblyName System.Runtime.WindowsRuntime
$null = [Windows.Storage.StorageFile, Windows.Storage, ContentType = WindowsRuntime]
$null = [Windows.Graphics.Imaging.BitmapDecoder, Windows.Graphics.Imaging, ContentType = WindowsRuntime]
$null = [Windows.Media.Ocr.OcrEngine, Windows.Foundation, ContentType = WindowsRuntime]
$asTask = [System.WindowsRuntimeSystemExtensions].GetMethods() | Where-Object { $_.Name -eq 'AsTask' -and $_.GetParameters().Count -eq 1 -and $_.GetParameters()[0].ParameterType.Name -eq 'IAsyncOperation`1' } | Select-Object -First 1
function Wait-Op($op, [Type]$t) { $task = $asTask.MakeGenericMethod($t).Invoke($null, @($op)); $task.Wait(-1) | Out-Null; $task.Result }

$file = Wait-Op ([Windows.Storage.StorageFile]::GetFileFromPathAsync((Resolve-Path $Path).Path)) ([Windows.Storage.StorageFile])
$stream = Wait-Op ($file.OpenAsync([Windows.Storage.FileAccessMode]::Read)) ([Windows.Storage.Streams.IRandomAccessStream])
$dec = Wait-Op ([Windows.Graphics.Imaging.BitmapDecoder]::CreateAsync($stream)) ([Windows.Graphics.Imaging.BitmapDecoder])
$bmp = Wait-Op ($dec.GetSoftwareBitmapAsync()) ([Windows.Graphics.Imaging.SoftwareBitmap])

$langs = if ($Lang -eq 'auto') { [Windows.Media.Ocr.OcrEngine]::AvailableRecognizerLanguages } else { @([Windows.Globalization.Language]::new($Lang)) }
$best = $null; $bestScore = -1
foreach ($l in $langs) {
    $eng = [Windows.Media.Ocr.OcrEngine]::TryCreateFromLanguage($l)
    if (-not $eng) { continue }
    $res = Wait-Op ($eng.RecognizeAsync($bmp)) ([Windows.Media.Ocr.OcrResult])
    $lines = @($res.Lines | ForEach-Object { $_.Text })
    $text = $lines -join "`n"
    # score: letters of the language's own script, so Arabic text wins with the Arabic reader and English with the English one
    $own = if ($l.LanguageTag -like 'ar*') { [regex]::Matches($text, "[$([char]0x0600)-$([char]0x06FF)]").Count } else { [regex]::Matches($text, '[A-Za-z0-9]').Count }
    if ($own -gt $bestScore) { $bestScore = $own; $best = @{ lang = $l.LanguageTag; text = $text } }
}
$stream.Dispose()
if (-not $best) { $best = @{ lang = ''; text = '' } }
$best | ConvertTo-Json -Compress
