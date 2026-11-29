# p76 section 7 race proof, rewritten for Windows PowerShell.
#
# Two concurrent create-only POST /git/refs for the same claim ref. The claim
# ref must not exist when the experiment starts, and the repository must be
# disposable: the winning ref stays behind as a tombstone.
#
# Usage:
#   $env:GH_TOKEN = '<token>'
#   pwsh -File scripts/ci/test_aid_claim_race.ps1 -Repo oahcom/lab -Id AID-2099-001 -ShaA <sha> -ShaB <sha>
param(
    [Parameter(Mandatory = $true)][string]$Repo,
    [Parameter(Mandatory = $true)][string]$Id,
    [Parameter(Mandatory = $true)][string]$ShaA,
    [Parameter(Mandatory = $true)][string]$ShaB,
    [string]$Token = $env:GH_TOKEN
)

$ErrorActionPreference = "Stop"
Add-Type -AssemblyName System.Net.Http
if (-not $Token) { throw "no token in -Token or `$env:GH_TOKEN" }
if ($ShaA -eq $ShaB) { throw "SHA_A and SHA_B must differ" }

$ref = "refs/heads/aid-claims/$Id"
$api = "https://api.github.com/repos/$Repo/git"
$headers = @{
    Authorization          = "Bearer $Token"
    Accept                 = "application/vnd.github+json"
    "X-GitHub-Api-Version" = "2022-11-28"
}

function Get-Ref([string]$name) {
    try {
        return Invoke-RestMethod -Headers $headers -Uri "$api/ref/heads/$($name -replace '^refs/heads/','')"
    } catch {
        if ($_.Exception.Response.StatusCode.value__ -eq 404) { return $null }
        throw
    }
}

if (Get-Ref $ref) { throw "FAIL: $ref already exists; use a fresh id" }

$client = [System.Net.Http.HttpClient]::new()
$client.DefaultRequestHeaders.Add("Authorization", "Bearer $Token")
$client.DefaultRequestHeaders.Add("Accept", "application/vnd.github+json")
$client.DefaultRequestHeaders.Add("X-GitHub-Api-Version", "2022-11-28")
$client.DefaultRequestHeaders.Add("User-Agent", "aimb-claim-race-lab")

function New-CreateRequest([string]$sha) {
    $request = [System.Net.Http.HttpRequestMessage]::new([System.Net.Http.HttpMethod]::Post, "$api/refs")
    $payload = @{ ref = $ref; sha = $sha } | ConvertTo-Json -Compress
    $request.Content = [System.Net.Http.StringContent]::new($payload, [System.Text.Encoding]::UTF8, "application/json")
    return $request
}

# Two requests are issued before either response is awaited.
$taskA = $client.SendAsync((New-CreateRequest $ShaA))
$taskB = $client.SendAsync((New-CreateRequest $ShaB))
[System.Threading.Tasks.Task]::WaitAll(@($taskA, $taskB))

$respA = $taskA.Result
$respB = $taskB.Result
$statusA = [int]$respA.StatusCode
$statusB = [int]$respB.StatusCode
$bodyA = $respA.Content.ReadAsStringAsync().Result
$bodyB = $respB.Content.ReadAsStringAsync().Result

Write-Host "A status=$statusA sha=$ShaA"
Write-Host "A body=$bodyA"
Write-Host "B status=$statusB sha=$ShaB"
Write-Host "B body=$bodyB"

$failures = @()
$wins = @($statusA, $statusB) | Where-Object { $_ -eq 201 }
if ($wins.Count -ne 1) { $failures += "expected exactly one 201, got A=$statusA B=$statusB" }
if (-not ((($statusA -eq 201) -and ($statusB -in 409, 422)) -or (($statusB -eq 201) -and ($statusA -in 409, 422)))) {
    $failures += "expected 201 with 409/422, got A=$statusA B=$statusB"
}

$final = Get-Ref $ref
if (-not $final) { throw "FAIL: claim ref does not exist after a 201" }
$finalSha = $final.object.sha
Write-Host "final sha=$finalSha"
if ($finalSha -ne $ShaA -and $finalSha -ne $ShaB) {
    $failures += "final ref $finalSha is neither candidate"
}

# A later POST with the losing SHA must not move the ref.
$repost = New-CreateRequest ($(if ($finalSha -eq $ShaA) { $ShaB } else { $ShaA }))
$repostResp = $client.SendAsync($repost).Result
$repostStatus = [int]$repostResp.StatusCode
$after = (Get-Ref $ref).object.sha
Write-Host "repost status=$repostStatus final_after_repost=$after"
if ($repostStatus -eq 201) { $failures += "a second POST returned 201" }
if ($after -ne $finalSha) { $failures += "a second POST moved the ref from $finalSha to $after" }

if ($failures.Count -gt 0) {
    $failures | ForEach-Object { Write-Host "FAIL: $_" }
    exit 1
}
Write-Host "PASS: exactly one create succeeded; final ref=$finalSha"
exit 0
