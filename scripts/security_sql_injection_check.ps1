$ErrorActionPreference = "Stop"
[Console]::OutputEncoding = [System.Text.UTF8Encoding]::new()

$ApiBase = if ($env:ISPNet_API_BASE) { $env:ISPNet_API_BASE.TrimEnd("/") } else { "http://localhost:8000" }
$OutDir = Join-Path (Resolve-Path ".").Path "docs\security"
New-Item -ItemType Directory -Force -Path $OutDir | Out-Null

function Invoke-JsonRequest {
    param(
        [Parameter(Mandatory = $true)][string]$Method,
        [Parameter(Mandatory = $true)][string]$Url,
        [object]$Body = $null,
        [hashtable]$Headers = @{}
    )

    $requestHeaders = @{ Accept = "application/json" }
    foreach ($key in $Headers.Keys) { $requestHeaders[$key] = $Headers[$key] }

    $payload = $null
    if ($null -ne $Body) {
        $payload = $Body | ConvertTo-Json -Depth 8
        $requestHeaders["Content-Type"] = "application/json; charset=utf-8"
    }

    try {
        $response = Invoke-WebRequest -Method $Method -Uri $Url -Headers $requestHeaders -Body $payload -UseBasicParsing
        return [pscustomobject]@{
            StatusCode = [int]$response.StatusCode
            Body       = [string]$response.Content
        }
    } catch {
        $status = 0
        $content = $_.Exception.Message
        if ($_.Exception.Response) {
            $status = [int]$_.Exception.Response.StatusCode
            try {
                $stream = $_.Exception.Response.GetResponseStream()
                $reader = New-Object System.IO.StreamReader($stream)
                $content = $reader.ReadToEnd()
            } catch {
                $content = $_.Exception.Message
            }
        }
        return [pscustomobject]@{
            StatusCode = $status
            Body       = [string]$content
        }
    }
}

function Invoke-DbScalar {
    param([Parameter(Mandatory = $true)][string]$Sql)
    $result = docker exec ispnet_pg psql -U isp -d ispdb -t -A -v ON_ERROR_STOP=1 -c $Sql
    return ($result | Select-Object -Last 1).Trim()
}

function Assert-True {
    param([bool]$Condition, [string]$Message)
    if (-not $Condition) {
        throw "FAIL: $Message"
    }
}

$startedAt = Get-Date
$lines = New-Object System.Collections.Generic.List[string]
$lines.Add("SQL injection security check")
$lines.Add("Started: $($startedAt.ToString('yyyy-MM-dd HH:mm:ss zzz'))")
$lines.Add("API base: $ApiBase")
$lines.Add("")

$health = Invoke-JsonRequest -Method GET -Url "$ApiBase/api/health"
Assert-True ($health.StatusCode -eq 200) "backend health endpoint is unavailable"
$lines.Add("[PASS] Backend is alive: GET /api/health -> HTTP $($health.StatusCode)")

$loginInjection = Invoke-JsonRequest -Method POST -Url "$ApiBase/api/auth/login" -Body @{
    email = "admin@isp.local' OR '1'='1' --"
    password = "wrong-password"
}
Assert-True ($loginInjection.StatusCode -in @(400, 401, 422)) "SQLi payload authenticated or returned unexpected status $($loginInjection.StatusCode)"
$lines.Add("[PASS] Login SQLi is rejected: POST /api/auth/login -> HTTP $($loginInjection.StatusCode)")
$lines.Add("       Payload email: admin@isp.local' OR '1'='1' --")

$adminLogin = Invoke-JsonRequest -Method POST -Url "$ApiBase/api/auth/login" -Body @{
    email = "admin@isp.local"
    password = "admin"
}
Assert-True ($adminLogin.StatusCode -eq 200) "failed to get admin token for protected endpoints"
$admin = $adminLogin.Body | ConvertFrom-Json
$authHeaders = @{ Authorization = "Bearer $($admin.access_token)" }
$lines.Add("[PASS] Control admin login works: POST /api/auth/login -> HTTP 200")

$customerCountBefore = [int](Invoke-DbScalar "SELECT COUNT(*) FROM crm.customer;")
$leadCountBefore = [int](Invoke-DbScalar "SELECT COUNT(*) FROM crm.lead_request;")

$customerSearchPayload = "' OR 1=1 --"
$encodedQ = [System.Uri]::EscapeDataString($customerSearchPayload)
$customerSearch = Invoke-JsonRequest -Method GET -Url "$ApiBase/api/customers?q=$encodedQ&limit=5" -Headers $authHeaders
Assert-True ($customerSearch.StatusCode -eq 200) "customer search with SQLi payload returned HTTP $($customerSearch.StatusCode)"
$searchJson = $customerSearch.Body | ConvertFrom-Json
Assert-True ($searchJson.total -le $customerCountBefore) "payload search returned more rows than existing customers"
$lines.Add("[PASS] Customer search SQLi is treated as text: GET /api/customers?q=... -> HTTP 200, total=$($searchJson.total)")
$lines.Add("       Payload q: $customerSearchPayload")

$leadPayloadText = "Ivan'); DROP TABLE crm.customer; --"
$leadInjection = Invoke-JsonRequest -Method POST -Url "$ApiBase/api/public/leads" -Body @{
    full_name = $leadPayloadText
    phone = "+7 900 555-44-33"
    address = "Moscow, Test street, 12"
    tariff_code = "HOME_700"
    source = "security_sql_injection_check"
}
Assert-True ($leadInjection.StatusCode -eq 201) "public lead with SQLi payload was not handled as data"
$customerTable = Invoke-DbScalar "SELECT to_regclass('crm.customer') IS NOT NULL;"
$leadTable = Invoke-DbScalar "SELECT to_regclass('crm.lead_request') IS NOT NULL;"
$customerCountAfter = [int](Invoke-DbScalar "SELECT COUNT(*) FROM crm.customer;")
$leadCountAfter = [int](Invoke-DbScalar "SELECT COUNT(*) FROM crm.lead_request;")
Assert-True ($customerTable -eq "t") "crm.customer is unavailable after SQLi check"
Assert-True ($leadTable -eq "t") "crm.lead_request is unavailable after SQLi check"
Assert-True ($customerCountAfter -eq $customerCountBefore) "customer count changed after DROP TABLE payload"
Assert-True ($leadCountAfter -eq ($leadCountBefore + 1)) "test lead was not saved as ordinary data"
$lines.Add("[PASS] SQL command inside public lead field did not execute: POST /api/public/leads -> HTTP 201")
$lines.Add("       Payload full_name: $leadPayloadText")
$lines.Add("[PASS] crm.customer exists after check, rows before/after: $customerCountBefore/$customerCountAfter")
$lines.Add("[PASS] crm.lead_request exists after check, rows before/after: $leadCountBefore/$leadCountAfter")

$finishedAt = Get-Date
$lines.Add("")
$lines.Add("Finished: $($finishedAt.ToString('yyyy-MM-dd HH:mm:ss zzz'))")
$lines.Add("Result: PASS")
$lines.Add("")
$lines.Add("Burp Repeater hint:")
$lines.Add("1. POST $ApiBase/api/auth/login")
$lines.Add("2. Body: {`"email`":`"admin@isp.local' OR '1'='1' --`",`"password`":`"wrong-password`"}")
$lines.Add("3. Expected: HTTP 401/422, token is not issued.")

$out = Join-Path $OutDir "sql_injection_check_output.txt"
$lines | Set-Content -LiteralPath $out -Encoding UTF8
$lines | ForEach-Object { Write-Host $_ }
Write-Host ""
Write-Host "Saved: $out"
