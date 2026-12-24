# Monitor do A2DP (driver Alternative A2DP) - detecta cortes/mudez no stream.
#
# Nao grava MAC: descobre a chave do dispositivo pelo nome em Capability\Name.
# Amostra o estado negociado e o estado do endpoint de audio, e registra
# qualquer transicao. No fim, correlaciona com eventos BTHUSB/BTHPORT.
#
# Uso: pwsh -File tools/monitor_a2dp.ps1 -Minutes 10 -IntervalMs 500

[CmdletBinding()]
param(
    [double]$Minutes = 10,
    [int]$IntervalMs = 500,
    [string]$DeviceNameLike = "QCY",
    [string]$LogPath = ""
)

$ErrorActionPreference = "Continue"
$svc = "HKLM:\SYSTEM\CurrentControlSet\Services\AltA2DP\Parameters\Devices"
$mmRoot = "HKLM:\SOFTWARE\Microsoft\Windows\CurrentVersion\MMDevices\Audio\Render"

function Write-Log {
    param([string]$Text)
    $line = "{0:yyyy-MM-dd HH:mm:ss.fff}  {1}" -f (Get-Date), $Text
    Write-Output $line
    if ($LogPath) { Add-Content -LiteralPath $LogPath -Value $line -Encoding utf8 }
}

# --- localiza a chave do dispositivo no driver (sem MAC no codigo) ---
$devKey = $null
$devId = $null
foreach ($cap in Get-ChildItem "$svc\Capability" -ErrorAction SilentlyContinue) {
    $name = (Get-ItemProperty $cap.PSPath -ErrorAction SilentlyContinue).Name
    if ($name -and $name -like "*$DeviceNameLike*") {
        $candidate = "$svc\Current\$($cap.PSChildName)"
        if (Test-Path $candidate) { $devKey = $candidate; $devId = $cap.PSChildName; break }
    }
}
if (-not $devKey) {
    Write-Log "ERRO: nenhum dispositivo '*$DeviceNameLike*' com chave Current no driver AltA2DP."
    exit 1
}
Write-Log "driver: $devKey"

# --- endpoint de audio A2DP (render) correspondente ---
function Get-A2dpEndpoint {
    param([string]$Like)
    foreach ($ep in Get-ChildItem $mmRoot -ErrorAction SilentlyContinue) {
        $p = Get-ItemProperty "$($ep.PSPath)\Properties" -ErrorAction SilentlyContinue
        $n = $p."{b3f8fa53-0004-438e-9003-51a46e139bfc},6"
        $d = $p."{a45c254e-df1c-4efd-8020-67d146a850e0},2"
        if ($n -like "*$Like*" -and $d -match "ouvido|Headphone") {
            return [pscustomobject]@{
                Key   = $ep.PSChildName
                Name  = $n
                State = (Get-ItemProperty $ep.PSPath -ErrorAction SilentlyContinue).DeviceState
            }
        }
    }
    return $null
}

$ep = Get-A2dpEndpoint -Like $DeviceNameLike
Write-Log ("endpoint: " + $(if ($ep) { "$($ep.Name) [$($ep.Key)] state=$($ep.State)" } else { "nao encontrado" }))

$startedAt = Get-Date
$deadline = $startedAt.AddMinutes($Minutes)
$last = $null
$anomalies = New-Object System.Collections.Generic.List[string]
$heartbeat = $startedAt

# estado do endpoint: 1=ACTIVE 2=DISABLED 4=NOTPRESENT 8=UNPLUGGED
$stateNames = @{ 1 = "ACTIVE"; 2 = "DISABLED"; 4 = "NOTPRESENT"; 8 = "UNPLUGGED" }

Write-Log "=== inicio do monitoramento ($Minutes min, intervalo ${IntervalMs}ms) ==="

while ((Get-Date) -lt $deadline) {
    $v = Get-ItemProperty $devKey -ErrorAction SilentlyContinue
    $curEp = Get-A2dpEndpoint -Like $DeviceNameLike
    $cur = [pscustomobject]@{
        Codec    = $v.Codec
        Bitrate  = $v.Bitrate
        Opened   = $v.Opened
        Error    = $v.Error
        Sco      = $v.ScoActive
        TxMax    = $v.TxTimeMax
        Delay    = $v.Delay
        EpState  = $curEp.State
    }

    $changed = $false
    if ($null -eq $last) { $changed = $true }
    else {
        if ($cur.Opened -ne $last.Opened) { $changed = $true }
        if ($cur.Error -ne $last.Error) { $changed = $true }
        if ($cur.Sco -ne $last.Sco) { $changed = $true }
        if ($cur.EpState -ne $last.EpState) { $changed = $true }
        if ($cur.Codec -ne $last.Codec) { $changed = $true }
        if ([math]::Abs($cur.Bitrate - $last.Bitrate) -gt 8000) { $changed = $true }
    }

    if ($changed) {
        $line = "codec={0} bitrate={1} opened={2} err={3} sco={4} txmax={5} delay={6} endpoint={7}" -f `
            $cur.Codec, $cur.Bitrate, $cur.Opened, $cur.Error, $cur.Sco, $cur.TxMax, $cur.Delay, `
            $stateNames[[int]$cur.EpState]
        Write-Log "MUDANCA  $line"
    }

    # classificacao de anomalia
    if ($null -ne $last) {
        if ($cur.Opened -ne 1) {
            $anomalies.Add("$(Get-Date -f 'HH:mm:ss.fff') stream fechado (opened=$($cur.Opened))")
        }
        if ($cur.Error -ne 0 -and $cur.Error -ne $last.Error) {
            $anomalies.Add("$(Get-Date -f 'HH:mm:ss.fff') erro do driver = $($cur.Error)")
        }
        if ($cur.Sco -ne 0 -and $cur.Sco -ne $last.Sco) {
            $anomalies.Add("$(Get-Date -f 'HH:mm:ss.fff') SCO/HFP ativo = $($cur.Sco) (mudo esperado)")
        }
        if ([int]$cur.EpState -ne 1 -and $cur.EpState -ne $last.EpState) {
            $anomalies.Add("$(Get-Date -f 'HH:mm:ss.fff') endpoint = $($stateNames[[int]$cur.EpState])")
        }
        if ($last.Bitrate -gt 0 -and $cur.Bitrate -gt 0 -and
            ([math]::Abs($cur.Bitrate - $last.Bitrate) -gt 8000)) {
            $anomalies.Add("$(Get-Date -f 'HH:mm:ss.fff') bitrate saltou $($last.Bitrate) -> $($cur.Bitrate)")
        }
    }

    $last = $cur

    if (((Get-Date) - $heartbeat).TotalSeconds -ge 30) {
        Write-Log ("ok       codec={0} bitrate={1} opened={2} err={3} endpoint={4}" -f `
            $cur.Codec, $cur.Bitrate, $cur.Opened, $cur.Error, $stateNames[[int]$cur.EpState])
        $heartbeat = Get-Date
    }

    Start-Sleep -Milliseconds $IntervalMs
}

Write-Log "=== fim ==="
Write-Log ("anomalias detectadas: " + $anomalies.Count)
foreach ($a in $anomalies) { Write-Log "  $a" }

Write-Log "--- eventos de Bluetooth no periodo ---"
$events = Get-WinEvent -FilterHashtable @{
    LogName   = 'System'
    StartTime = $startedAt
} -ErrorAction SilentlyContinue | Where-Object { $_.ProviderName -match "BTH|Bluetooth|A2DP" }

if (-not $events) {
    Write-Log "  nenhum evento BTH/BTHUSB/A2DP no periodo"
}
foreach ($e in $events) {
    $msg = ($e.Message -replace "`r?`n", " ")
    if ($msg.Length -gt 180) { $msg = $msg.Substring(0, 180) + "..." }
    Write-Log ("  {0:HH:mm:ss} {1} id={2} {3}: {4}" -f $e.TimeCreated, $e.ProviderName, $e.Id, $e.LevelDisplayName, $msg)
}
