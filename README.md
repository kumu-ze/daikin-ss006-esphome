# 大金空气检测仪二代 · ESPHome + 树色 SS006

用一台 **BRY88AB151K** 同时向 Home Assistant 和米家提供读数。Wi-Fi 负责 ESPHome 原生 API、网页调参和 OTA，蓝牙通过 MiBeacon V5 广播树色 SS006 的属性。

> **实验版 v19.2-r1** · 已在一台无甲醛模块的设备上验证网页 OTA、传感器、蓝牙发现及绑定。已捕获绑定后的加密广播。米家显示网关已连接，温度曲线已有与本机一致的数据点，但设备概览仍曾显示全 0。各项持续同步与长期运行仍待验证。

[本地构建](#本地构建) · [网页升级](#网页升级) · [米家读数全为零](#米家读数全为零) · [协议与测试](TESTING.md)

## 适用范围

| 项目 | 要求 |
| --- | --- |
| 硬件 | 大金 BRY88AB151K，经典 ESP32-WROOM-32，4 MB Flash，无甲醛模块 |
| 已验证的起点 | casatift 的 v19.2 双模固件，设备网页已有 OTA Update |
| 工具链 | ESPHome 2026.11.0，ESP-IDF 5.5.6 |
| 米家 | 官方 App，建议同一家庭内有在线的米家蓝牙网关 |

本项目只生成应用镜像。若设备仍运行原厂系统、没有 ESPHome OTA 页，或型号与分区不明确，请勿套用下方升级步骤。请先阅读[许可](LICENSE)和[上游声明](NOTICE.md)。

## 两边能看到什么

| 传感器 | ESPHome / Home Assistant | 米家 SS006 |
| --- | --- | --- |
| HDC1080 | 温度、相对湿度 | 补偿后的温度、湿度 |
| PM2005 / PM2105 | PM2.5 浓度，自动识别模块 | 用最新一笔浓度折算的单项指数 |
| CM1106 | CO₂，ppm | CO₂，最高 8000 ppm |
| SGP30 | TVOC，保留原版倍率与上限 | 估算 mg/m³，限制在 0–2，步长 0.01 |
| 无甲醛模块 | 无读数 | 省略该项，卡片显示 0 也不代表实测为零 |

保留 PM2.5 采样间隔、温湿度补偿、TVOC 倍率与上限、LED 开关与阈值。SGP30 每秒采样，15 秒发布一次。PM2.5 折算沿用参考工程的 HJ 633-2012 分段，仅作趋势参考，未计算 24 小时均值或综合 AQI。

## 本地构建

仓库只提供移植代码和构建工具。脚本从 GitHub 拉取两个固定提交，在临时目录生成工程，调用 ESPHome 编译并校验产物。不会连接设备，也不会自动上传。

安装 Git 和 Python 3.13，在终端进入仓库目录。Windows 建议使用较短的英文路径。

**Windows PowerShell**

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe build.py
```

**Linux / macOS**（未实测）

```sh
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements.txt
.venv/bin/python build.py
```

如只需生成工程供审阅，可运行 `python build.py --prepare`。再次构建前请先移走已有的 `out` 目录。

| 本地输出 | 用途 |
| --- | --- |
| `out/daikin-air-ss006-v19.2-r1.ota.bin` | 唯一用于本文网页升级的文件 |
| `out/SHA256SUMS.txt` | 本次构建的文件摘要 |
| `out/esphome/` | 生成的完整 ESPHome 工程 |

脚本检查应用头、芯片、项目、SDK 版本、段长度、校验和、内嵌 SHA-256 和 **1,572,864 字节** 硬上限。构建时间会影响镜像摘要。不要依据 ESPHome 默认分区大小推断原厂槽位容量。

## 网页升级

1. 保存当前滑条数值，预先下载[上游 v19.2 回退镜像](https://github.com/casatift/daikin-air-sensor/raw/refs/tags/v19.2/firmware/ota/daikin-air-t3pro-v19.2-en.ota.bin)。其 SHA-256 为 `a18d9c3e5592c8c6f7c59f19c4b30e7fd93b08d515cffb3c4a7b4e0093a71214`。
2. 在可信局域网打开设备网页，核对型号，在 **OTA Update** 选择本地生成的 `.ota.bin`。保持供电，上传一次并等待重启。不要上传整机包、启动程序或分区表。
3. 先复查设备网页与传感器。PM2.5 首次预热时可能显示 NA。配网丢失时尝试连接 `DAIKIN Fallback Hotspot` 并打开热点网关地址。网页沿用无密码配置，请勿暴露到公网。
4. 需要回退且网页仍可用时，使用相同入口上传先前保存的 v19.2 应用镜像。如果已进入 ESPHome 安全模式，可尝试主页或 `/recovery`。本项目尚未实测回刷和安全模式恢复，过早启动失败可能导致无线恢复不可用。

## 米家读数全为零

如果历史曲线已有读数而概览仍为零，请分别记录曲线的最近时间和概览值。单个历史点只能证明该项有记录，不能证明所有实时属性都已更新。不要把概览中的 0 或“优”当成空气质量判断。

米家 App 里添加「树色空气检测仪（BLE）」或「SS006」。首次绑定后先执行下列检查，避免反复删除设备。

1. 对照 ESPHome 网页。若温湿度和 CO₂ 正常而米家全为零，优先排查蓝牙和网关链路。
2. 退出设备详情页，关闭手机蓝牙，保持网络和网关在线，等 5–10 分钟再查看。手机直连会暂停该设备的广播。网关显示已连接并不能证明五项属性均已入库。
3. 查看网页日志，正常绑定应有 `bound=1`。无直连时 `conn=0`，计数 `next_fcnt` 应逐渐增大。TVOC 单独为零可能与预热或量化有关。
4. 如果仍全为零，请在 Issues 附上网关型号、等待时间和脱敏后的状态。不要贴设备地址、密钥、账号或原始日志。**Mi Home Re-pair** 会清除设备端 SS006 绑定，仅在确需重新配对时使用。

## 来源与使用边界

- [casatift/daikin-air-sensor · v19.2](https://github.com/casatift/daikin-air-sensor/tree/443df031c42ce3deb226ad5156934b1d4fc0f548/miot-t3pro/esphome) 提供 ESPHome 底座、传感器、GATT 和认证实现。
- [Van64-A/airm_daikin_ss006](https://github.com/Van64-A/airm_daikin_ss006/tree/95a7ded2c6e43e53f1cd26a15b699b51925ca1b1) 提供 SS006 属性、换算和广播时序参考。
- [miot-ble-sdk](https://github.com/haohaozi328-arch/miot-ble-sdk) 提供底层协议研究。

保留上游非商业许可与声明。各上游工程的权利归原作者所有，本仓库不另行授予其再分发权。仅限本人拥有或获准控制的设备与账号开展非商业互操作研究。项目与大金、小米和树色均无官方关联。
