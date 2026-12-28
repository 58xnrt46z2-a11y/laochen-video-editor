# 第三方说明

本项目独立编写剪辑程序及动画组件，工作流参考 [AzenYes / LeaderAI Media Toolkit](https://github.com/AzenYes/leaderai-media-toolkit)。致谢与原许可附在文末。两个项目分别维护。

项目通过安装工具获取依赖。公开源码中不附带第三方字体、模型、音效库、浏览器、可执行程序或真人视频。

- [Remotion](https://www.remotion.dev/docs/license) 的使用受其独立许可约束，尤其是公司和服务提供者，请先核对适用条件。
- [FFmpeg](https://ffmpeg.org/legal.html) 由使用者安装，所选构建和编码器各有许可条件。
- [faster-whisper](https://github.com/SYSTRAN/faster-whisper)、[CTranslate2](https://github.com/OpenNMT/CTranslate2)、[NumPy](https://numpy.org/)、[fontTools](https://github.com/fonttools/fonttools)、[React](https://github.com/facebook/react) 及其依赖各自保留原有许可。模型另按模型卡使用。
- 使用者自行提供有权使用的字体、口播及素材。程序会为本地渲染创建字体子集，使用外部字体前请确认许可允许该用途。不要随成片公开工作目录。
- 提示音由本项目使用 FFmpeg 合成。演示脚本生成测试图案和测试音，不含上传者或参考作者的影像。

## LeaderAI 原始声明

```text
MIT License

Copyright (c) 2026 AzenYes (LeaderAI)

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```
