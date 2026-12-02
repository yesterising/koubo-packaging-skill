# 口播包装 Skill · 客户交付版

一套给 AI 制作助手使用的口播短视频包装规则与工具：从客户提供的口播视频和 SRT 出发，提炼核心词、自动分镜、制作字幕 / 大字 / B-roll / 画中画 / 音效，最后交付一条从 00:00 对齐、带真实透明通道的全片包装文件，由客户自己导入剪映。

内置本地生活行业皮肤：**眼镜店、美容院、二手房**。

## 先看这三个文件

| 文件 | 内容 |
| --- | --- |
| `口播视频包装规范_客户交付版.md`（也在 `skills/video-editing-playbook/references/packaging-spec.md`） | **总规范**：字体、字号、颜色、版式、动效、画中画、声音、检查交付、艺术通则、三行业皮肤、合规红线、素材库 |
| `安装与依赖.md` | 安装步骤、运行环境、首次自检 |
| `外部依赖.md` | 需要另装的外部 skill 与工具，来源和授权 |

## 目录

```text
口播包装Skill_客户交付版/
├── README.md                      # 本文件
├── 口播视频包装规范_客户交付版.md    # 总规范（与 packaging-spec.md 相同）
├── 安装与依赖.md
├── 外部依赖.md
├── skills/
│   ├── video-editing-playbook/    # 剪辑总流程（每次必读）+ 规范 + 检查交付脚本
│   ├── koubo-cut/                 # 核心词、字幕、人后大字、UISFX 音效（含 936 个 CC0 音效）
│   ├── package-talking-head-video/# 全片包装、二维动作配方、场景装配、局部返修
│   ├── broll-animation/           # 自动分镜与 B-roll 动画、透明渲染
│   ├── talking-head-pip/          # 画中画
│   └── srt-script-corrector/      # 按口播稿校正 SRT
└── third_party/
    └── eva-video-style/           # 字幕样式与段落风格模板（MIT，v1.0.0）
```

## 一次剪辑的流程

1. 客户提供口播视频（已在剪映里剪好）和**对应的 SRT**。没有 SRT 不开工。
2. 制作方一次性提交：全片主线、难点、核心词清单、开头手绘建议、合规检查结果；二手房另附**房源身份核对**（城市 — 区域 — 小区）。
3. 客户确认后，制作方自主完成分镜、视觉参考、制作、选声、检查。
4. 交付一条（或几条同步的）透明 MOV，从 00:00 对齐。客户自己导入剪映、拖到起点。返修一律出新版本文件。

详细规则见总规范第 2 节和 `skills/video-editing-playbook/SKILL.md`。

## 授权

- 本包内 `package-talking-head-video` 基于 Nana AI 的开源项目（MIT），`koubo-cut` 基于 MMACH4/koubo-cut，`third_party/eva-video-style` 为 RoverEva 的 MIT 项目；各自 LICENSE / NOTICE 随目录保留。
- UISFX 音效为 CC0；EVA 附带字体为 SIL OFL 1.1。
- 规范中引用的法规条目为整理，不是法律意见；投放前请对照当地监管要求自查。
