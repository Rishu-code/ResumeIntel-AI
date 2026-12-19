# Verifies that the running stack answers its health endpoints and that the frontend is reachable.
#
#   .\scripts\verify.ps1                       # default: backend http://localhost:8000, frontend http://localhost:3000
#   .\scripts\verify.ps1 -ApiBase http://localhost:8080 -FrontendUrl http://localhost:8080   # production stack via Nginx
#
# Exit code 0 = all checks passed, 1 = at least one check failed.

param(
    [string]$ApiBase = "http://localhost:8000",
    [string]$FrontendUrl = "http://localhost:3000",
    [switch]$SkipFrontend
)

$ErrorActionPreference = "Stop"
$failures = 0

function Invoke-Check {
    param([string]$Name, [scriptblock]$Check)
    try {
        $detail = & $Check
        Write-Host ("[PASS] {0} {1}" -f $Name, $detail) -ForegroundColor Green
    } catch {
        $script:failures++
        Write-Host ("[FAIL] {0}: {1}" -f $Name, $_.Exception.Message) -ForegroundColor Red
    }
}

Invoke-Check "Backend liveness (/healthz/)" {
    $r = Invoke-RestMethod -Uri "$ApiBase/healthz/" -TimeoutSec 10
    if ($r.status -ne "ok") { throw "unexpected body: $($r | ConvertTo-Json -Compress)" }
    "service=$($r.service) version=$($r.version)"
}

Invoke-Check "Backend liveness (/api/v1/health/live/)" {
    $r = Invoke-RestMethod -Uri "$ApiBase/api/v1/health/live/" -TimeoutSec 10
    if ($r.status -ne "ok") { throw "unexpected body" }
    "status=$($r.status)"
}

Invoke-Check "Backend readiness (PostgreSQL + Redis)" {
    try {
        $r = Invoke-RestMethod -Uri "$ApiBase/api/v1/health/ready/" -TimeoutSec 10
    } catch {
        # 503 means the database is down; the body still explains which check failed.
        throw "readiness request failed: $($_.Exception.Message)"
    }
    if ($r.status -ne "ok") {
        throw "overall=$($r.status) db=$($r.checks.database.status) redis=$($r.checks.redis.status)"
    }
    "db=$($r.checks.database.latency_ms)ms redis=$($r.checks.redis.latency_ms)ms"
}

Invoke-Check "API error envelope (unknown version returns JSON error)" {
    # Windows PowerShell 5.1 raises WebException; PowerShell 7 raises HttpResponseException.
    # Catching all errors and reading the response status works on both.
    $status = $null
    $body = $null
    try {
        Invoke-WebRequest -Uri "$ApiBase/api/v9/health/live/" -UseBasicParsing -TimeoutSec 10 | Out-Null
        throw "expected HTTP 404, got success"
    } catch {
        $response = $_.Exception.Response
        if ($null -eq $response) { throw "no HTTP response: $($_.Exception.Message)" }
        $status = [int]$response.StatusCode
        # PowerShell 5.1 has already read the body into ErrorDetails; fall back to the stream.
        $raw = $_.ErrorDetails.Message
        if ([string]::IsNullOrEmpty($raw)) {
            $raw = (New-Object System.IO.StreamReader($response.GetResponseStream())).ReadToEnd()
        }
        $body = $raw | ConvertFrom-Json
    }
    if ($status -ne 404) { throw "expected 404, got $status" }
    if ($body.error.code -ne "not_found") { throw "unexpected error code '$($body.error.code)'" }
    "HTTP $status code=$($body.error.code)"
}

if ($ApiBase -ne $FrontendUrl) {
    # Only meaningful when the browser calls the API cross-origin (dev stack). Through Nginx both
    # share one origin, so no CORS header is expected there.
    Invoke-Check "CORS allows the frontend origin" {
        $headers = @{ Origin = $FrontendUrl }
        $response = Invoke-WebRequest -Uri "$ApiBase/api/v1/health/live/" -Headers $headers -UseBasicParsing -TimeoutSec 10
        $allow = $response.Headers["Access-Control-Allow-Origin"]
        if ($allow -ne $FrontendUrl) { throw "Access-Control-Allow-Origin was '$allow'" }
        "origin=$allow"
    }
}

if (-not $SkipFrontend) {
    Invoke-Check "Frontend serves the home page" {
        # The Next.js dev server can pause while recompiling after file changes, so retry briefly.
        $lastError = $null
        for ($attempt = 1; $attempt -le 3; $attempt++) {
            try {
                $response = Invoke-WebRequest -Uri "$FrontendUrl/" -UseBasicParsing -TimeoutSec 30
                if ($response.StatusCode -ne 200) { throw "HTTP $($response.StatusCode)" }
                return "HTTP $($response.StatusCode) (attempt $attempt)"
            } catch {
                $lastError = $_.Exception.Message
            }
        }
        throw $lastError
    }
}

Write-Host ""
if ($failures -eq 0) {
    Write-Host "All checks passed." -ForegroundColor Green
    exit 0
}
Write-Host "$failures check(s) failed." -ForegroundColor Red
exit 1
