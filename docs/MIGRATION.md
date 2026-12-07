# 从 screen-demo 迁移到 Inseego_UI

项目由 `D:\inseego\screen-demo` 整理而来，后续开发使用 `D:\inseego\Inseego_UI`。

## 文件和命令对应

| 旧文件／方式 | 新项目位置／统一动作 |
| --- | --- |
| `demo.py` | `src/demo.py`，设备上仍叫 demo.py |
| `fonts.json.gz`、`extra_chars.txt` | `assets/` |
| `build_fonts.py` | `tools/build_assets.py`，`Build` |
| `start.ps1`、run-demo.sh 的临时启动用途 | `deploy/start.ps1`，`StartTemp` |
| `enable-persistent.ps1` | `deploy/enable-persistent.ps1`，`EnablePersistent` |
| 手动启动已装服务 | `deploy/start-installed.ps1`，`Start` |
| `stop.ps1` | `deploy/stop.ps1`，`Stop` |
| `restore-stock.ps1` | `deploy/restore-stock.ps1`，`RestoreStock` |
| 手工 systemctl 状态检查 | `deploy/status.ps1`，`Status` |
| 手工读取 framebuffer | `deploy/capture.ps1`，`Capture` |
| 手工打包备份 | `deploy/backup.ps1`，`Backup` |
| `inseego-screen.service`、fallback.sh、restore.sh | `deploy/device/` |
| capture.py、tap.py、check_*.py | `diagnostics/` |
| Clash 检查结论 | `docs/SECURITY.md` 及 `docs/reference/` 原始记录 |

包装脚本只转发参数到 `inseego.ps1`，行为一致：

```powershell
.\deploy\enable-persistent.ps1 -Serial '实际序列号'
# 等价于：
.\inseego.ps1 -Action EnablePersistent -Serial '实际序列号'
```

## 新脚本相对历史脚本的整理

- 去掉仅适用于当前 Windows 用户的硬编码 ADB 路径，仍允许显式传入。
- 使用 shell 标记读取远端退出码。
- 对上传文件读回 SHA-256，对常驻模式检查 enabled 和无运行时限。
- 检查原厂绘屏程序、LCD 和触摸的就绪状态。
- 明确区分临时启动、启动已装服务、常驻安装、本次恢复和永久恢复。
- 为构建、预览、截图及备份设置独立输出目录。

## 历史材料位置

旧 `.host-libs`、反汇编工具、原厂程序二进制、Web 代码快照、RGB 抓图和源码备份保存在 `screen-demo`。M3200-OpenUI 和 ZeroTier 试验分别保存在各自目录。
