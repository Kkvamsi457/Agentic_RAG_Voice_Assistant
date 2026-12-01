
$ErrorActionPreference = 'Stop'

New-Item -ItemType Directory -Force .\models\piper | Out-Null

python -m piper.download_voices --data-dir .\models\piper en_US-lessac-medium

python -m piper.download_voices --data-dir .\models\piper hi_IN-pratham-medium

python -m piper.download_voices --data-dir .\models\piper te_IN-maya-medium

Write-Host "Piper English, Hindi and Telugu voice downloads completed." -ForegroundColor Green
