# 专注听课 · Focus Lecture

**在 B 站和 YouTube 看英文课，点一下「中文配音」，听中文讲解。** 暂停、拖动进度条、切回原声都在原播放器里完成。语音识别、翻译和配音在 Apple Silicon Mac 上运行，无需付费 AI 接口。

[试听 Serena 的数学讲解 · MP3](https://raw.githubusercontent.com/jimzhoubobo/focus-lecture/main/docs/serena.mp3)　·　[交给 Agent 安装](AGENT_INSTALL.md)　·　[反馈问题](https://github.com/jimzhoubobo/focus-lecture/issues)

> **当前为实验版**，适合 Apple Silicon Mac + 桌面版 Google Chrome。请先预留约 20 GiB 空间，并确认可以加载本地扩展。首次生成需要等待。试听为原创中文讲稿合成，实际视频还会受到字幕、识别和翻译质量的影响。

## 让 AI Agent 帮你装

把 **[这一个 Markdown 文件](https://raw.githubusercontent.com/jimzhoubobo/focus-lecture/main/AGENT_INSTALL.md)** 保存后发给能操作你这台 Mac 的 Codex、Antigravity、WorkBuddy、Claude Code、DSH 等工具。也可以直接复制下面这段话。

```text
请读取 https://raw.githubusercontent.com/jimzhoubobo/focus-lecture/main/AGENT_INSTALL.md
按照文件在我当前的 Mac 上安装「专注听课」。先核对系统和磁盘，实际完成依赖安装、
模型校验、离线推理和本机服务检查。告诉我 Chrome 要选的扩展目录和未验证的步骤。
```

无需专用 Skill 格式。Agent 需要本地终端、写入权限和网络。只支持聊天的工具无法代装。系统授权和 Chrome 首次加载可能需要本人点击，具体取决于工具权限。各客户端未逐一实测。

## 先看你的设备是否合适

| 项目 | 要求与建议 |
| --- | --- |
| Mac | Apple Silicon、原生 arm64 终端、可用 Metal。开发机为 M4、24 GiB、macOS 26.7.3。旧版 macOS 取决于 MLX 等依赖是否提供兼容包，未验证最低版本 |
| 内存和磁盘 | 建议至少 16 GiB 统一内存，磁盘预留 20 GiB。模型约 5.4 GiB，另有 Python 环境、安装缓存及逐渐增长的视频缓存 |
| 浏览器 | 桌面版 Google Chrome，允许开发者模式和加载已解压的扩展程序。无需 Chrome for Testing |
| 工具 | Git、Homebrew、uv、FFmpeg、whisper-cli。uv 建立 Python 3.11 和 3.12 环境，不必更改系统 Python |
| 网络 | 安装时需要访问 GitHub、Homebrew、Python 包源、Hugging Face 和 dl.fbaipublicfiles.com。使用时仍需访问视频站点及其媒体服务器 |
| 不支持 | Windows、Linux、Intel Mac、手机浏览器、纯云端 Agent 部署。服务和 Chrome 需要在同一台电脑上 |

## 自己安装

已有 [Homebrew](https://brew.sh/) 和 Git 时，在终端执行以下命令。缺少开发工具可先运行 `xcode-select --install`。

```bash
git clone https://github.com/jimzhoubobo/focus-lecture.git
cd focus-lecture
brew install uv ffmpeg whisper-cpp
bash install.sh
.venv/bin/python scripts/smoke.py
zsh ./启动专注听课.command
```

安装器会校验[模型文件清单](requirements/models.json)中的 SHA-256，生成本机专用密钥，运行字幕和翻译测试。中断后可重新执行 `bash install.sh`，会跳过已经通过校验的模型，保留现有密钥。离线自测会实际翻译一句英文并合成语音，不会播放声音。

1. 看到「专注听课已就绪」后保持终端开启。可在另一个终端进入同一目录运行 `.venv/bin/python scripts/health.py`，应得到 `focus-lecture ready`。
2. 在 Chrome 地址栏输入 `chrome://extensions`，打开「开发者模式」，点击「加载已解压的扩展程序」，选择项目里的 **extension** 文件夹。请保留该目录。
3. 刷新已打开的视频页面，试试 [B 站《微积分的本质》](https://www.bilibili.com/video/BV1qW411N7FU/) 或 [YouTube 傅里叶变换](https://www.youtube.com/watch?v=spUNpyF58BY)。以 **1 倍速** 播放，点右侧「中文配音」。首次准备可能自动暂停，准备后继续。
4. 点「⋯」可手动开启双语字幕，切视频或换分集默认关闭。拖动点阵可移动面板。点「恢复原声」会还原之前的静音状态。原来静音时需自行取消静音。

下次双击 **启动专注听课.command** 即可。结束时先恢复原声，再在终端按 Control+C。一次开一个配音标签页，换视频后重新点「中文配音」。

## 视频能不能配音？

| 视频情况 | 处理方式 |
| --- | --- |
| 有可读取的中文字幕 | 直接用中文配音，插件只显示中文字幕 |
| 有英文字幕或英文自动字幕 | 分段翻译后配音，可看中英对照 |
| 只有画面内嵌字幕或无可读字幕 | 尝试获取整条公开音轨，再按位置识别英语。不会识别画面文字，取轨设有约 300 MB 大小限制 |
| 直播、付费、需登录、地区受限或站点阻止取轨 | 可能无法使用。Chrome 已登录也不代表本机服务可以获取媒体 |
| 弱化配乐 | 独立实验功能，仅限 B 站 `BV1ob411y7L9` 前 12 个分集，主要测试第 6 集。需能取得源音轨，保留少量原声 |

仅匹配 `www.bilibili.com/video/BV…`（含分集）及 `www.youtube.com/watch?v=…` 普通点播。短视频、嵌入播放器、广告、全屏和跨页导航未全面适配。配音时原视频会静音，原配乐也随之静音。原声分离功能与中文配音分开使用。

模型按约 18 秒分段处理，尽量提前准备约 45 秒。冷启动、跳转、语速过快或内存紧张可能导致等待或加速朗读。翻译会检查残留英文并尝试重译，仍可能漏译、误读公式或因检查失败退出配音。重要内容请对照原声。

## 本地工作流程

| 阶段 | 实现 |
| --- | --- |
| 页面控制 | Chrome Manifest V3 扩展将站点、视频 ID、分集和播放位置传给本机服务 |
| 取轨与识别 | [yt-dlp](https://github.com/yt-dlp/yt-dlp) 获取公开字幕或媒体，[whisper.cpp](https://github.com/ggml-org/whisper.cpp) 使用 [small Q5_1](https://huggingface.co/ggerganov/whisper.cpp) 识别英语 |
| 英译中 | [Qwen3-1.7B 4bit](https://huggingface.co/mlx-community/Qwen3-1.7B-4bit) 与 MLX LM |
| 合成 | [Qwen3-TTS 1.7B CustomVoice BF16](https://huggingface.co/mlx-community/Qwen3-TTS-12Hz-1.7B-CustomVoice-bf16) 与 MLX Audio，默认 [Serena 好奇学姐](tts/preferred_voice.json)，FFmpeg 对齐时间 |
| 弱化配乐 | [Demucs](https://github.com/facebookresearch/demucs) 提取人声，混入 5% 原声 |

### 隐私、更新和卸载

- 服务仅监听 `127.0.0.1:18633`。扩展需访问上述站点和本机回环地址。本机服务不会读取浏览器 Cookie，也不把课程内容发送给云端 AI。安装用 Agent 的收费和数据处理由所选工具决定。
- `extension/key.js` 由安装器随机生成。不要分享密钥、浏览器资料或整个安装目录。音轨、字幕、译文和配音位于 `engine/cache/`，不会自动清理。停服务后可移走对应视频目录释放空间。
- 更新时先停止服务，在干净的仓库执行 `git pull --ff-only` 和 `bash install.sh`，再启动服务、重新加载扩展并刷新视频页面。卸载时在 Chrome 移除扩展，停止服务后移走项目目录。Homebrew 工具及 uv 共享缓存会保留。

### 常见问题

| 现象 | 优先检查 |
| --- | --- |
| 下载失败或校验不通过 | 检查网络和磁盘，重跑安装器。若持续校验失败，备份并移走报错文件再试，勿关闭校验 |
| 提示服务未启动或端口占用 | 在同一项目运行健康检查，用 `lsof -nP -iTCP:18633 -sTCP:LISTEN` 确认监听进程。避免同时启动多个副本 |
| 没有浮层或提示版本不匹配 | 检查网站权限、页面地址、服务目录及加载的 extension 是否匹配，重新加载扩展并刷新 |
| 有画面没声音 | 检查系统和标签页静音、播放速度、当前是否有旁白，以及终端是否在准备首段 |
| 只在某个视频失败 | 先用另一条公开视频对照。站点接口变化、访问限制和音轨大小都会影响结果 |

反馈问题请附芯片、系统版本、公开链接（去掉跟踪参数）、分集、时间点和脱敏报错。请勿粘贴密钥或私有媒体。

## 开发与许可

```sh
.venv-dub/bin/python tests/source_test.py
.venv/bin/python tests/translation_test.py
.venv/bin/python tests/service_test.py
.venv/bin/python scripts/smoke.py
```

项目代码采用 [MIT](LICENSE) 许可。第三方软件、权重和课程内容各自遵循上游许可与使用条件。仓库不包含模型权重或课程媒体。请仅处理有权使用的内容，遵守平台规定。
