param([string]$Root = (Split-Path -Parent $PSScriptRoot))
$ErrorActionPreference = 'Stop'
$capture = Join-Path $Root 'tmp/demo-capture'
New-Item -ItemType Directory -Force $capture | Out-Null
$source = Join-Path $capture 'student-phrase.wav'
$target = Join-Path $capture 'student-phrase-clear.wav'
function Write-FictionalSpeech([string]$path, [string]$text, [int]$rate) {
    $stream = New-Object -ComObject SAPI.SpFileStream
    $stream.Open($path, 3, $false)
    try {
        $voice = New-Object -ComObject SAPI.SpVoice
        $voice.AudioOutputStream = $stream
        if ($rate -lt 0) { $voice.Rate = -2 } else { $voice.Rate = 1 }
        [void]$voice.Speak($text)
    } finally {
        $stream.Close()
    }
}
Write-FictionalSpeech $source 'We can leave the shower for today.' -2
Write-FictionalSpeech (Join-Path $capture 'bridge-offer.wav') 'Back in the first conversation, I offer Margaret a warm towel and ask about her concerns.' 1
Write-FictionalSpeech (Join-Path $capture 'bridge-memory.wav') 'When I mention the towel again, Margaret remembers the offer.' 1
ffmpeg -nostdin -hide_banner -loglevel error -y -i $source -af 'loudnorm=I=-11:TP=-0.8:LRA=6' -ar 24000 $target
if ($LASTEXITCODE) { exit $LASTEXITCODE }
