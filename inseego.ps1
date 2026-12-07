[CmdletBinding()]
param(
    [ValidateSet('Help','Status','StartTemp','EnablePersistent','Start','Stop','RestoreStock','Build','Capture','Backup')]
    [string]$Action = 'Help',
    [string]$Serial,
    [string]$AdbPath,
    [string]$PythonPath
)
$ErrorActionPreference = 'Stop'
$script:ProjectRoot = $PSScriptRoot
. (Join-Path $PSScriptRoot 'scripts\Device.ps1')

if ($Action -eq 'Help') {
    @'
Inseego_UI
  .\inseego.ps1 -Action Status            Read device state
  .\inseego.ps1 -Action StartTemp         Upload and run for 10 minutes
  .\inseego.ps1 -Action EnablePersistent Upload, enable at boot and start
  .\inseego.ps1 -Action Start             Start the installed persistent unit
  .\inseego.ps1 -Action Stop              Stock UI for this session
  .\inseego.ps1 -Action RestoreStock      Stock UI now and at future boots
  .\inseego.ps1 -Action Build             Offline font + example PNG build
  .\inseego.ps1 -Action Capture           Live framebuffer RGB (PNG if Pillow exists)
  .\inseego.ps1 -Action Backup            Local UI-only backup, excludes Clash secrets
Optional: -AdbPath C:\path\adb.exe -Serial DEVICE_SERIAL -PythonPath C:\path\python.exe
'@ | Write-Output
    return
}

if (-not $PythonPath) {
    $venv = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
    $PythonPath = if (Test-Path -LiteralPath $venv) { $venv } else { 'python' }
}
if ($Action -eq 'Build') {
    & $PythonPath (Join-Path $PSScriptRoot 'tools\build_assets.py')
    if ($LASTEXITCODE) { throw 'Local asset build failed. Install requirements-dev.txt first.' }
    return
}

$script:AdbExecutable = Resolve-InseegoAdb $AdbPath
Connect-Inseego $Serial
$stamp = [DateTime]::UtcNow.ToString('yyyyMMdd-HHmmss') + 'Z'

switch ($Action) {
    'Status' { Get-InseegoStatus }
    'StartTemp' {
        Assert-InseegoPrerequisites
        try {
            Stop-InseegoWriters
            Upload-InseegoPayload
            $null = Invoke-InseegoShell 'systemctl reset-failed inseego-screen-demo.service inseego-screen-restore.service 2>/dev/null || true
systemd-run --unit=inseego-screen-restore --on-active=660s /bin/sh /data/inseego-screen-demo/restore.sh && systemctl is-active --quiet inseego-screen-restore.timer'
            $null = Invoke-InseegoShell 'systemd-run --unit=inseego-screen-demo --property=RuntimeMaxSec=620 --property="ExecStopPost=/bin/systemctl start devui.service" /usr/bin/python3 /data/inseego-screen-demo/demo.py'
            Wait-InseegoDisplay 'inseego-screen-demo.service'
            Write-Output 'Temporary UI ready: 600s app limit, 620s systemd limit, 660s recovery timer. Boot default unchanged.'
        } catch {
            $null = Invoke-InseegoShell 'systemctl stop inseego-screen-demo.service inseego-screen-restore.timer 2>/dev/null || true
systemctl start devui.service' -AllowFailure
            throw
        }
    }
    'EnablePersistent' {
        Assert-InseegoPrerequisites
        $previousStock = (Invoke-InseegoShell 'systemctl is-enabled devui.service' -AllowFailure).Text.Trim()
        $previousCustom = (Invoke-InseegoShell 'systemctl is-enabled inseego-screen.service' -AllowFailure).Text.Trim()
        try {
            Stop-InseegoWriters
            Upload-InseegoPayload
            Push-InseegoFile (Join-Path $PSScriptRoot 'deploy\device\inseego-screen.service') '/data/inseego-screen-demo/inseego-screen.service'
            $null = Invoke-InseegoShell 'cp /data/inseego-screen-demo/inseego-screen.service /etc/systemd/system/inseego-screen.service && chmod 644 /etc/systemd/system/inseego-screen.service && systemctl daemon-reload'
            $load = (Invoke-InseegoShell 'systemctl show inseego-screen.service --no-pager -p LoadState').Text
            if ($load -notmatch 'LoadState=loaded') { throw 'systemd could not load the persistent unit.' }
            $null = Invoke-InseegoShell 'systemctl disable devui.service && systemctl enable inseego-screen.service && systemctl start inseego-screen.service'
            Wait-InseegoDisplay 'inseego-screen.service' -Persistent
            Write-Output 'Persistent UI ready and enabled at boot, without a runtime limit.'
        } catch {
            $null = Invoke-InseegoShell 'systemctl stop inseego-screen.service 2>/dev/null || true
systemctl start devui.service' -AllowFailure
            foreach ($old in @(@('devui.service',$previousStock),@('inseego-screen.service',$previousCustom))) {
                $verb = if ($old[1] -eq 'enabled') { 'enable' } else { 'disable' }
                $null = Invoke-InseegoShell ("systemctl $verb '" + $old[0] + "'") -AllowFailure
            }
            throw
        }
    }
    'Start' {
        Assert-InseegoPrerequisites
        Stop-InseegoWriters
        $null = Invoke-InseegoShell 'systemctl reset-failed inseego-screen.service 2>/dev/null || true
systemctl start inseego-screen.service'
        Wait-InseegoDisplay 'inseego-screen.service'
        Write-Output 'Installed custom UI started; boot enablement unchanged.'
    }
    'Stop' {
        Stop-InseegoWriters
        $null = Invoke-InseegoShell 'systemctl start devui.service && systemctl is-active --quiet devui.service'
        Write-Output 'Stock UI started for this session; boot enablement unchanged.'
    }
    'RestoreStock' {
        Stop-InseegoWriters
        $null = Invoke-InseegoShell 'systemctl disable inseego-screen.service 2>/dev/null || true
systemctl enable devui.service && systemctl start devui.service && systemctl is-active --quiet devui.service && systemctl is-enabled --quiet devui.service'
        Write-Output 'Stock UI is active and enabled at boot; custom files retained.'
    }
    'Capture' {
        $null = Invoke-InseegoShell 'mkdir -p /data/inseego-screen-demo'
        Push-InseegoFile (Join-Path $PSScriptRoot 'diagnostics\capture.py') '/data/inseego-screen-demo/capture.py'
        $null = Invoke-InseegoShell 'python3 /data/inseego-screen-demo/capture.py'
        $folder = Join-Path $PSScriptRoot 'artifacts\captures'
        New-Item -ItemType Directory -Path $folder -Force | Out-Null
        $path = Join-Path $folder ($stamp + '.rgb')
        & $script:AdbExecutable -s $script:SelectedSerial pull '/data/inseego-screen-demo/live.rgb' $path
        if ($LASTEXITCODE) { throw 'Framebuffer download failed.' }
        Write-Output "RGB capture: $path"
        & $PythonPath (Join-Path $PSScriptRoot 'tools\rgb_to_png.py') $path
        if ($LASTEXITCODE) { Write-Warning 'RGB saved. Install Pillow to convert it to PNG.' }
    }
    'Backup' {
        $folder = Join-Path $PSScriptRoot ('backups\' + $stamp)
        New-Item -ItemType Directory -Path $folder -Force | Out-Null
        Get-InseegoStatus | Set-Content -LiteralPath (Join-Path $folder 'state.txt') -Encoding utf8
        $remote = '/tmp/inseego-ui-' + $stamp + '.tar.gz'
        $command = 'test -d /data/inseego-screen-demo && tar -czf "' + $remote + '" -C / data/inseego-screen-demo'
        $null = Invoke-InseegoShell $command
        & $script:AdbExecutable -s $script:SelectedSerial pull $remote (Join-Path $folder 'ui-payload.tar.gz')
        if ($LASTEXITCODE) { throw 'Backup download failed.' }
        $unit = (Invoke-InseegoShell 'cat /etc/systemd/system/inseego-screen.service' -AllowFailure)
        if ($unit.ExitCode -eq 0) { $unit.Text | Set-Content -LiteralPath (Join-Path $folder 'inseego-screen.service') -Encoding utf8 }
        Write-Output "UI backup: $folder (not a firmware/partition backup)"
    }
}
