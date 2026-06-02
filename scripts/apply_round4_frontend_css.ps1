$ErrorActionPreference = "Stop"
$cssPath = "frontend/app/globals.css"
$addPath = "frontend/app/globals.css.add"
if (-not (Test-Path $cssPath)) { throw "Not found: $cssPath" }
if (-not (Test-Path $addPath)) { throw "Not found: $addPath" }
$css = Get-Content $cssPath -Raw -Encoding UTF8
$add = Get-Content $addPath -Raw -Encoding UTF8
if ($css -notmatch "round4: public footer grid") {
  Set-Content $cssPath ($css + "`n" + $add) -Encoding UTF8 -NoNewline
  Write-Host "patched $cssPath"
} else {
  Write-Host "ok $cssPath already patched"
}
