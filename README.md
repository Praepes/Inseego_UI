# Inseego_UI

Inseego 热点的自定义触摸界面，基于原厂 QTI Linux 运行，使用 320×240 屏幕和触摸输入。

项目仓库：[Praepes/Inseego_UI](https://github.com/Praepes/Inseego_UI)

## 已实现功能

- **浅色概览**：小时、分钟、日期、蜂窝网络制式、信号强度、电量和充电状态。
- **Wi-Fi 管理**：显示热点状态和连接数量；点击 Wi-Fi 卡片查看设备列表、翻页和开关热点。
- **Clash 控制**：启动、停止、重启，以及规则、全局、直连模式切换。
- **节点管理**：选择代理组、切换节点、测试节点延迟并显示毫秒。
- **原厂切换**：右上角“退出”返回原厂界面。
- **开机启动**：通过 systemd 长期运行，退出后可再次启动。

界面示例：

![概览与节点管理示例](docs/images/public-preview.png)

## 部署和管理

在 PowerShell 中进入项目：

```powershell
git clone https://github.com/Praepes/Inseego_UI.git
Set-Location .\Inseego_UI
```

全部操作通过 `inseego.ps1` 执行：

| 操作 | 命令 |
| --- | --- |
| 查看帮助 | `.\inseego.ps1 -Action Help` |
| 查看设备状态 | `.\inseego.ps1 -Action Status` |
| 临时运行 10 分钟 | `.\inseego.ps1 -Action StartTemp` |
| 部署并设为开机启动 | `.\inseego.ps1 -Action EnablePersistent` |
| 启动已安装的界面 | `.\inseego.ps1 -Action Start` |
| 本次切回原厂界面 | `.\inseego.ps1 -Action Stop` |
| 恢复原厂界面开机启动 | `.\inseego.ps1 -Action RestoreStock` |
| 构建字库和预览 | `.\inseego.ps1 -Action Build` |
| 保存屏幕截图 | `.\inseego.ps1 -Action Capture` |
| 备份界面文件 | `.\inseego.ps1 -Action Backup` |

### 长期部署

```powershell
.\inseego.ps1 -Action Backup
.\inseego.ps1 -Action EnablePersistent
.\inseego.ps1 -Action Status
```

常驻服务为 `inseego-screen.service`，开机进入自定义界面。点“退出”会在当前会话切回原厂，下次开机继续进入自定义界面。

### 临时运行

```powershell
.\inseego.ps1 -Action StartTemp
```

界面运行 10 分钟后恢复原厂。程序退出、systemd 运行上限和独立恢复定时器共同处理自动恢复。

### 恢复原厂

```powershell
# 当前会话切回原厂
.\inseego.ps1 -Action Stop

# 将开机默认也改回原厂
.\inseego.ps1 -Action RestoreStock
```

### 指定 ADB 和设备

脚本自动查找 ADB。需要指定路径或设备时：

```powershell
.\inseego.ps1 -Action Status `
  -AdbPath (Join-Path $env:LOCALAPPDATA 'Android\Sdk\platform-tools\adb.exe')

.\inseego.ps1 -Action Status -Serial '设备序列号'
```

执行策略阻止脚本时：

```powershell
powershell.exe -NoProfile -ExecutionPolicy Bypass -File .\inseego.ps1 -Action Status
```

## 修改界面和生成预览

界面源码位于 `src/demo.py`，设备端使用 Python 标准库。电脑端使用 Pillow 生成字库和五页示例预览。

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
.\.venv\Scripts\python.exe .\tools\fetch_font.py
.\inseego.ps1 -Action Build
```

- 字库：`assets/fonts.json.gz`。
- 额外字符：`assets/extra_chars.txt`。
- 预览：`artifacts/previews/`。
- 实机截图：`artifacts/captures/`。
- 界面备份：`backups/`。

构建使用 Noto Sans SC，并校验固定版本字体的 SHA-256。字体和字库遵循 [SIL Open Font License 1.1](assets/FONT_LICENSE.txt)，来源见 [第三方资源说明](THIRD_PARTY_NOTICES.md)。也可指定本机字体：

```powershell
.\.venv\Scripts\python.exe .\tools\build_assets.py --font 'C:\path\to\font.ttf'
```

## 项目结构

```text
Inseego_UI/
├─ README.md                  项目和部署说明
├─ inseego.ps1                统一操作入口
├─ src/demo.py                界面程序
├─ assets/                    字库和额外字符
├─ scripts/Device.ps1         ADB、校验和状态检查
├─ deploy/                    单用途部署脚本
│  └─ device/                 systemd 服务和恢复脚本
├─ tools/                     字库构建、预览、截图转换
├─ diagnostics/               设备诊断脚本
├─ docs/                      技术记录和截图
├─ artifacts/                 生成的预览和截图
└─ backups/                   界面备份
```

## 技术记录

- [屏幕、触摸和数据接口](docs/ARCHITECTURE.md)
- [手动控制与排障](docs/TROUBLESHOOTING.md)
- [Clash 检查结果](docs/SECURITY.md)
- [项目整理记录](docs/PROJECT_STATUS.md)
- [旧脚本对应关系](docs/MIGRATION.md)
