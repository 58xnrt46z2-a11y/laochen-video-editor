# 老陈口播剪辑助手

**LaoChen Video Editor · v1.0.0**　中文真人口播的本地剪辑工具，可作为 Agent Skill 使用，也可直接运行命令行。

把一条带声音的口播视频和可选的素材文件夹交给助手。它会生成一份可修改的剪辑表，把长停顿、重复候选和字幕标出来，再按你的校对稿渲染。成片以人物为主，重点句轻推近、暖黄大字，转折处用米白纸面和圆形人像，结尾可切到笔记区。

[下载 ZIP](https://github.com/58xnrt46z2-a11y/laochen-video-editor/archive/refs/heads/main.zip) · [剪辑指令](SKILL.md) · [风格参数](presets/laochen.json) · [第三方说明](THIRD_PARTY_NOTICES.md)

## 第一次运行

准备 Python 3.11 或 3.12、Node.js 22 以上和 npm、带 libx264 与 AAC 的 FFmpeg 和 ffprobe。将命令加入 PATH。电脑需有中文字体，推荐思源宋体和思源黑体。初次安装需联网获取依赖与 Remotion 浏览器，第一次自动识别还会下载模型。请预留足够空间存放转码和渲染中间文件。

下载 ZIP 解压后，在包含 SKILL.md 的目录打开终端。也可用 Git 获取源码。

```sh
git clone https://github.com/58xnrt46z2-a11y/laochen-video-editor.git
cd laochen-video-editor
```

### 安装为个人 Skill

| 系统 | 在源码目录运行 | 安装完成后进入 |
| --- | --- | --- |
| Windows PowerShell | `.\install.ps1 -Skill` | `cd "$HOME\.agents\skills\laochen-video-editor"` |
| macOS / Linux | `sh install.sh --skill` | `cd "$HOME/.agents/skills/laochen-video-editor"` |

安装器会复制文件到个人技能目录，在该目录创建独立 Python 环境并安装 Node 依赖。已存在同名目录时会停止。若复制完成后下载中断，进入已复制的目录，重新运行不带 Skill 参数的安装命令。使用其他 Python 路径可传入 `-Python "完整的python.exe路径"`。

重新打开支持该目录的助手会话，提供实际文件路径。例如：

> 用 $laochen-video-editor 剪辑我提供的口播和素材，做成 3:4。保留完整句子，先列出可能的重复和听不准的专名。把“第一步”改成“统一数量”章节卡，最后给我一个预览。

### 仅在项目内运行

如果不需要注册个人 Skill，Windows 运行 `.\install.ps1`，macOS 或 Linux 运行 `sh install.sh`。选一种安装方式即可。下文均在**安装后的目录**运行。Windows 示例使用 PowerShell，其他系统将 `.\.venv\Scripts\python.exe` 换成 `.venv/bin/python`，路径分隔符换成正斜杠。

## 不用原片就能试

```powershell
.\.venv\Scripts\python.exe scripts/edit.py --check
.\.venv\Scripts\python.exe examples/demo.py out/demo
```

打开 `out/demo/result/final.mp4`。脚本生成 12 秒测试图和测试音，以“报价比较”为例演示重点句、两张章节卡、图片插入和收尾。中间一段静音会缩短，输出约 11 秒。测试音不含人声，演示读取自带 SRT，不用下载语音模型。每次运行请更换输出目录。

## 剪自己的口播

将示例路径替换为你的文件。建议先校对，再出小样，最后渲染全尺寸。

```powershell
$py = ".\.venv\Scripts\python.exe"
& $py scripts/edit.py "inputs/口播.mp4" --out out/plan --plan-only --terms "报价单 到店价"
Copy-Item out/plan/edit.json out/reviewed.json
```

对照原声编辑 `out/reviewed.json`，重点核对数字、同音词、否定语气和结尾。保存后执行：

```powershell
& $py scripts/edit.py "inputs/口播.mp4" --edit out/reviewed.json --assets "inputs/素材" --ratio 3:4 --preview --out out/preview
& $py scripts/edit.py "inputs/口播.mp4" --edit out/reviewed.json --assets "inputs/素材" --ratio 3:4 --out out/full
```

没有素材时删去 `--assets "inputs/素材"`。已有原片字幕，也可以直接渲染：

```powershell
& $py scripts/edit.py "inputs/口播.mp4" --srt "inputs/口播.srt" --preview --out out/quick
```

### 看懂剪辑表

`edit.json` 使用原片时间，按每秒 30 帧计数，从 0 开始，包含起点，排除终点。第 2 至第 3 秒对应 `[60,90]`。请保留原始 fps 和 frames，始终配合同一份原片使用。

| 字段 | 如何编辑 |
| --- | --- |
| cuts | 要从音画中删除的帧区间数组。改成 `[]` 保留全片。剪点避开字头、尾音和换气。 |
| review | 可能重复的前一句，格式为起点、终点、文本。仅供复核。 |
| cues | 按时间升序排列的字幕，不可重叠。改文字只影响字幕，删口误需同步调整 cuts。 |
| type | auto 自动判断，speaker 人物或插入素材，focus 强调，chapter 章节，note 笔记。 |

下面是两条 cue 的写法，可替换对应片段。时间需根据你的原片调整。

```json
[
  {"start": 0, "end": 60, "text": "第一步，先统一数量", "type": "chapter", "title": "统一数量"},
  {"start": 60, "end": 110, "text": "对照两张报价单", "type": "speaker", "asset": "报价单.png"}
]
```

素材目录只读第一层，支持 PNG、JPG、JPEG、WebP、MP4、MOV 和 M4V。普通讲述段按文件名匹配，用下划线、连字符、空格、点或顿号隔开关键词。至少两个连续字符命中字幕，优先最长匹配，同一文件自动使用一次。指定 asset 可复用，填空字符串强制保留人物。插入视频静音，保留口播原声。请人工核对素材是否能支持这句话。

### 参数与风格

| 参数 | 用途 |
| --- | --- |
| `--srt FILE` | 原片 UTF-8 字幕，跳过识别。不能与 --edit 同用。 |
| `--model base`、`--terms "专名"` | 选择 faster-whisper 模型名或本地模型目录，提供识别提示。默认中文、CPU int8。 |
| `--no-trim`、`--dedup` | 分别关闭自动缩短静音、启用紧邻且去标点后完全相同的至少四字重复句删除。只在生成剪辑表时生效，默认仅标出重复候选。 |
| `--ratio`、`--preview` | 默认 9:16 为 1080×1920，3:4 为 1080×1440，16:9 为 1920×1080。预览宽高减半，保留全时长。 |
| `--quiet` | 关闭合成提示音，保留原声。 |
| `--serif FILE`、`--sans FILE` | 指定有使用权的中文字体，支持 TTF、OTF、WOFF2。前两种会按用字生成子集。 |
| `--theme FILE` | JSON 文件覆盖默认配置。例如 `{"captionY":0.70,"focusX":0.46,"zoom":1.02,"progress":false}`。 |

裁切按固定焦点铺满。focusX / focusY 范围 0 到 1，zoom 范围 1 到 2，captionY 范围 0.5 到 0.86。没有人脸跟踪，横转竖、原片硬字幕和多人移动场景要特别检查。默认不添加署名或背景音乐。

## 交付与排错

- **成片**　final.mp4 含画面字幕与 AAC 音轨，final.srt 是剪后字幕。timeline.json 记录剪后时间和素材映射，edit.json 用于再次修改。
- **质检**　qa.json 包含解码后的时长、分辨率、音量、疑似黑场与字幕速度提醒。ok 仅反映尺寸和音画时长校验。请再听剪点，抽看章节、最长字幕与最后一句。损坏原片请先取得可完整解码的版本。
- **隐私**　剪辑在本地运行。工作目录含人声、字幕、临时视频、素材和字体，请勿整包公开。分享代码前检查文件清单。
- **浏览器启动失败**　检查网络及运行库。已有兼容的 Chrome Headless Shell 可将环境变量 LAOCHEN_BROWSER 指向可执行文件。内存紧张可将 LAOCHEN_JOBS 从默认 2 调为 1。
- **字幕方框或过小**　显式指定中文字体，把长句按语义拆成短句。首次模型下载失败可改用本地模型或带时间码的原片字幕。
- **回归测试**　运行 `.\.venv\Scripts\python.exe -m unittest discover -s tests -v`。已在 Windows 现有依赖环境完成测试与预览渲染。macOS、Linux 安装脚本尚未实机验证。

## 许可与致谢

项目代码采用 [MIT](LICENSE)。感谢 [LeaderAI Media Toolkit](https://github.com/AzenYes/leaderai-media-toolkit) 的工作流启发。Remotion、FFmpeg、语音模型和字体各有独立使用条件，请阅读[第三方说明](THIRD_PARTY_NOTICES.md)。仓库不包含真人样片、参考影片或第三方字体库。
