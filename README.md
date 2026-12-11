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

## 美术是怎么来的：一套路径，画出一整只角色

先说结论：**噜噜不是画出来的，是「描述」出来的。**

`scripts/design.py` 里只定义一次噜噜长什么样：

- 头是一条水豚方脸的贝塞尔闭合路径
- 身体、后腿、爪子、橘子、叶子，各是一条路径
- 眼睛、嘴、眉毛、腮红是几个带参数的形状

然后所有帧都是 `draw(调色板, 姿势参数)` 算出来的。姿势只有这些旋钮：

```python
Pose(breath=…, bob=…, head_turn=…, head_tilt=…, eye_open=…,
     eye_look=…, mouth="soft"|"open"|"smile", brow=…, paw_l=…, paw_r=…)
```

于是：

| 想要的 | 怎么做 |
|---|---|
| 眨眼 | `eye_open : 1.0 → 0.0` 两帧插值 |
| 转头看你 | `head_turn` 和 `eye_look` 沿正弦走 |
| 用手指敲键盘 | `paw_l / paw_r` 交替 |
| 睡着 | `head_tilt=-14, eye_open=0, breath=-0.7` |
| 换个毛色 | **换一个 12 个值的 `PALETTE` dict** |

5 套皮肤 × 7 个动作 = 35 套动画，全部来自同一段代码，不存在「画 35 张图」这回事。

### 为什么这条路对

| 做法 | 一致性问题 | 改起来 |
|---|---|---|
| AI 每张单独生图 | 每张都是一只新的水豚，脸会飘 | 每次改都要重出全部图 |
| 逐帧拷贝变形 | 动久了糊，边缘会断 | 改个颜色要重做整条动画 |
| **一套路径 + 参数** | 物理上不可能不一致——它就是同一段代码 | **改一个数字，全部重算** |

这也正是 KuroCat 那只猫的做法：它的 `catart.py` 里没有一张图片，
五套皮肤的差异就是几个颜色常量。

### 渲染

```bash
python scripts/build_art_svg.py          # 默认拿铁色
LULU_SKIN=mint python scripts/build_art_svg.py   # 换皮肤
```

会输出每帧 PNG + WebP 精灵图集。程序里右键「换皮肤」就是重跑这一步再重新加载图集。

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
| CPU（占一个核的百分比） | **3.2 %** | **9.1 %** | `psutil` 12 秒采样 |
| 内存（RSS） | **155 MB** | **158 MB** | 同上，取峰值 |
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