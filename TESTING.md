# 验证记录与协议说明

## 单机实测

测试机为无甲醛模块的 BRY88AB151K。由上游 v19.2 通过网页 OTA 升级，保留原厂启动程序和分区表。实测镜像 1,250,784 字节，距 1.5 MiB 上限余 322,080 字节。

| 检查 | 观察结果 |
| --- | --- |
| 重启与配网 | 自动回到原局域网，网页和 ESPHome API 可访问 |
| 配置 | 9 个滑条和 LED 开关状态保留 |
| 传感器 | 五项有读数，PM2.5 通过 5 分钟周期复测 |
| RAM | 同工具链底座 75,148 B，移植后 75,188 B 静态 DRAM |
| 堆 | 绑定前网页和 API 测试期间，内部堆最低记录 62,432 B。该值不代表长期下限 |
| BLE | 发现 SS006，绑定成功，观察到 17 和 19 字节的加密帧，计数递增 |
| 米家界面 | 温度历史点与本机读数一致，概览仍曾全零。尚未验证全部属性持续更新 |
| 回退 | 网页上传入口响应正常。未做回刷、断电和安全模式恢复测试 |

## 协议

复用 ESPHome 的 Bluedroid，最多 1 个 BLE 连接。FE95 服务保留底座认证流程，替换为 PID 0x6651。普通数据按 MiBeacon Min Gap 轮换，变化后 120 秒内 FC 高字节为 0x5B。TVOC 首次有效、变化达到 0.05 mg/m³ 或距上次触发 10 分钟时可启动 5 轮连发，每轮 180 帧，间隔约 400 ms，轮间 45 秒。期间穿插普通读数。

| SIID.PIID | EID | 类型 | 属性 |
| --- | --- | --- | --- |
| 3.1001 | 0x4C01 | float | 温度 |
| 3.1008 | 0x4C08 | float | 湿度 |
| 3.1028 | 0x4C1C | uint16 | AQI |
| 3.1029 | 0x4C1D | uint16 | CO₂ |
| 3.1030 | 0x4C1E | 省略 | 甲醛 |
| 3.1031 | 0x4C1F | float | TVOC |

SS006 绑定使用独立 NVS 命名空间，每次在使用前提交 256 个计数的上限。重启后跳过上次预留段。检测到上限异常或提交失败时停止产生新加密帧。不要恢复旧 NVS 快照。

## 重跑主机测试

在 Windows PowerShell 运行 README 的构建步骤或先执行 `python build.py --prepare`，然后在同一个 Python 环境运行以下命令。

```powershell
python -m pip install ziglang==0.14.1 cryptography
$i = "out/esphome/components/miot_ss006"
python -m ziglang cc -shared -I "$i" test.cpp "$i/air_convert.c" "$i/miot_beacon.c" "$i/miot_crypto.c" "$i/miot_spec.c" "$i/miot_ag2.c" -o test.dll -lc
if ($LASTEXITCODE -ne 0) { throw "Host build failed" }
python test.py
```

构建脚本运行参考工程 31 项换算检查。主机测试另行验证 C/C++ 代码，覆盖缺测处理、窗口边界、计时回绕、连发、计数区间、60 组 AES-CCM 帧及 GATT 分片。测试密钥是固定的合成数据。AES-CCM 由 Python cryptography 提供，真实 ESP32 mbedTLS 后端、云端解密、NVS 断电恢复仍需实机验证。

## 待排查的兼容性差异

上游无甲醛示例在广播轮换时跳过甲醛，但 GATT 表和登录后的属性推送仍保留第六项占位。本版在广播、GATT 读取和推送中都省略甲醛，查询该项返回不支持。尚无证据表明米家概览会因缺项而拒绝整批数据。排查时请区分手机蓝牙直连与网关读取，避免把占位值当作甲醛实测值。
