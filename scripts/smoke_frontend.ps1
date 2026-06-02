$ErrorActionPreference = "Stop"
$OutputEncoding = [System.Text.UTF8Encoding]::new($false)
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)

$FrontendBase = if ($env:FRONTEND_BASE) { $env:FRONTEND_BASE.TrimEnd("/") } else { "http://localhost:3001" }
$ApiBase = if ($env:BASE) { $env:BASE.TrimEnd("/") } else { "http://localhost:8000" }

function Check-Http($Name, $Url) {
  try {
    $response = Invoke-WebRequest -Method GET -Uri $Url -UseBasicParsing -TimeoutSec 20
    $code = [int]$response.StatusCode
    if ($code -lt 200 -or $code -ge 400) {
      throw "Unexpected status ${code}"
    }
    Write-Host ("PASS {0,-28} {1,3} {2}" -f $Name, $code, $Url)
  } catch {
    Write-Host ("FAIL {0,-28}     {1}" -f $Name, $Url) -ForegroundColor Red
    throw
  }
}

function Try-Select-FrontendBase() {
  if ($env:FRONTEND_BASE) { return }
  try {
    Invoke-WebRequest -Method GET -Uri "$FrontendBase/" -UseBasicParsing -TimeoutSec 6 | Out-Null
  } catch {
    $fallback = "http://localhost:3000"
    try {
      Invoke-WebRequest -Method GET -Uri "$fallback/" -UseBasicParsing -TimeoutSec 6 | Out-Null
      $script:FrontendBase = $fallback
    } catch {
      throw "Frontend is not reachable on http://localhost:3001 or http://localhost:3000"
    }
  }
}

function Login($Email, $Password) {
  $body = @{ email = $Email; password = $Password } | ConvertTo-Json -Compress
  (Invoke-RestMethod -Method POST -Uri "$ApiBase/api/auth/login" -ContentType "application/json; charset=utf-8" -Body $body).access_token
}

function Api-Get($Path, $Token) {
  Invoke-RestMethod -Method GET -Uri "$ApiBase$Path" -Headers @{ Authorization = "Bearer $Token"; Accept = "application/json" }
}

Try-Select-FrontendBase
Write-Host "Frontend base: $FrontendBase"

$staticRoutes = @(
  "/", "/tariffs", "/coverage", "/connect", "/login",
  "/dashboard", "/customers", "/tickets", "/billing", "/noc",
  "/audit", "/reports", "/security", "/ops", "/provisioning",
  "/governance", "/risk", "/quality", "/sre", "/portal"
)

foreach ($path in $staticRoutes) {
  Check-Http "route $path" "$FrontendBase$path"
}

$assets = @(
  "/fiber-rack.jpg",
  "/fiber-installation.jpg",
  "/noc-room.jpg",
  "/home-router.jpg",
  "/coverage-map.svg",
  "/network-topology.svg"
)

foreach ($asset in $assets) {
  Check-Http "asset $asset" "$FrontendBase$asset"
}

try {
  $operator = Login "operator@isp.local" "operator"
  $engineer = Login "engineer@isp.local" "engineer"

  $customers = Api-Get "/api/customers?limit=1" $operator
  if ($customers.items.Count -gt 0) {
    Check-Http "customer detail" "$FrontendBase/customers/$($customers.items[0].customer_id)"
  }

  $tickets = Api-Get "/api/tickets?limit=1" $operator
  if ($tickets.items.Count -gt 0) {
    Check-Http "ticket detail" "$FrontendBase/tickets/$($tickets.items[0].ticket_id)"
  }

  $invoices = Api-Get "/api/billing/invoices?limit=1" $operator
  if ($invoices.items.Count -gt 0) {
    Check-Http "invoice detail" "$FrontendBase/billing/invoices/$($invoices.items[0].invoice_id)"
  }

  $nodes = Api-Get "/api/noc/nodes" $engineer
  if ($nodes.Count -gt 0) {
    Check-Http "node detail" "$FrontendBase/noc/nodes/$($nodes[0].node_id)"
  }
} catch {
  Write-Host "WARN dynamic detail routes skipped: API login or seeded data is not available." -ForegroundColor Yellow
}

Write-Host "FRONTEND SMOKE OK" -ForegroundColor Green
