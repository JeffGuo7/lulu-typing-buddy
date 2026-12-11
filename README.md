# 🍊 水豚噜噜 · 打字搭子

> 一只知道你忙不忙的桌面水豚。它只数你按了几下键，从不记你按了什么。

<p align="center">
  <img src="docs/screenshot-tour.png" alt="Lulu 的七种状态" width="820">
</p>

<p align="center">
  <a href="https://www.python.org/"><img alt="python" src="https://img.shields.io/badge/python-3.10%2B-3776AB?logo=python&logoColor=white"></a>
  <a href="LICENSE"><img alt="license" src="https://img.shields.io/badge/license-MIT-2B1D14"></a>
  <img alt="platform" src="https://img.shields.io/badge/Windows%20%7C%20macOS%20%7C%20Linux-C99A6A">
  <img alt="deps" src="https://img.shields.io/badge/运行时依赖-只有%20PySide6-E8862B">
</p>

---

## 它是什么

一只坐在桌面角落的水豚。它不读你的文字、不连网、不记账，只看你**打字的节奏**：

| 你在做什么 | 它怎么反应 |
|---|---|
| 正常打字 | 呼吸、眨眼，头顶冒个小叹号，前爪跟着敲 |
| 连续猛敲（10 秒内 45 下以上） | 瞳孔放大、呲牙、整只往后缩 |
| 一段话打完，停手 | 冲你点一下头 |
| 5 分钟没动静 | 抬头左右找你 |
| 30 分钟没动静 | 趴下睡觉，头顶飘 Z |
| 坐了 25 分钟 | 冒气泡：「喝口水吧」 |

然后右键还能给它**签个契约**——告诉它你的名字，它喊你的时候会叫出来。

## 隐私：它不记你按了什么

这不是宣传语，是代码结构决定的：

```python
@dataclass
class InputEvent:
    kind: str       # "key" | "move"
    at: float       # 什么时候
    delta: float = 0.0   # 鼠标动了多远
    # 没有 key，没有 char，没有 text
```

监听层只吐两种事件：**「第 N 秒有人按了一下键」** 和 **「鼠标移动了多远」**。
按键内容在回调里就被丢掉了，进不了队列，也进不了状态机，更不会落盘。

`tests/test_privacy.py` 是一条会失败的测试：谁给 `InputEvent` 加了 `key` / `char` / `text` 字段，CI 立刻变红。

配置只写一个 `settings.json`：称呼、缩放、提醒间隔、窗口位置。没有任何键盘历史。

## 安装

### 从源码跑

```bash
git clone https://github.com/JeffGuo7/lulu-typing-buddy.git
cd lulu-typing-buddy
python -m venv .venv
# Windows
.\.venv\Scripts\activate
# macOS / Linux
# source .venv/bin/activate

pip install -r requirements.txt
python -m lulu_pet
```

### 打包成 exe

```bash
pip install pyinstaller
pyinstaller lulu-pet.spec
# 产物在 dist/LuluTypingBuddy/
```

> 打包版没有代码签名，Windows SmartScreen 可能提示风险，点「更多信息 → 仍要运行」。

## 怎么玩

- **左键拖动**：把它拎到桌面任意位置，位置会记住
- **右键 / 托盘图标**：显示隐藏、签订契约、缩放、让它休息、退出
- **双击托盘图标**：显示 / 隐藏

## 配置

配置文件位置：

- Windows：`%APPDATA%\LuluTypingBuddy\settings.json`
- macOS：`~/Library/Application Support/LuluTypingBuddy/settings.json`
- Linux：`~/.config/lulu-typing-buddy/settings.json`

| 键 | 默认 | 说明 |
|---|---|---|
| `name` | `""` | 契约称呼，气泡里叫你的名字 |
| `scale` | `1.0` | 缩放 0.75 / 1.0 / 1.35 / 1.7 |
| `rest_every_min` | `25` | 坐满多少分钟提醒休息 |
| `idle_warn_min` | `5` | 多久没动静开始找你 |
| `sleep_after_min` | `30` | 多久没动静睡着 |
| `keymash_threshold` | `45` | 10 秒内多少下算猛敲 |
| `max_lines_per_10min` | `3` | 每 10 分钟最多开口几次 |
| `always_on_top` | `true` | 置顶 |
| `autostart` | `false` | 开机自启（Windows，写 HKCU Run） |

## 美术是怎么来的

**角色是 AI 生图，动画是程序算出来的。**

分两步：

**1. 出角色（生图）**
以一张干净的水豚立绘为母版，用图生图 / 修图把**只有脸和姿势变化**的变体一张张生成出来：
待机、打字、猛敲、抬头看、点头、睡觉、说话、挥手、眨眼。
全部走同一个母版，所以十个变体是同一只噜噜，不是十只不同的水豚。

**2. 做动作（程序）**
`scripts/build_art_ai.py` 把每张变体：

- 按亮度抠掉白底 → 透明
- 统一缩放到同一个高度、按脚底线对齐（不这么干动画会抖）
- 待机 = 原图 + 呼吸缩放
- 打字 = 小跳
- 猛敲 = **头部区域带软遮罩的旋转 + 平移**（只动头，身体不动）
- 睡觉 = 压缩身体 + 代码画的 Z
- 说话 = 两张口型图交替

输出仍然是 WebP 精灵图集，运行时按状态切。

<details>
<summary>最早的版本是纯代码画的（点开看）</summary>

第一版美术用 Python + Cairo 手写贝塞尔曲线画的，原理能跑通，但审美确实不过关。
留在这里当个记录：**会画图不等于会画角色。**

<img src="docs/legacy-cairo-art.png" alt="早期代码绘制版本" width="560">

</details>

现在这版换成了「生图母版 + 程序化变换」，好看和可改都不丢。

改配色 → 重新出一批变体，重跑 `build_art_ai.py`。

## 项目结构

```
lulu-typing-buddy/
├── lulu_pet/
│   ├── __main__.py    入口
│   ├── app.py         装配：监听 → 状态机 → 动画 → 窗口
│   ├── listener.py    输入监听（只吐时间戳）
│   ├── mood.py        状态机：按键节奏 → 情绪
│   ├── animator.py    精灵图播放
│   ├── window.py      透明置顶窗口 + 托盘
│   ├── config.py      配置读写
│   ├── autostart.py   开机自启（Windows）
│   └── paths.py       资源路径
├── scripts/
│   ├── build_art.py   美术生成
│   └── screenshot.py  离屏截图
├── assets/            frames/ + atlas/
├── tests/             状态机 + 隐私红线测试
└── docs/              截图
```

## 测试

```bash
python tests/test_mood.py
python tests/test_privacy.py
```

## 本机实测（Windows 11 / Ryzen 14 核 / 31 GB）

| 指标 | 空闲 | 打字中（19 键/秒） | 方法 |
|---|---|---|---|
| CPU（占一个核的百分比） | **0.9 %** | **4.4 %** | `psutil` 12 秒采样 |
| 内存（RSS） | **171 MB** | **174 MB** | 同上，取峰值 |
| 句柄 | 366 | 393 | `psutil.num_handles()` |
| 线程 | 17 | 17 | `psutil.num_threads()` |

复现：`python scripts/measure.py`（会自己拉起噜噜、模拟打字、采样后退出）。

> 内存大头是 Qt 运行时本身，不是素材。素材图集只有约 2 MB。

## 已知边界

- 状态机靠时间戳推演，**没有真正坐满 25 分钟验证过** —— 逻辑有单元测试，真实长时间手感待测
- 猛敲阈值 45 下/10 秒是拍的，不同键盘手感可能要调
- 目前没有语音、没有 Live2D、不接 AI，就是个老老实实的桌宠
- macOS 需要给终端或 Python 开「辅助功能」权限才能监听键盘

## License

MIT