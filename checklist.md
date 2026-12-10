# 小智固件 · 编译烧录清单

## 0. 环境（每开一个新终端都要执行一次）

```bash
. ~/esp/esp-idf/export.sh
python3 --version    # 3.12+
```

## 1. 本项目当前固定参数（改之前先看这张表）

| 项目 | 当前值 | 在哪里 |
|---|---|---|
| 板卡 | `bread-compact-wifi-s3cam`（S3 面包板 + LCD + Camera） | 编译时选，不要重跑 build.py |
| 芯片 | ESP32-S3，8MB PSRAM，16MB Flash | sdkconfig |
| 屏幕 | ST7789 240×240 | 板卡 config.json |
| 唤醒词 | 毛球（拼音 `mao qiu`，阈值 20） | sdkconfig |
| 界面 | 沉浸式 + otto-gif 表情 | sdkconfig |
| OTA 地址 | `http://<你的电脑IP>:8002/xiaozhi/ota/` | sdkconfig（本地私有，不要提交） |
| 语音服务 WS | `ws://<你的电脑IP>:8000/xiaozhi/v1/` | **服务端数据库**，不在固件里 |
| 电脑 IP | 局域网地址（如 `192.168.x.x`，换网会变） | 路由器/系统设置，不要写进仓库 |
| 串口 | `/dev/cu.usbserial-110`（每次插拔可能变） | `ls /dev/cu.*` 确认 |

## 2. 三条铁律（踩过的坑）

1. **不要运行 `scripts/build.py`**。它会重建 `sdkconfig`，把唤醒词、OTA 地址、沉浸式界面全部重置回默认，之前就因此丢过一次配置。
2. **改配置用 `idf.py menuconfig` 或直接编辑 `sdkconfig`**，改完只执行 `build`，不要走 build.py。
3. **Python 解释器要统一**。要么统一用 `python3 ~/esp/esp-idf/tools/idf.py`，要么统一用 `idf.py`，混用会报 “configured with …/python3 but active …/python”。已配置好的工程直接用下面第 3 节的命令即可。

## 3. 编译

```bash
cd /Users/bell/code/xiaozhi-esp32
python3 ~/esp/esp-idf/tools/idf.py build
```

- 只改了代码/配置：直接 build
- 改了芯片 target、分区表、PSRAM 这类底层配置，才需要先 `fullclean`：
  ```bash
  python3 ~/esp/esp-idf/tools/idf.py fullclean   # 只清 build/，不动 sdkconfig
  python3 ~/esp/esp-idf/tools/idf.py build
  ```

## 4. 烧录 + 看日志

```bash
# ① 先确认串口（插在标 UART/COM 的口上）
ls /dev/cu.* | grep -v -E "Bluetooth|debug-console|EMBERTON"

# ② 烧录并看日志（把 110 换成上一步看到的编号）
python3 ~/esp/esp-idf/tools/idf.py -p /dev/cu.usbserial-110 flash monitor

# ③ 退出日志：Ctrl + ]
```

开机日志正常的样子（关键几行）：

```
wifi:connected with <你的WiFi>
Ota: Current is the latest version
AfeAudioEngine: Model 0: mn7_cn
CustomWakeWord: Command: mao qiu
StateMachine: State: activating -> idle
```

## 5. 常见报错对照

| 现象 | 原因 | 处理 |
|---|---|---|
| `Could not open /dev/cu.usbserial-XXX` | 串口号变了 | 重新 `ls /dev/cu.*`，改端口 |
| `port is busy / Resource temporarily unavailable` | 别的进程占着串口（常见是上次的 monitor 没退出） | `lsof /dev/cu.usbserial-110` 找到 PID，`kill <PID>` 后重烧 |
| `python interpreter mismatch` | python3 / python 混用 | 统一用第 3 节命令 |
| 一个 `/dev/cu.usbserial-*` 都没有 | 线只能充电 / 驱动没装 / 插错口 | 换数据线，装 CH340 或 CP210x 驱动，插 UART 口 |
| 唤醒没反应 | “毛球”两音节偏短 | 把 `CONFIG_CUSTOM_WAKE_WORD_THRESHOLD` 调大（20→30）或换三字唤醒词 |
| 提示连不上服务器 | OTA 地址不对、电脑 IP 变了、服务没起、代理拦截 | 查 `CONFIG_OTA_URL`、`ipconfig getifaddr en0`、8002/8000 是否在跑 |
| 语音回答慢/卡 | 服务进程继承了 HTTP 代理 | 重启服务时 `unset HTTP_PROXY HTTPS_PROXY http_proxy https_proxy` 并设置 `NO_PROXY` |

## 6. 要改东西时去哪改

| 想改什么 | 改哪里 | 改完做什么 |
|---|---|---|
| 唤醒词 / 灵敏度 / 沉浸界面 | `sdkconfig`（或 `idf.py menuconfig`） | 直接 build |
| 屏幕型号、板卡参数 | `main/boards/bread-compact-wifi-s3cam/config.json` | 直接 build |
| 麦克风/喇叭/屏幕引脚 | `main/boards/bread-compact-wifi-s3cam/config.h` | 直接 build |
| 表情动画 | `main/assets/` 里的 GIF 集合（情绪名=文件名） | 直接 build |
| 待机时长（30 秒） | `main/application.cc` 的 `ResetIdleTimer()` | 直接 build |
| 业务逻辑（对话/状态） | `main/application.cc` | 直接 build |
| 服务器地址/智能体/TTS | **服务端**（智控台 8001 / 参数管理） | 重启设备即可，不用重烧 |

## 7. 恢复出厂（连不上又查不出原因时）

```bash
python3 ~/esp/esp-idf/tools/idf.py -p /dev/cu.usbserial-110 erase-flash
python3 ~/esp/esp-idf/tools/idf.py -p /dev/cu.usbserial-110 flash
```

擦除会清掉 Wi-Fi 记录，需要重新配网：连热点 `Xiaozhi-xxxx` → 浏览器打开 `192.168.4.1`。
注意：擦除**不会**改变编译进固件的配置（唤醒词、OTA 地址）。
