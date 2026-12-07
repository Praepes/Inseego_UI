# 手动控制与排障

优先使用项目根目录 `inseego.ps1`。以下 ADB 命令用于理解和恢复现有部署，不包含刷机、重启和解锁。

## 1. 找不到设备

```powershell
$adb = (Join-Path $env:LOCALAPPDATA 'Android\Sdk\platform-tools\adb.exe')
& $adb devices -l
```

`device` 为可操作状态；`offline`、`unauthorized` 需要先恢复连接／授权。

多台在线设备通过项目入口的 `-Serial` 指定。老 adbd 仅支持 PTY，不能使用 `adb shell -T`；也不适合把多行 Python 经 stdin 直接管道输入，建议上传 `.py` 再执行。

## 2. 手动启动已有常驻服务

```powershell
& $adb shell 'systemctl reset-failed inseego-screen.service; systemctl start inseego-screen.service'
& $adb shell 'systemctl show inseego-screen.service --no-pager -p ActiveState -p SubState -p UnitFileState -p RuntimeMaxUSec'
```

预期：`active`、`running`、常驻安装时为 `enabled`、`RuntimeMaxUSec=infinity`。

这只启动已安装的服务；首次安装请使用 `EnablePersistent`，避免漏传字库、fallback 或 service 文件。

## 3. 本次回原厂与永久回原厂

### 本次切回

```powershell
.\inseego.ps1 -Action Stop
```

手动等价操作：

```powershell
& $adb shell 'systemctl stop inseego-screen-restore.timer inseego-screen-restore.service inseego-screen-demo.service inseego-screen.service; systemctl start devui.service'
```

某些单元不存在时会打印提示。停止后原有开机启用状态不变。

### 永久恢复

```powershell
.\inseego.ps1 -Action RestoreStock
```

手动等价操作：

```powershell
& $adb shell 'systemctl stop inseego-screen-restore.timer inseego-screen-restore.service inseego-screen-demo.service; systemctl disable --now inseego-screen.service; systemctl enable --now devui.service'
```

不删除自定义程序和原厂资源；以后仍可重新部署。退出 UI 不会撤销 Wi-Fi、Clash 或节点修改。

## 4. 截图变了，但屏幕没变

检查：

```powershell
& $adb shell 'systemctl is-active inseego-screen.service; systemctl is-active devui.service'
& $adb shell 'cat /sys/devices/platform/1b22000.lcd/on'
```

原厂程序和自定义程序不应同时绘制。驱动需要额外 `ioctl 0x9999` 提交刷新，单独 `mmap` 写入不够。代码已经包含该调用。

`Type=simple` 会在 Python 初始化完成前就显示 active，故新脚本还会等待原厂进程停止、LCD／触摸开启。

## 5. 有画面但不能点

```powershell
& $adb shell 'cat /sys/bus/i2c/devices/3-0024/on'
```

应包含 `nvtl_on is ENABLED`。原厂程序退出会关闭触摸面板，源程序已在启动时重新开启。若服务未正常运行，可先 `Stop` 恢复原厂，再看启动错误。

## 6. 日志和启动失败

```powershell
& $adb shell 'systemctl status inseego-screen.service --no-pager'
& $adb shell 'journalctl -u inseego-screen.service -n 50 --no-pager'
```

此前设备返回过 `No journal files were found`，因此日志并非始终可用。可先停止服务再前台运行程序，退出后回原厂：

```powershell
.\inseego.ps1 -Action Stop
& $adb shell 'python3 /data/inseego-screen-demo/demo.py'
```

上面是 600 秒临时前台模式；需要开机常驻时仍用 systemd。不要在自定义 UI 运行时再启动第二个绘屏程序。

## 7. Wi-Fi 关闭／已关闭仍报错

真实热点开关是 `set_ap_enable`；`set_enable` 是功能标志。当前程序先查询，再按需要修改，最后读回。此固件对已关闭的 AP 再次执行关闭可能返回 general error，不能只凭该返回就断言原状态改变失败。

Wi-Fi 关闭时设备列表为空正常；USB 主机不算 Wi-Fi 客户端。服务读取失败和“没有连接设备”是两种不同状态。

## 8. 节点为空、延迟超时、名字缺字

- 没有导入真实订阅时只有默认组／内置节点。
- 延迟超时时，检查蜂窝网络、节点和测试目标的连通性。
- 现在代码的控制 API 没有 Bearer secret 支持。以后收紧 9090 鉴权时，需要同步更新本机 UI 的请求头。
- 名称有新汉字时加到 `assets/extra_chars.txt` 后 `Build`，再部署。
- 本机延迟测试固定访问 `https://www.gstatic.com/generate_204`，每次用户点击才触发，不是后台批量测速。

## 9. 诊断脚本作用

| 文件 | 作用与影响 |
| --- | --- |
| `diagnostics/capture.py` | 读取 framebuffer，在 UI 目录写 `live.rgb` |
| `diagnostics/tap.py x y` | 注入真实触摸，可能触发 UI 控制按钮 |
| `diagnostics/check_touch.py` | 注入触摸并读事件，可能改变当前页面 |
| `diagnostics/check_wifi.py` | Wi-Fi 原本关闭时先开启再关闭，临时改变真实无线状态 |
| `diagnostics/check_nodes.py` | 重选当前节点并发送一次真实延迟请求 |

这些历史脚本未接入自动部署或只读状态检查。只有明确需要时才上传、运行。
