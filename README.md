# SIRAN Film Studio V3.0｜思然艺术影视创作操作系统

以 Codex 为创作研究助理、艺术总监助理、导演助理和技术执行者。面向文旅宣传、原创艺术、历史志怪科普、品牌影片。目标不是批量生产 AI 模板视频，而是将独立思想、原创机制、专业视觉设计与可复现工程结合。

**V3.0：一城一形 × 艺术化真实 × 原创优先。** 默认字幕叙事、无旁白，高级艺术表达优先于普通摄影还原。 它仍不是经过实片验证的成熟自动导演。 思想、艺术、设计和声音策划由 Codex 依协议执行；实际审美由创作者裁决。工具只验证可计算指标、证据完整性和版本一致性。

## 开始使用

Python 3.10+、FFmpeg/ffprobe（含 libx264；字幕需 libass 和中文字体，例如 Noto Sans CJK SC），无需收费 API。Windows、macOS、Linux 命令相同，兼容性以实际测试为准。

```bash
git clone https://github.com/mindnature/xuanchuanpian.git
cd xuanchuanpian
python film.py doctor
python -m unittest discover -s tests
python studio.py init projects/my-film
```

在 Codex 打开仓库，直接输入：

> 使用 siran-film 技能制作一部原创影片。先研究主题，提出三种本质不同的创意机制并淘汰拼贴方案。根据艺术宪章建立视觉圣经、色彩与声音脚本、分镜及连续性约束。先低成本试镜，等我选定方向后制作。禁止未经批准调用收费 API；不要代替我批准作品。

### 本地操作

```bash
python studio.py reference reference.mp4 --out projects/my-film/reference
python studio.py design projects/my-film
python film.py validate projects/my-film
python studio.py render projects/my-film
python studio.py qa projects/my-film
python studio.py review projects/my-film
python studio.py feedback projects/my-film
python studio.py release projects/my-film
```

init 创建 V1 剪辑模板和 V2 设计、审查、反馈模板，不覆盖现有文件。design 检查设计证据和时间轴字段，不判断艺术高低。reference 输出候选剪点、代表帧和色彩统计。render 生成预览并绑定实际输入及素材哈希；qa 检查实际预览视频的尺寸、帧率、帧数、解码、黑画面与冻结候选、音轨及音量；黑画面或静止未必错误，必须结合意图人工审查。review 依据独立人工评分和否决项输出门控结果。feedback 追加经人工批准的偏好事件（本地，非模型训练）。release 校验当前预览、设计、时间轴、渲染清单、QA 报告和审查证据哈希并输出 final.mp4，不覆盖现有定稿。

原 film.py 命令保留。V2.1 新增 finish.py：每镜保守调色、降噪、锐化、高质量缩放、静帧缓动缩放、中文字幕、音乐/环境/音效/可选旁白多轨混音。外部 AI 美化素材须保留原片和加工记录；程序无内置生成模型、AI 超分/重打光、生成式形变或自动配音，不能自动保证艺术质量。

## 项目入口

- [AGENTS.md](AGENTS.md)：最高执行协议、审批关口。
- [siran-film Skill](.agents/skills/siran-film/SKILL.md)：从思想到实片。
- [增强现实美学与字幕优先](docs/ENHANCED_REALISM.md)：美化等级、受保护结构、字幕、音轨与审核。
- [艺术宪章](docs/ART_CHARTER.md)：反模板、艺术机制、东方艺术标准。
- [视觉与电影设计](docs/VISUAL_BIBLE.md)：全片美术、摄影、声音、连续性。
- [独立审查协议](docs/REVIEW_PROTOCOL.md)：十维评分、硬否决、证据及版本绑定。
- [工作流](docs/WORKFLOW.md)、[制作模式](docs/PROFILES.md)。
- [三项基准](benchmarks/README.md)：文旅、艺术、知识影片的实片测试任务。
- [来源与授权](docs/PROVENANCE.md)：参考 zahT3/China，保留署名，未搬运原片及源素材。
- [版本说明](CHANGELOG.md)。

## 边界

当前没有经过创作者验收的三类基准成片；发布 V2.1 不代表达到 90 分艺术水准。必须在真实作品中验证创意筛选、视觉一致性、声音、技术与文化准确性。无真实证据、未审、被否决、未解决技术问题，不得宣称定稿。评分不是艺术价值的客观测量，也不能代替人工观看。

## V2.2 综合文旅专用流程
阅读 [高端文旅制作规范](docs/PREMIUM_PROMO.md) 与 [大同回归案例](benchmarks/DATONG.md)。使用 profile=tourism，填写实际 promo.json（init 创建），制作候选和样片，运行 python promo.py gallery projects/my-film 和 python promo.py check projects/my-film，再走 studio.py render/qa/review/release。全域四类内容、设计主视觉、候选选择、样片及匹配剪辑均为硬门控；不接受普通街拍拼接当精品。此版本未内置 AI 生成模型或自动审美判定；需要 Codex 实际调用可用工具或导入候选。

V2.2 同时支持以真实源图标注点进行不拉伸的静帧取景（frame_anchor）；正式 QA 提取实际剪点前后帧，最终人审重新标注匹配锚点。

## V3.0 城市形态与原创生产
新增 [城市形态基因](docs/CITY_DNA.md) 和 [艺术化真实及版权策略](docs/ARTISTIC_REALISM.md)。tourism 必须填写 city_dna.json、rights.json；init 创建模板且不覆盖旧文件。旧旅游项目需补齐后重新渲染/QA/人工审批；非 tourism 原流程保留。citycurve.py 实现任意人工标注轮廓的等弧长采样、受限等比例取景、轮廓/切线/转角误差；最终 QA 提取每个跟随镜头首中尾，要求实际人工标注。rights.py 检查原创时长、授权声明及依赖链。参考素材的 AI 重绘不自动消除版权；艺术重构须按要求披露。AI 生成/重打光/自动语义轮廓识别仍需外部工具，尚无 V3 正式艺术成片验收。
