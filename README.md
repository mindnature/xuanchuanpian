# SIRAN Film Studio｜思然 Codex 视频制作工程

一个以 Codex 为导演助理、制作调度器和工程执行者的可复用视频制作项目。面向城市文旅、品牌宣传、历史科普、艺术短片及非遗工艺纪录。不是某一部宣传片的复刻，也不绑定某个生成模型。

**V0.1：Codex 工作流 + 本地剪辑 MVP**。无需付费 API 即可使用本地素材进行分镜校验、参考视频剪点分析、粗剪和技术验收。图像、视频、音乐生成暂采用人工导入；Codex 可根据实际可用工具生成提示词并接入经过授权的适配器。

## 快速开始

安装 Python 3.10+、FFmpeg（包含 ffprobe 和 libx264），将 FFmpeg 加入 PATH。Windows、macOS、Linux 均采用同一套命令；具体环境以 doctor 检查为准。

```bash
git clone https://github.com/mindnature/xuanchuanpian.git
cd xuanchuanpian
python film.py doctor
python film.py init projects/my-film
```

将仓库作为工作区在 Codex 中打开，输入：

> 按 AGENTS.md 和 .agents/skills/siran-film/SKILL.md 制作一支 60 秒文旅宣传片。先建立项目 brief，分析参考片，提出有辨识度的视觉机制和分镜；未经我确认不得调用收费 API。优先使用静帧、实拍素材和代码动画，只在需要时生成视频。交付实际可播放的 MP4、分镜和质量报告。

将素材放在项目 assets 目录，在 timeline.json 中指定每段时长、来源和裁切方式，然后执行：

```bash
python film.py analyze path/to/reference.mp4 --out projects/my-film/reference.json
python film.py validate projects/my-film
python film.py render projects/my-film
python film.py inspect projects/my-film/output/preview.mp4 --out projects/my-film/output/technical.json
python -m unittest discover -s tests
```

也可运行 `python film.py demo projects/demo`，生成纯程序色块测试片（不是艺术成片），验证本地渲染链路。

## 制作原则

- 先确定受众、表达和视觉机制，再定镜头；不把模板当审美。
- 参考片的规律必须用证据支持，不照搬某部作品的固定构图。
- 每镜选择静帧、视频、代码动画、三维或实拍等最适合的素材来源。
- 先低成本粗剪、人工审片，再花钱生成高成本镜头。
- 事实、版权、肖像、文化准确性与物理工艺逻辑独立验收。
- 所有版本保留素材来源、生成参数、审核记录和成本。未经明确批准不调用付费 API。
- 人负责创意选择、审片、听审及定稿；Codex 负责可验证的执行。

## 文件导航

| 文件 | 用途 |
|---|---|
| AGENTS.md | Codex 项目执行规则 |
| .agents/skills/siran-film/SKILL.md | 可重复调用的影视制作技能 |
| docs/WORKFLOW.md | 从立项到交付的完整流程 |
| docs/PROFILES.md | 文旅、知识、艺术、品牌制作策略 |
| docs/PROVENANCE.md | 参考来源与授权边界 |
| templates/brief.md | 项目创意任务书 |
| templates/timeline.json | 结构化分镜与剪辑协议 |
| templates/review.md | 审核和版本记录 |
| film.py | 本地命令行工具 |
| tests/ | 基础验证测试 |

## 当前能力边界

V0.1 支持静帧（静止保持）和视频硬切、统一画幅帧率、可选独立背景音轨、参考视频场景变化候选点、技术元数据检查。不自动保证艺术质量，不做语义理解、光流修复、自动音乐编曲、人物一致性识别或付费模型调用；这些为后续扩展能力。无音轨输入时输出无声视频。预览不是自动定稿。

## 致谢

工作流受到 [zahT3/China](https://github.com/zahT3/china) 的混合媒材生产与人工反馈方法启发。本工程独立编写，不分发原片及原生成素材，不宣称原创其视觉机制。原项目的许可及复用要求见 docs/PROVENANCE.md；本仓库新增内容的开放授权由维护者另行确定。
