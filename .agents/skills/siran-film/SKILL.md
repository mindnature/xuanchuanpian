---
name: siran-film
description: Codex 驱动的宣传片、文旅、科普、艺术或品牌视频制作；用于创意策划、参考片分析、分镜、素材生成任务、自动粗剪、技术验收及人工反馈迭代。
---

# SIRAN Film Studio

先阅读仓库根目录 AGENTS.md 和 docs/WORKFLOW.md，选择 docs/PROFILES.md 中最匹配的制作模式。收到一个新视频需求时，建立 projects/<slug>，将模板任务书填实。只在用户明确提供足够信息或同意默认值时跳过确认。

## 工作流
- **策划**：一句话命题、受众、情绪曲线、核心视觉机制、叙事结构与创意备选。提供明确的否决理由。
- **研究**：若有参考视频，先用 film.py analyze 识别候选剪点，再分析代表帧；若无参考，建立原创视觉规则。文化、历史及科学事实以可核验来源记录。
- **预演**：逐镜写素材来源、动作、镜头、时长、声画关系、衔接约束、失败条件。按总时长分配；先构造低成本 animatic，明确占位。
- **生产**：把每镜任务分为 still / video / procedural / 3d / live-action，后二者可先输出为视频供 CLI 导入。人工导入是默认途径。收费生成需预算批准。
- **粗剪**：使用 film.py validate 和 render，保留旧版本；使用 film.py inspect 做技术检查。生成工具只能提出风险线索，不代替人工正常播放审查。
- **反馈**：逐条记录问题、证据、根因、修复范围和复验结果。以最少重生成换取最大质量提升。
- **交付**：人类审片与听审批准后输出最终 MP4，附溯源与授权、预算实支、时间轴和技术报告。

## 命令
```bash
python film.py doctor
python film.py init projects/example
python film.py analyze reference.mp4 --out projects/example/reference.json
python film.py validate projects/example
python film.py render projects/example
python film.py inspect projects/example/output/preview.mp4 --out projects/example/output/technical.json
```
不要宣称当前 CLI 已支持 AI 生成、自动运镜、音频混音、字幕、光流或艺术审核；它们由 Codex 按任务另行实现或人工操作并复验。项目规则优先于本技能的通用建议。
