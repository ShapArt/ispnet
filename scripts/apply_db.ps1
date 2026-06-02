$ErrorActionPreference = "Stop"
$OutputEncoding = [System.Text.UTF8Encoding]::new($false)
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)

$DB_CONTAINER = if ($env:DB_CONTAINER) { $env:DB_CONTAINER } else { "ispnet_pg" }
$DB_USER = if ($env:DB_USER) { $env:DB_USER } else { "isp" }
$DB_NAME = if ($env:DB_NAME) { $env:DB_NAME } else { "ispdb" }
$ROOT_DIR = Split-Path -Parent $PSScriptRoot

function Apply-Sql($Label, $File) {
  $path = Join-Path $ROOT_DIR $File
  if (-not (Test-Path $path)) {
    Write-Host "skip: ${Label}: $File not found" -ForegroundColor Yellow
    return
  }
  Write-Host "==> ${Label}: $File"
  Get-Content -Raw -Encoding UTF8 $path | docker exec -i $DB_CONTAINER psql -v ON_ERROR_STOP=1 -U $DB_USER -d $DB_NAME
  if ($LASTEXITCODE -ne 0) {
    throw "SQL script failed: $File"
  }
}

Apply-Sql "01 base schema" "db/01_schema.sql"
Apply-Sql "02 senior extensions" "db/04_senior_extensions.sql"
Apply-Sql "03 base seed" "db/02_seed.sql"
Apply-Sql "04 senior seed" "db/05_senior_seed.sql"
Apply-Sql "05 DBNS_884 naming layer" "db/06_dbns884_naming_layer.sql"
Apply-Sql "06 principal extensions" "db/08_principal_extensions.sql"
Apply-Sql "07 principal seed" "db/09_principal_seed.sql"
Apply-Sql "08 public portal + mass seed" "db/12_public_portal_and_mass_seed.sql"
Apply-Sql "09 password refresh" "db/11_fix_passwords.sql"
Apply-Sql "10 validation base" "db/07_validation.sql"
Apply-Sql "11 validation principal" "db/10_principal_validation.sql"
Apply-Sql "12 final validation" "db/13_final_validation.sql"
Apply-Sql "13 local quality evidence" "db/14_local_quality_status.sql"

Write-Host "done: database schema, users, public funnel and demo dataset are ready" -ForegroundColor Green
