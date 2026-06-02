$ErrorActionPreference = "Stop"
$OutputEncoding = [System.Text.UTF8Encoding]::new($false)
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new($false)

$Base = if ($env:BASE) { $env:BASE } else { "http://localhost:8000" }

function Login($Email, $Password) {
  $body = @{ email = $Email; password = $Password } | ConvertTo-Json -Compress
  (Invoke-RestMethod -Method POST -Uri "$Base/api/auth/login" -ContentType "application/json" -Body $body).access_token
}

function Check($Name, $Method, $Path, $Token = $null, $Body = $null) {
  $headers = @{}
  if ($Token) {
    $headers.Authorization = "Bearer $Token"
  }

  try {
    $params = @{
      Method = $Method
      Uri = "$Base$Path"
      Headers = $headers
      UseBasicParsing = $true
    }
    if ($Body) {
      $params.ContentType = "application/json"
      $params.Body = ($Body | ConvertTo-Json -Compress)
    }
    $response = Invoke-WebRequest @params
    Write-Host ("PASS {0,-24} {1,3} {2}" -f $Name, [int]$response.StatusCode, $Path)
  } catch [System.Net.WebException] {
    $status = if ($_.Exception.Response) { [int]$_.Exception.Response.StatusCode } else { 0 }
    Write-Host ("FAIL {0,-24} {1,3} {2}" -f $Name, $status, $Path)
    if ($status -ge 500 -or $status -eq 0) {
      throw
    }
  }
}

$leadSuffix = Get-Random -Minimum 1000000 -Maximum 9999999
$admin = Login "admin@isp.local" "admin"
$operator = Login "operator@isp.local" "operator"
$engineer = Login "engineer@isp.local" "engineer"
$customer = Login "ivanov@isp.local" "ivanov"

Check "health" GET "/api/health"
Check "swagger" GET "/api/docs"
Check "public tariffs" GET "/api/public/tariffs"
Check "public lead" POST "/api/public/leads" $null @{
  full_name = "Smoke Lead"
  phone = "+7900$leadSuffix"
  address = "Moscow smoke API"
  tariff_code = "HOME_700"
  source = "api_smoke"
}
Check "customers" GET "/api/customers?limit=5" $operator
Check "tickets" GET "/api/tickets?limit=5" $operator
Check "billing invoices" GET "/api/billing/invoices?limit=5" $operator
Check "reports dashboard" GET "/api/reports/dashboard" $operator
Check "security posture" GET "/api/security/posture" $admin
Check "governance catalog" GET "/api/governance/data-catalog" $engineer
Check "risk matrix" GET "/api/risk/matrix" $engineer
Check "quality gates" GET "/api/quality/gates" $engineer
Check "sre runbooks" GET "/api/sre/runbooks" $engineer
Check "noc nodes" GET "/api/noc/nodes" $engineer
Check "portal me" GET "/api/portal/me" $customer
Check "portal invoices" GET "/api/portal/invoices" $customer
Check "portal tickets" GET "/api/portal/tickets" $customer
