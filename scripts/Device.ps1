# Shared helpers. Loaded by the root inseego.ps1 entry point.
function Resolve-InseegoAdb {
    param([string]$RequestedPath)
    if ($RequestedPath) {
        if (-not (Test-Path -LiteralPath $RequestedPath -PathType Leaf)) { throw "ADB does not exist: $RequestedPath" }
        return (Resolve-Path -LiteralPath $RequestedPath).Path
    }
    $found = Get-Command adb.exe -ErrorAction SilentlyContinue
    if ($found) { return $found.Source }
    $candidates = @()
    foreach ($sdk in @($env:ANDROID_HOME, $env:ANDROID_SDK_ROOT)) {
        if ($sdk) { $candidates += Join-Path $sdk 'platform-tools\adb.exe' }
    }
    if ($env:LOCALAPPDATA) { $candidates += Join-Path $env:LOCALAPPDATA 'Android\Sdk\platform-tools\adb.exe' }
    if ($env:USERPROFILE) { $candidates += Join-Path $env:USERPROFILE 'AppData\Local\Android\Sdk\platform-tools\adb.exe' }
    foreach ($candidate in $candidates) {
        if (Test-Path -LiteralPath $candidate -PathType Leaf) { return $candidate }
    }
    throw 'ADB not found. Pass -AdbPath C:\path\to\adb.exe.'
}

function Connect-Inseego {
    param([string]$RequestedSerial)
    $lines = @(& $script:AdbExecutable devices 2>&1)
    if ($LASTEXITCODE) { throw 'Could not list ADB devices.' }
    $online = @($lines | ForEach-Object {
        if ($_ -match '^(\S+)\s+device(?:\s|$)') { $Matches[1] }
    })
    if ($RequestedSerial) {
        if ($online -notcontains $RequestedSerial) { throw 'The requested ADB device is not online/authorized.' }
        $script:SelectedSerial = $RequestedSerial
    } else {
        if ($online.Count -ne 1) { throw "Expected one authorized ADB device; found $($online.Count). Connect the device or pass -Serial." }
        $script:SelectedSerial = $online[0]
    }
}

function Invoke-InseegoShell {
    param([Parameter(Mandatory)][string]$Command, [switch]$AllowFailure)
    # This firmware's adbd does not reliably propagate remote exit codes.
    # A randomized marker is emitted by /bin/sh itself; commands are fixed
    # project commands, never subscription URLs or other untrusted input.
    $marker = '__INSEEGO_RC_' + [guid]::NewGuid().ToString('N')
    $payload = "{`n$Command`n}`n" + '__inseego_rc=$?' + "`n" + "printf '\n${marker}:%s\n' " + '"$__inseego_rc"'
    $raw = @(& $script:AdbExecutable -s $script:SelectedSerial shell $payload 2>&1)
    $output = ($raw | ForEach-Object { $_.ToString() }) -join "`n"
    $pattern = '(?m)^' + [regex]::Escape($marker) + ':(\d+)\s*$'
    $markers = [regex]::Matches($output, $pattern)
    if ($markers.Count -eq 0) { throw "Device did not return a command result marker. $output" }
    $rc = [int]$markers[$markers.Count - 1].Groups[1].Value
    $clean = [regex]::Replace($output, $pattern, '').Trim()
    if ($rc -ne 0 -and -not $AllowFailure) { throw "Device command failed ($rc): $clean" }
    return [pscustomobject]@{ Text = $clean; ExitCode = $rc }
}

function Push-InseegoFile {
    param([string]$LocalPath, [string]$RemotePath)
    if (-not (Test-Path -LiteralPath $LocalPath -PathType Leaf)) { throw "Missing project file: $LocalPath" }
    & $script:AdbExecutable -s $script:SelectedSerial push $LocalPath $RemotePath
    if ($LASTEXITCODE) { throw "Upload failed: $LocalPath" }
    $expected = (Get-FileHash -LiteralPath $LocalPath -Algorithm SHA256).Hash.ToLowerInvariant()
    $actual = (Invoke-InseegoShell "sha256sum '$RemotePath'").Text
    if ($actual -notmatch ('(?i)^' + $expected + '\s')) { throw "Uploaded file hash mismatch: $RemotePath" }
}

function Assert-InseegoPrerequisites {
    if ((Invoke-InseegoShell 'id -u').Text -ne '0') { throw 'Root ADB shell is required.' }
    $null = Invoke-InseegoShell 'command -v python3 >/dev/null && command -v systemctl >/dev/null && test -c /dev/fb0 && test -c /dev/input/event2 && test -e /sys/devices/platform/1b22000.lcd/on && test -e /sys/bus/i2c/devices/3-0024/on'
}

function Stop-InseegoWriters {
    # Stop the independent timer before stopping the UI, so an old timer
    # cannot interrupt the new mode later. Missing units are expected.
    $null = Invoke-InseegoShell 'systemctl stop inseego-screen-restore.timer inseego-screen-restore.service 2>/dev/null || true
systemctl stop inseego-screen-demo.service inseego-screen.service 2>/dev/null || true'
}

function Upload-InseegoPayload {
    $null = Invoke-InseegoShell 'mkdir -p /data/inseego-screen-demo'
    $files = @{
        'src\demo.py' = 'demo.py'
        'assets\fonts.json.gz' = 'fonts.json.gz'
        'deploy\device\fallback.sh' = 'fallback.sh'
        'deploy\device\restore.sh' = 'restore.sh'
        'diagnostics\capture.py' = 'capture.py'
    }
    foreach ($file in $files.GetEnumerator()) {
        Push-InseegoFile (Join-Path $script:ProjectRoot $file.Key) ('/data/inseego-screen-demo/' + $file.Value)
    }
}

function Wait-InseegoDisplay {
    param([string]$Service, [switch]$Persistent)
    # Type=simple is marked active before Python initializes the screen.
    for ($attempt = 0; $attempt -lt 20; $attempt++) {
        $state = (Invoke-InseegoShell "systemctl show '$Service' --no-pager -p ActiveState -p SubState -p UnitFileState -p RuntimeMaxUSec`nsystemctl is-active devui.service || true").Text
        if ($state -match 'ActiveState=active' -and $state -notmatch '(?m)^active\s*$') {
            if ($Persistent -and ($state -notmatch 'UnitFileState=enabled' -or $state -notmatch 'RuntimeMaxUSec=infinity')) {
                throw 'Persistent enablement/runtime-limit verification failed.'
            }
            $ready = Invoke-InseegoShell 'test "$(cat /sys/devices/platform/1b22000.lcd/on)" = 1 && grep -q "is ENABLED" /sys/bus/i2c/devices/3-0024/on' -AllowFailure
            if ($ready.ExitCode -eq 0) { return }
        }
        Start-Sleep -Milliseconds 500
    }
    throw "Custom display did not reach its ready state: $state"
}

function Get-InseegoStatus {
    return (Invoke-InseegoShell 'date -u
for unit in inseego-screen.service inseego-screen-demo.service devui.service; do
    printf "\n%s\n" "$unit"
    systemctl show "$unit" --no-pager -p LoadState -p ActiveState -p SubState -p UnitFileState -p RuntimeMaxUSec 2>/dev/null || true
done
printf "\nRecovery timer\n"
systemctl list-timers --all --no-pager | grep inseego-screen || true
printf "\nLCD\n"
cat /sys/devices/platform/1b22000.lcd/on
printf "\nTouch\n"
cat /sys/bus/i2c/devices/3-0024/on').Text
}
