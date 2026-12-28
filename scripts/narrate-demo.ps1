param([string]$Root = (Split-Path -Parent $PSScriptRoot))
$ErrorActionPreference = 'Stop'
$demo = Join-Path $Root 'tmp/demo-capture'
New-Item -ItemType Directory -Force $demo | Out-Null
$scriptPath = Join-Path $Root 'submission/demo-script.md'
$sections = [regex]::Split([IO.File]::ReadAllText($scriptPath), '(?m)^## .+\r?\n') | Select-Object -Skip 1
if ($sections.Count -ne 8) { throw "Expected eight narration chapters." }
for ($i = 0; $i -lt $sections.Count; $i++) {
    $stream = New-Object -ComObject SAPI.SpFileStream
    $filename = Join-Path $demo ("narration-{0}.wav" -f $i)
    $stream.Open($filename, 3, $false)
    $speaker = New-Object -ComObject SAPI.SpVoice
    $speaker.Rate = 1
    $speaker.AudioOutputStream = $stream
    $text = [regex]::Replace($sections[$i].Trim(), '\s+', ' ')
    [void]$speaker.Speak($text, 16)
    $stream.Close()
}
