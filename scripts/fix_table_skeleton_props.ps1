# Исправляет ошибку Next.js/TypeScript: TableSkeletonRows принимает columns, а не cols.
# Запускать из корня проекта: .\scripts\fix_table_skeleton_props.ps1
$ErrorActionPreference = 'Stop'
$files = @(
  'frontend/app/billing/page.tsx',
  'frontend/app/customers/page.tsx',
  'frontend/app/tickets/page.tsx',
  'frontend/app/audit/page.tsx',
  'frontend/app/reports/page.tsx',
  'frontend/app/noc/page.tsx',
  'frontend/app/security/page.tsx',
  'frontend/app/ops/page.tsx',
  'frontend/app/provisioning/page.tsx',
  'frontend/app/governance/page.tsx',
  'frontend/app/risk/page.tsx',
  'frontend/app/quality/page.tsx',
  'frontend/app/sre/page.tsx'
)
foreach ($file in $files) {
  if (Test-Path $file) {
    $text = Get-Content $file -Raw -Encoding UTF8
    $new = $text -replace '(<TableSkeletonRows[^>]*?)\scols=', '$1 columns='
    if ($new -ne $text) {
      Set-Content -Path $file -Value $new -NoNewline -Encoding UTF8
      Write-Host "fixed $file"
    } else {
      Write-Host "ok $file"
    }
  }
}
Write-Host "Done. Now run: docker compose build --no-cache frontend"
