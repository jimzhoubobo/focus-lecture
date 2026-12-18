# 给 AI Agent 的专注听课安装任务

用户把此文交给你并要求安装时，请在用户的 Apple Silicon Mac 上实际部署、验证并交付专注听课。本文可独立使用，适用于具备本地终端、读写权限和联网能力的 Codex、Antigravity、WorkBuddy、Claude Code、DSH 等工具。无需注册 Skill。若只是审阅文档，请勿执行安装。

## 1 · 安装前核对

先说明将下载约 5.4 GiB 模型及额外软件包，写入独立项目目录和包管理器缓存。推理使用本机，不需要 AI API Key。遵循宿主工具的权限提示。不要索取账号、密码、Cookie 或令牌，不要关闭 macOS 安全机制、修改 Chrome 配置文件或上传本地数据。

```sh
uname -sm
sw_vers -productVersion
sysctl -n hw.memsize
df -h .
xcode-select -p
command -v git
command -v brew
ls -d "/Applications/Google Chrome.app" "$HOME/Applications/Google Chrome.app" 2>/dev/null || true
```

- 需要 Darwin arm64、可用 Metal、可运行本地程序的桌面环境。当前验证组合是 macOS 26、M4、24 GiB。建议 16 GiB 以上，预留 20 GiB 磁盘。全新安装不足 12 GiB 时先提示空间风险。Intel、Windows、Linux、远程云沙箱不支持。Rosetta 终端请换原生 arm64。旧版 macOS 的 MLX wheel 可用性未验证，不能承诺兼容，不要自动升级系统。
- 如果宿主不能访问目标 Mac，明确报告缺失能力并给出以下命令，不要在别的机器上安装并称成功。
- 缺开发工具时运行 `xcode-select --install`，需用户完成系统弹窗。先检查 `/opt/homebrew/bin/brew`。缺 Homebrew 时按 [Homebrew 官网](https://brew.sh/) 引导安装，交互授权由用户完成。已有 Chrome 请保留，缺失时可在用户同意下执行 `brew install --cask google-chrome`。公司策略若禁用加载解压扩展，说明阻塞，不要绕过。

## 2 · 取代码并安装

工作目录优先用用户指定的路径，否则用下方路径。若已在此仓库中，直接复用仓库根目录。目标已存在时核对 `git remote get-url origin` 和 `git status --short`，不覆盖同名目录、不重置本地改动、不自动推送。如果是从 ZIP 解压，核对来源及目录结构。只对首次克隆执行 git clone。

```sh
export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
git clone https://github.com/jimzhoubobo/focus-lecture.git "$HOME/focus-lecture"
cd "$HOME/focus-lecture"
git rev-parse HEAD
```

阅读 README、install.sh、scripts/models.py 和 requirements/models.json，确认下载地址、写入范围与任务一致。后续命令均在仓库根目录运行，终端不保留路径时重新 cd。仅安装缺少的工具，uv 负责 Python。

```sh
command -v uv || brew install uv
command -v ffmpeg || brew install ffmpeg
command -v whisper-cli || brew install whisper-cpp
bash install.sh
.venv/bin/python scripts/smoke.py
```

等待每一步以退出码 0 结束，首次下载可能很久。安装器会创建四个隔离环境、校验模型、生成此副本独有的 extension/key.js，并运行两组测试。不要把 key.js 打印出来。smoke.py 会实际加载 Demucs，用静音测试 Whisper，翻译英文并合成、校验中文音频。静音识别出的单词不作为识别准确率指标。

网络中断后重跑安装器，它会尝试续传。遇到校验失败只移走报错的文件并保留备份，再重试。不要跳过校验。若 Metal 被沙箱限制，申请本地运行权限。依赖无匹配版本时报告系统、架构、包名和错误，不要静默换模型、使用云 API 或放宽所有版本。

## 3 · 服务与浏览器

```sh
lsof -nP -iTCP:18633 -sTCP:LISTEN
```

无监听者时该命令返回非零是正常的。在独立持久终端启动 `zsh ./启动专注听课.command`，也可执行 `open ./启动专注听课.command`。保留窗口，在另一终端进入相同仓库运行以下检查。已占用时先检查现有服务，不要杀进程。若返回 403，检查服务与插件是否出自同一目录。启动后允许模型加载，最多等待 90 秒。

```sh
.venv/bin/python scripts/health.py
pwd
```

应看到 `focus-lecture ready`。告知用户 extension 的完整路径。在日常 Chrome 打开 `chrome://extensions`，开启开发者模式，选择「加载已解压的扩展程序」并选中该目录。若已有同一路径的扩展，点击重新加载。只有获得浏览器操作权限且界面允许时才代办，否则将这一步交给用户。不要把整个仓库装成扩展。

刷新已有视频页，打开用户有权观看的公开英文 BV 或 YouTube watch 视频，1 倍速，点「中文配音」。验证准备完成、听到中文、暂停与恢复、手动开启字幕及「恢复原声」。无法听音或没有浏览器权限时，标为待用户验证。不要用离线测试结果代替实际播放结果。

## 4 · 交付

简短报告安装路径、提交版本、模型校验、测试结果、服务状态、扩展加载及试听情况。区分通过、未验证和失败，并给出具体下一步。说明下次双击启动脚本、按 Control+C 停止，缓存不会自动清除。提醒仅支持公开可取轨的视频、英语识别、1 倍速，首次生成可能缓冲，AI 翻译会出错。无需配置付费推理服务。
