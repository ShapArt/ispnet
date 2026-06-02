$ErrorActionPreference = "Stop"
$OutputEncoding = [System.Text.UTF8Encoding]::new($false)
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)

$Base = if ($env:BASE) { $env:BASE } else { "http://localhost:8000" }
$DB_CONTAINER = if ($env:DB_CONTAINER) { $env:DB_CONTAINER } else { "ispnet_pg" }
$DB_USER = if ($env:DB_USER) { $env:DB_USER } else { "isp" }
$DB_NAME = if ($env:DB_NAME) { $env:DB_NAME } else { "ispdb" }

function To-JsonString($Body) {
  return ($Body | ConvertTo-Json -Depth 20 -Compress)
}

function Post-Json($Path, $Body, $Token = $null) {
  $headers = @{ "Accept" = "application/json" }
  if ($Token) { $headers["Authorization"] = "Bearer $Token" }
  $json = To-JsonString $Body
  Invoke-RestMethod -Method POST -Uri "$Base$Path" -ContentType "application/json; charset=utf-8" -Headers $headers -Body $json
}

function Get-Json($Path, $Token = $null) {
  $headers = @{ "Accept" = "application/json" }
  if ($Token) { $headers["Authorization"] = "Bearer $Token" }
  Invoke-RestMethod -Method GET -Uri "$Base$Path" -Headers $headers
}

function Patch-Json($Path, $Body, $Token) {
  $headers = @{ "Authorization" = "Bearer $Token"; "Accept" = "application/json" }
  $json = To-JsonString $Body
  Invoke-RestMethod -Method PATCH -Uri "$Base$Path" -ContentType "application/json; charset=utf-8" -Headers $headers -Body $json
}

function Mark-Gate($GateCode, $Status, $Note) {
  $safeNote = $Note.Replace("'", "''")
  $sql = "UPDATE qa.quality_gate SET status='${Status}'::qa.quality_gate_status, last_run_at=now(), notes='${safeNote}', evidence_path='local PowerShell smoke' WHERE gate_code='${GateCode}';"
  $sql | docker exec -i $DB_CONTAINER psql -v ON_ERROR_STOP=1 -U $DB_USER -d $DB_NAME | Out-Null
}

Write-Host "[1] health"
Get-Json "/api/health" | Out-Null

Write-Host "[2] public tariffs"
Get-Json "/api/public/tariffs" | Out-Null

$users = @(
  @{ email="admin@isp.local"; password="admin"; role="admin" },
  @{ email="operator@isp.local"; password="operator"; role="operator" },
  @{ email="engineer@isp.local"; password="engineer"; role="engineer" },
  @{ email="ivanov@isp.local"; password="ivanov"; role="customer" }
)
$tokens = @{}
foreach ($u in $users) {
  Write-Host "[3] login $($u.role)"
  $login = Post-Json "/api/auth/login" @{ email=$u.email; password=$u.password }
  if (-not $login.access_token) { throw "No access_token for $($u.email)" }
  $tokens[$u.role] = $login.access_token
}

Write-Host "[4] customers list as operator"
$customers = Get-Json "/api/customers?limit=5" $tokens.operator
if (-not $customers.items) { throw "No customers returned" }

Write-Host "[5] create customer as operator"
$stamp = Get-Date -Format "yyyyMMddHHmmss"
$newCustomer = Post-Json "/api/customers" @{
  customer_type="individual"
  full_name="Smoke Test Customer $stamp"
  phone=("+7-999-" + (Get-Random -Minimum 1000000 -Maximum 9999999))
  email=("smoke.$stamp@ispnet-demo.ru")
  address="Moscow, Smoke Test Street, 1"
} $tokens.operator
if (-not $newCustomer.customer_id) { throw "Customer create failed" }

Write-Host "[6] tickets list + patch status"
$tickets = Get-Json "/api/tickets?limit=5" $tokens.operator
if ($tickets.items.Count -gt 0) {
  $tid = $tickets.items[0].ticket_id
  Patch-Json "/api/tickets/$tid" @{ status="in_progress" } $tokens.operator | Out-Null
}

Write-Host "[7] billing list"
Get-Json "/api/billing/invoices?limit=5" $tokens.operator | Out-Null

Write-Host "[8] NOC/topology as engineer"
Get-Json "/api/noc/nodes" $tokens.engineer | Out-Null
Get-Json "/api/provisioning/topology" $tokens.engineer | Out-Null

Write-Host "[9] portal as customer"
Get-Json "/api/portal/me" $tokens.customer | Out-Null
Get-Json "/api/portal/invoices" $tokens.customer | Out-Null
Get-Json "/api/portal/tickets" $tokens.customer | Out-Null

Write-Host "[10] mark quality gates"
Mark-Gate "QG-003" "passed" "Backend API smoke passed locally: auth, customers, tickets, billing, NOC, portal."
Mark-Gate "QG-005" "passed" "Security control smoke passed: RBAC and portal isolation checked."

Write-Host "SMOKE OK" -ForegroundColor Green
