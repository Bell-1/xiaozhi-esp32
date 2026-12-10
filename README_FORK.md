# maoqiu 分支使用说明

本分支是在 [xiaozhi-esp32](https://github.com/78/xiaozhi-esp32) 基础上做的本地定制，主要包含：

- 车载助手风格表情（NOMI 风格：纯黑底 + 白色胶囊眼睛 + 彩色小道具）
- 聆听状态 30 秒无活动自动休眠的看门狗修复
- 自定义唤醒词、本地 OTA / 语音服务联调
- 本地提示音去水印替换

## 一、敏感信息原则

以下内容**不要提交到仓库**，只保存在本机：

| 内容 | 存放位置 | 说明 |
|---|---|---|
| OTA / WebSocket 服务地址 | 本地 `sdkconfig`（已被 git 忽略） | 含内网 IP，换网会变 |
| Wi-Fi 账号密码 | 设备运行时配网写入 NVS | 不进代码、不进仓库 |
| 大模型 / TTS / ASR 的 API Key | 服务端配置（`config.yaml` 或 `.env`） | 只放服务端，固件不需要 |
| GitHub / 云平台 Token | 环境变量或本机凭据管理器 | 不要写进脚本 |

提交前可自查：

```bash
git grep -nEi "api[_-]?key|secret|token|password|sk-[A-Za-z0-9]{16,}" -- ':!*.ogg' ':!*.gif'
git grep -nE "192\.168\.|10\.[0-9]+\.[0-9]+\.|127\.0\.0\.1"
```

## 二、固件配置（本地）

本工程不使用 `.env`，配置统一走 ESP-IDF 的 `sdkconfig`（本地文件，不提交）。修改方式：

```bash
idf.py menuconfig
```

或用文本编辑 `sdkconfig`，重点配置项：

| 配置项 | 含义 | 示例 |
|---|---|---|
| `CONFIG_OTA_URL` | OTA 服务地址 | `http://<PC_IP>:8002/xiaozhi/ota/` |
| 服务端 `server.websocket` | 语音 WebSocket 地址 | `ws://<PC_IP>:8000/xiaozhi/v1/` |
| `CONFIG_CUSTOM_WAKE_WORD` | 自定义唤醒词（拼音） | `mao qiu` |
| `CONFIG_CUSTOM_WAKE_WORD_THRESHOLD` | 唤醒阈值 | `20` |
| `CONFIG_LCD_ST7789_240X240` | 240×240 屏幕 | `y` |
| `CONFIG_LCD_IMMERSIVE_UI` | 沉浸式界面 | `y` |

> 注意：`sdkconfig`、`build/`、`releases/`、`managed_components/` 等均为本地或生成文件，不要提交。

## 三、服务端配置（另一个仓库）

语音服务地址和第三方 API Key 在服务端配置，例如 `xiaozhi-esp32-server` 的 `config.yaml` 或环境变量：

```yaml
server:
  websocket: ws://<PC_IP>:8000/xiaozhi/v1/
  ota: http://<PC_IP>:8002/xiaozhi/ota/

# 通过环境变量注入，不要把真实 Key 写进仓库
llm:
  api_key: ${LLM_API_KEY}
tts:
  api_key: ${TTS_API_KEY}
```

固件只保存服务端地址，不保存任何第三方 Key。

## 四、编译与烧录

```bash
# 每个新终端先执行
. ~/esp/esp-idf/export.sh

# 编译（不要使用 scripts/build.py，它会重置本地 sdkconfig）
python3 ~/esp/esp-idf/tools/idf.py build

# 全量烧录（含表情/音频资源）
python3 ~/esp/esp-idf/tools/idf.py -p /dev/cu.usbserial-XXXX flash
```

修改了 `main/assets/` 下的音频或表情后，需要重新打包资源：

```bash
rm -f build/generated_assets.bin
python3 ~/esp/esp-idf/tools/idf.py build
```

## 五、表情资源

- 车载助手表情：`main/emoji/car/`
- 生成脚本：`scripts/emoji/generate_car_assistant_emojis.py`
- 预览：

```bash
python3 -m venv /tmp/emoji_venv
/tmp/emoji_venv/bin/pip install pillow
/tmp/emoji_venv/bin/python scripts/emoji/generate_car_assistant_emojis.py --preview
```

切换表情包：修改 `main/CMakeLists.txt` 中的 `DEFAULT_EMOJI_COLLECTION`。

## 六、版本号

固件版本在 `CMakeLists.txt` 的 `PROJECT_VER`。每次修改固件代码或资源后请递增，便于 OTA 判断新旧版本。
