# 静坐 · 冥想引导

一个完全离线的安卓冥想练习应用。没有广告、没有联网、没有账号，打开就能坐。

它最初是作者为自己改善失眠做的小工具，后来发现对身边的人也有用，于是开源出来，希望帮到更多睡不好的人。

---

## 它做什么

- **真实环境音**：雨夜、窗前轻雨、林间晨鸟、溪畔流水、海边潮声、夏夜虫鸣，以及静默。全部是真实录音，不是合成的噪音。
- **无缝循环**：音频文件做了首尾内容连续的无缝处理，播放时用两个播放器交替、在接缝处等功率交叉淡化，循环点几乎听不出来。
- **中文语音引导**：三种练习——呼吸觉察、身体扫描、慈心。60 句柔和女声按时间轴一句一停，语音响起时背景音自动让到 34%。
- **两档引导密度**：
  - 密集 · 全程陪伴：约每 25 秒一句，适合新手，走神了会有人轻轻提醒。
  - 柔和 · 多留白：约每 40 秒一句，适合熟悉之后。
- **宽容式计时**：5/10/15/20/30 分钟或自定义；开始后 12 秒自动暗屏，轻触唤醒；可暂停续坐；提前结束也算数。
- **本地打卡**：累计分钟、本周次数、允许休息 1 天的连续天数、12 周热力图、8 个小里程碑。没有断签归零，没有排名。
- **完全离线、保护隐私**：APK 没有 `INTERNET` 权限，飞行模式下照样用。所有记录只存在本机浏览器存储里，可导出 JSON 备份，不上传任何数据。

## 安装

1. 到本仓库的 [Releases](https://github.com/jxjlfe/jingzuo-meditation/releases) 页面下载最新的 `静坐-冥想引导-vX.Y.Z.apk`。
2. 传到安卓手机，点开安装。系统会提示"禁止安装未知来源应用"，允许浏览器或文件管理器的安装权限即可。
3. 需要 Android 8.0（API 26）及以上。

第一次点「开始静坐」才会出声，这是浏览器的自动播放限制，属正常现象。

## 使用建议

- 找一个固定的时间和地点坐下，把「坐下即开始」变成习惯，不给自己留决策空间。
- 从 5–10 分钟起步。状态差的日子只坐 3 分钟也算数。
- 开始前建议开启勿扰或飞行模式，把手机翻面放好，不用盯着屏幕。
- 走神是练习的一部分，不是失败。发现了，回来就好。

---

## 从源码构建

本仓库**不含音频文件**（许可原因，见下节）。源码构建需要先准备好音频，再运行 `build.sh`。

### 1. 准备环境

- Android SDK（build-tools 34.0.0、platform android-34）
- JDK 17
- Python 3 + `numpy`、`edge-tts`、`Pillow`
- `ffmpeg`

把 `ANDROID_HOME` 指向你的 Android SDK。

### 2. 准备音频

环境音与提示铃来自 [Mixkit 免费音效](https://mixkit.co/free-sound-effects/)。请自行到该站下载下列分类的音频，按许可用于你的成品：

| 文件名 | 建议来源分类 |
| --- | --- |
| `bg/rain.mp3` | rain ambience（长雨） |
| `bg/softrain.mp3` | light rain（轻雨） |
| `bg/forest.mp3` | forest ambience（森林） |
| `bg/stream.mp3` | stream / water（溪水） |
| `bg/sea.mp3` | sea waves（海潮） |
| `bg/night.mp3` | night insects / crickets（夜虫） |
| `bell.mp3` | singing bowl / chime（磬 / 颂钵） |

把下载的原始 mp3 放到 `audio/src/`，按 `tools/make_seamless.py` 顶部的 `MAP` 对应关系命名（默认用编号，如 `1247.mp3`），然后运行：

```bash
python3 tools/make_seamless.py     # 生成首尾无缝、适当延长后的情境音到 audio/out/bg/
cp audio/out/bg/*.mp3 app/assets/audio/bg/
```

中文引导语音用 `edge-tts` 生成（脚本里是柔和女声、放慢语速）：

```bash
python3 tools/make_voice.py        # 生成 60 句语音到 audio/out/voice/，并写出 app/assets/cues.js
cp audio/out/voice/*.mp3 app/assets/audio/voice/
cp audio/out/bell.mp3 app/assets/audio/
```

### 3. 打包

```bash
KS_PASSWORD='你自己的签名密码' APK_NAME='静坐-冥想引导.apk' ./build.sh
```

签名密钥 `keystore.jks` 不会随仓库分发，请自己生成并妥善保管——丢失后就无法为同名应用升级了。生成命令在 `build.sh` 里，首次构建会自动创建。

应用图标生成脚本见项目历史；仓库已包含各分辨率的 `ic_launcher.png`。

---

## 素材与许可

- **本项目代码**：[MIT License](LICENSE)。可自由使用、修改、再发布。
- **环境音与提示铃**：来自 [Mixkit](https://mixkit.co/)，适用 [Mixkit Sound Effects Free License](https://mixkit.co/license/#sfxFree)。该许可允许用于商业和非商业成品（含 App），无需署名；但**不允许单独再分发原始音频文件、作为素材/模板分发，或声称是自己的作品**。因此本仓库不包含这些音频，只提供获取指引；APK 成品中音频是作为应用的一部分内置，符合该许可。
- **中文引导语音**：由微软 Edge 神经语音（edge-tts）合成的文本引导语，引导文案为本项目原创。
- 音频许可的最终解释权归各素材方所有。若你要重新分发，请自行核对当时的许可条款。

## 隐私

- 无 `INTERNET` 权限，应用不会联网。
- 练习记录保存在本机 `localStorage`，不上传。
- 可在「足迹」页导出 JSON 备份，或清空记录。

## 致谢

感谢 Mixkit 提供的高质量免费音效，感谢 edge-tts 让自然的中文语音得以离线使用。更感谢每一位在深夜里决定"就坐五分钟"的人——这个应用是为你们做的。

---

*如果它帮到了你，欢迎 star，或把它分享给同样睡不好的朋友。*
