# 项目整理记录

## 2026-12-07：建立 Inseego_UI

- 创建项目目录 `D:\inseego\Inseego_UI`，初始化 main 分支 Git 仓库。
- 整理界面源码、字库、systemd 服务、恢复脚本、诊断工具和实机截图。
- 将部署脚本统一到 `inseego.ps1`，提供临时运行、常驻部署、启动、停止、原厂恢复、状态、构建、截图和备份操作。
- 加入 ADB 路径发现、多设备选择、远端退出码读取、文件 SHA-256 校验和服务就绪检查。
- 编写项目说明、架构文档、排障文档、脚本对应关系和 Clash 检查记录。

## 已完成的本地检查

- 8 个 Python 文件通过 AST 语法解析。
- PowerShell 脚本通过 Parser 解析。
- 字库构建成功，五页示例预览生成成功。
- Help 入口可用。
- 远端退出码封装通过本机 Bash 的成功／失败返回模拟检查。
- Markdown 本地链接和图片引用检查通过。

## 2026-12-06：实机检查结果

| 项目 | 结果 |
| --- | --- |
| ADB 权限 | uid=0 |
| 系统 | QTI Linux、ARMv7、Linux 5.4.161 |
| 屏幕 | 补充 NVTL 0x9999 刷新调用后，用户确认界面可见 |
| 触摸 | 启动界面时开启触摸面板 |
| Wi-Fi 开关 | 开启和关闭均读回目标状态 |
| 节点选择 | 选择接口成功响应，当前选择保持一致 |
| 延迟流程 | 返回超时结果并显示相应状态 |
| 常驻服务 | active/running、enabled、RuntimeMaxUSec=infinity |
| 原厂切换 | 点击“退出”后，原厂服务进入 active |
| 再次启动 | 自定义界面恢复，LCD 和触摸开启 |
| 开机配置 | 自定义服务加入 online.target 和 lab-test-mode.target |

## 相关目录

- `D:\inseego\screen-demo`：早期部署脚本与调试材料。
- `D:\inseego\M3200-OpenUI`：Web 管理面板仓库。
- `D:\inseego\zerotier-trial`：ZeroTier 试验文件。
