# 架构与硬件接入

## 运行关系

```mermaid
flowchart TD
    BOOT[online.target / lab-test-mode.target] --> S[inseego-screen.service]
    S --> PY[Python 自定义界面]
    PY --> FB[/dev/fb0: RGB666]
    PY --> PRESENT[NVTL ioctl 0x9999: 提交矩形刷新]
    PY --> TOUCH[/dev/input/event2]
    PY --> POWER[LCD on + touch on]
    PY --> STOCK[本机原厂状态 API / wifi_cli / battery sysfs]
    PY --> MIHOMO[127.0.0.1:9090 Mihomo API]
    S --> EXIT[退出或失败]
    EXIT --> FALLBACK[fallback.sh]
    FALLBACK --> ORIGINAL[devui.service 原厂界面]
```

自定义程序启动后停止 `devui.service`，保留其余原厂后台。原厂 UI 使用 Qt 5.5.1、QtQuick 1.1；自定义程序不加载 Qt。

## 文件映射

| 项目文件 | 设备路径 |
| --- | --- |
| `src/demo.py` | `/data/inseego-screen-demo/demo.py` |
| `assets/fonts.json.gz` | `/data/inseego-screen-demo/fonts.json.gz` |
| `deploy/device/fallback.sh` | `/data/inseego-screen-demo/fallback.sh` |
| `deploy/device/restore.sh` | `/data/inseego-screen-demo/restore.sh` |
| `diagnostics/capture.py` | `/data/inseego-screen-demo/capture.py` |
| `deploy/device/inseego-screen.service` | `/etc/systemd/system/inseego-screen.service` |

设备路径沿用历史部署，不因电脑上的项目改名而迁移。

## LCD

- 320×240；驱动报告 18 bpp，实际 stride 为 960 字节。
- 每像素 3 字节，数值按大端存储 18 位 RGB666：`(R>>2)<<12 | (G>>2)<<6 | B>>2`。
- `mmap` 写入后调用 `ioctl(fd, 0x9999, pack('4I', x, y, width, height))` 才会刷新物理屏幕。
- 该调用通过追踪原厂 Qt linuxfb 插件并检查 `mifi_display_png` 得到，已实机验证驱动返回成功、用户确认可见。
- 原厂界面退出会关闭屏幕，需写 `1` 到 `/sys/devices/platform/1b22000.lcd/on`。

早期 Demo 只有缓冲区内容，物理屏幕仍是原厂画面；这是已定位并修复的问题。不要只以 framebuffer 截图作为上屏证据。

## 触摸

- `/dev/input/event2`，`cyttsp5_mt`，本机 ABS_X=0..319、ABS_Y=0..239。
- 使用 ARM32 `input_event`，格式 `llHHi`、16 字节。
- 处理 ABS_X/Y、BTN_TOUCH 按下／释放；启动时读取现有坐标。
- 原厂退出会单独关闭触摸：`/sys/bus/i2c/devices/3-0024/on`。
- 需写 `1`，读回应包含 `nvtl_on is ENABLED`。

这些路径、像素格式和触摸坐标都是本机约定，不是所有 Linux framebuffer 的通用设置。

## 数据与控制

| 功能 | 来源／接口 |
| --- | --- |
| 时钟 | 设备系统时间，界面按 UTC+8 展示 |
| 电量、充电 | `/sys/class/power_supply/battery/` |
| 蜂窝制式、信号、Wi-Fi 状态 | `http://127.0.0.1/srv/status` |
| 设备列表 | `http://127.0.0.1/apps_home/devicesrefresh/`，过滤 Wi-Fi 类型 |
| Wi-Fi 开关 | `/opt/nvtl/bin/wifi_cli get_enable / set_enable / get_ap_enable / set_ap_enable` |
| Clash 启停 | `systemctl start/stop/restart clash.service` |
| Clash 模式 | `PATCH /configs` |
| 节点和选择 | `GET /proxies`、`PUT /proxies/{group}` |
| 节点延迟 | `GET /proxies/{node}/delay?url=固定小页面&timeout=4000` |

后台定期刷新数据，控制动作通过线程执行。Wi-Fi 修改后读回状态；对已处于目标状态的重复操作不再次写入。

## 模式和恢复

| 情况 | 程序退出条件 | 原厂恢复 |
| --- | --- | --- |
| 临时 | 600 秒／退出按钮／停止服务 | Python finally + systemd stop hook + 独立定时器 |
| 常驻 | 退出按钮／停止服务／异常 | systemd ExecStopPost 运行 fallback.sh |
| 整机关机 | 系统停止服务 | fallback.sh 检测 `stopping`，不启动原厂 UI |

常驻异常会由 systemd 重试；重试达到限制后会留下原厂回退路径。屏幕“退出”为正常退出，不触发失败重试。

## 字库

主机 Pillow 将 Noto Sans SC 字符栅格化成 gzip JSON。字体固定版本和哈希记录在 assets/font-source.json，许可证见 assets/FONT_LICENSE.txt。设备只解压、读取灰度字形并绘制。构建程序生成的五页 PNG 使用示例 Wi-Fi 设备和节点延迟，用于观察布局。
