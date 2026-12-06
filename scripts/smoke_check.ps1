param(
    [string]$BaseUrl = "http://127.0.0.1:8001",
    [int]$ReadinessAttempts = 15,
    [int]$ReadinessDelaySeconds = 2
)

$ErrorActionPreference = "Stop"
$failures = 0

function Test-Endpoint {
    param(
        [string]$Path,
        [int]$ExpectedStatus
    )

    try {
        $response = Invoke-WebRequest -UseBasicParsing -Uri "$BaseUrl$Path" -TimeoutSec 10
        $actualStatus = [int]$response.StatusCode
        $headers = $response.Headers
    }
    catch {
        if ($_.Exception.Response) {
            $actualStatus = [int]$_.Exception.Response.StatusCode
            $headers = $_.Exception.Response.Headers
        }
        else {
            Write-Host "FAIL $Path - $($_.Exception.Message)" -ForegroundColor Red
            $script:failures++
            return $null
        }
    }

    if ($actualStatus -eq $ExpectedStatus) {
        Write-Host "PASS $Path - HTTP $actualStatus" -ForegroundColor Green
    }
    else {
        Write-Host "FAIL $Path - expected HTTP $ExpectedStatus, received $actualStatus" -ForegroundColor Red
        $script:failures++
    }

    return $headers
}

Write-Host "Solomon Chat production API smoke check"
Write-Host "Target: $BaseUrl"
Write-Host ""

# A freshly recreated container may need a few seconds before accepting requests.
$apiReady = $false
for ($attempt = 1; $attempt -le $ReadinessAttempts; $attempt++) {
    try {
        $startupReadiness = Invoke-RestMethod -Uri "$BaseUrl/ready" -TimeoutSec 3
        if ($startupReadiness.status -eq "ready" -and $startupReadiness.database -eq "ok") {
            $apiReady = $true
            break
        }
    }
    catch {
        if ($attempt -lt $ReadinessAttempts) {
            Start-Sleep -Seconds $ReadinessDelaySeconds
        }
    }
}

if (-not $apiReady) {
    Write-Host "FAIL API did not become ready after $ReadinessAttempts attempts" -ForegroundColor Red
    exit 1
}
Write-Host "PASS API startup readiness" -ForegroundColor Green

$readyHeaders = Test-Endpoint -Path "/ready" -ExpectedStatus 200
Test-Endpoint -Path "/health" -ExpectedStatus 200 | Out-Null
Test-Endpoint -Path "/v1/conversations" -ExpectedStatus 401 | Out-Null
Test-Endpoint -Path "/docs" -ExpectedStatus 404 | Out-Null
Test-Endpoint -Path "/openapi.json" -ExpectedStatus 404 | Out-Null

if ($readyHeaders) {
    foreach ($headerName in @("X-Content-Type-Options", "X-Frame-Options", "Referrer-Policy")) {
        if ($readyHeaders[$headerName]) {
            Write-Host "PASS security header $headerName" -ForegroundColor Green
        }
        else {
            Write-Host "FAIL missing security header $headerName" -ForegroundColor Red
            $failures++
        }
    }
}

try {
    $readiness = Invoke-RestMethod -Uri "$BaseUrl/ready" -TimeoutSec 10
    if ($readiness.status -eq "ready" -and $readiness.database -eq "ok") {
        Write-Host "PASS database readiness" -ForegroundColor Green
    }
    else {
        Write-Host "FAIL unexpected readiness response" -ForegroundColor Red
        $failures++
    }
}
catch {
    Write-Host "FAIL readiness request - $($_.Exception.Message)" -ForegroundColor Red
    $failures++
}

Write-Host ""
if ($failures -eq 0) {
    Write-Host "All smoke checks passed." -ForegroundColor Green
    exit 0
}

Write-Host "$failures smoke check(s) failed." -ForegroundColor Red
exit 1
