# 大金空气检测仪二代 · ESPHome + 树色 SS006

用一台 **BRY88AB151K** 同时向 Home Assistant 和米家提供读数。Wi-Fi 负责 ESPHome 原生 API、网页调参和 OTA，蓝牙通过 MiBeacon V5 广播树色 SS006 的属性。

> [!WARNING]
> **已知问题仍未解决。** 米家「空气检测仪」设备详情页顶部可能持续显示全 0，即使蓝牙网关已连接、温度历史曲线有数据、小爱能回答 CO₂ 读数。请勿据此判断空气质量。依赖米家实时显示的用户，建议先保留原有 3 Pro 固件。
>
> 仓库当前构建 **v19.2-r1 实验版**。本地 r2、r3 仅用于诊断，均未解决该问题，未在本仓库发布。

[本地构建](#本地构建) · [网页升级](#网页升级) · [米家读数全为零](#米家读数全为零) · [协议与测试](TESTING.md)

## 适用范围

| 项目 | 要求 |
| --- | --- |
| 硬件 | 大金 BRY88AB151K，经典 ESP32-WROOM-32，4 MB Flash，无甲醛模块 |
| 已验证的起点 | casatift 的 v19.2 双模固件，设备网页已有 OTA Update |
| 工具链 | ESPHome 2026.11.0，ESP-IDF 5.5.6 |
| 米家 | 官方 App，建议同一家庭内有在线的米家蓝牙网关 |

本项目只生成应用镜像。若设备仍运行原厂系统、没有 ESPHome OTA 页，或型号与分区不明确，请勿套用下方升级步骤。请先阅读[许可](LICENSE)和[上游声明](NOTICE.md)。

## 传感器与广播属性

| 传感器 | ESPHome / Home Assistant | SS006 广播内容（不保证米家界面显示） |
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
4. 需要回退且网页仍可用时，使用相同入口上传先前保存的 v19.2 应用镜像。如果已进入 ESPHome 安全模式，可尝试主页或 `/recovery`。已在一台设备上通过正常网页从本地 SS006 r3 回退到 3 Pro v19.2 英文版。未单独验证 r1 直接回退、断电或安全模式恢复。过早启动失败可能导致无线恢复不可用。

## 米家读数全为零

**复现位置**为米家打开「空气检测仪」后的设备详情页。实测温度、湿度、CO₂ 和 TVOC 同时显示 0，ESPHome 网页的读数仍在更新。下方温度曲线曾与本机一致，小爱曾报出约 570 ppm 的 CO₂。历史点、语音查询和顶部实时值需要分别核对。无甲醛模块的机器不能测量甲醛。

缩短广播间隔、重进详情页和手机蓝牙直连均未解决。两次直连中，蓝牙栈接受了全部 24 个属性通知分片，仍无法确认插件是否接收并解析。顶部读数的来源与根因尚未确定。详见[单机诊断记录](TESTING.md#设备详情页顶部全零)。

如果需要恢复 3 Pro，请按[网页升级](#网页升级)第 4 步回退。回退后 ESPHome 网页仍可查看空气传感器，米家端恢复 3 Pro 温湿度计身份。SS006 与 3 Pro 的绑定记录分开保存，先检查原来的 3 Pro 卡片，避免误清绑定。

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
