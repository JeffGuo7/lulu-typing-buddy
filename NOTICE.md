# 素材来源与授权说明

本仓库**代码**为本项目原创，采用 MIT License。

## 当前使用的美术素材（临时借用）

`assets/skin/spritesheet.webp` 取自：

- 项目：**czy666chen/lulu** — 水豚噜噜（Lulu）Codex 桌宠
- 地址：https://github.com/czy666chen/lulu
- 许可证：**MIT License**（见 `assets/skin/LICENSE-lulu-upstream.txt`）
- 原始作者版权声明已随素材一并保留

上游项目 README 明确允许二次开发，并希望保留项目链接或署名。

## 使用方式

本项目**没有**直接搬运上游的角色设计意图作为卖点。
借用它是因为：功能开发阶段需要一套现成的、动画完整的水豚素材，
好让「打字搭子」的状态机、提醒节奏、气泡系统能被真正跑起来验证。

## 计划：即将替换

本项目后续会**整体替换为自绘素材**，届时：

1. 删除 `assets/skin/` 下的上游文件
2. 用 `scripts/build_art_*.py` 生成自己的图集
3. 本说明文档随之移除

替换时只需要换掉图集与 `atlas.json`，**运行时与状态机代码不需要改一行**——
动作名（idle / type / keymash / look / nod / sleep / rest）是对外的接口，
换美术就是换实现。

## 素材与代码的分界线

- **代码**（状态机、监听、气泡、窗口、构建脚本）：本项目原创
- **美术**（精灵图集）：临时借用自 czy666chen/lulu，MIT

如果你 fork 本项目用于商业用途，请注意你仍然受上游素材的 MIT 条款约束，
或者等你替换成自己的素材后再发布。
