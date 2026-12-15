---
name: siran-film
description: 具有原创艺术机制、专业电影美术、视觉叙事、混合渲染及独立验收的 Codex 视频制作工作流；用于文旅、原创艺术、非遗手作、历史科普、品牌影片。
---

# 思然艺术影视创作 V3.0

读 AGENTS.md 和 docs/ART_CHARTER.md、VISUAL_BIBLE.md、REVIEW_PROTOCOL.md、PROFILES.md、ENHANCED_REALISM.md。先区分创意训练和受托创作。用 studio.py init 初始化；不得把缺失素材当作已生成。

## 分阶段执行
1. 思想研究：找到主题的内在矛盾、事实依据和可能的新认知。六维模型中各元素须有因果或表达联系。提出三种不同机制，做删除/替换/反事实测试，排除机械堆砌。以创作者选择为准。
2. 视觉总监：默认字幕叙事、无旁白。优先高质量真实原型，按镜头选择增强等级和原/新对照；允许光影重塑、构图优化、适度艺术化形态过渡，但不改写真文物结构及身份。写 design.json（模板随 init 创建），确定视觉命题、色彩进程、留白、层次、材质、光源、摄影、声音、身份/结构连续性。制作关键帧候选，比较而非一稿直出。不能查看图像就标记待人工验收。
3. 导演：分镜从叙事目的出发，首尾帧/动作/转场/声画关系逐镜对应 timeline。先预演，用户批准再生成。
4. 生产：使用 finish.py/film.py 的保守调色、静帧运镜、字幕和多轨混音；生成式修复/超分/形变须实际借助外部工具，不能以文档冒充实现。以实际可用工具选 GPT Image、Flow、Seedance、代码、Blender、实拍或人工导入。生成前预算门控；逐镜记录模型、提示词、种子（若可用）、权利、参数及实际费用。结构错误先修关键帧而非反复抽视频。
5. 独立审查：运行 studio.py qa 和 review；审查者不得只复述创作理由。要求证据时间码、失败原因、修复动作。不能自动证明艺术原创性或文化事实。最终人工批准后 release。
6. 学习：使用 feedback 写入明确批准的接受/拒绝案例及适用范围；下次先读项目 feedback 和本地 .siran/preferences.jsonl，不将未经验证推断视为用户偏好。对立反馈并存，交创作者判断。

## 命令
```bash
python studio.py init projects/example
python studio.py reference reference.mp4 --out projects/example/reference
python studio.py design projects/example
python studio.py render projects/example
python studio.py qa projects/example
python studio.py review projects/example
python studio.py feedback projects/example
python studio.py release projects/example
```
无生成器时输出任务单与真实预演，不能声称完整电影已完成。基准创作见 benchmarks/README.md。

## 综合文旅品牌片
强制读取 docs/PREMIUM_PROMO.md、benchmarks/DATONG.md（大同任务），先核验自然/历史人文/美食/活态生活；策划跨主体视觉机制，先做 6–15 秒视觉样片，按真实素材候选筛选而非滤镜堆叠。填写 promo.json，用 gallery 供人工选择、check 进行内容与匹配剪辑证据检查。不得把普通街拍预演称为正式精品。缺生成器则停在已注明的样片/任务清单，不降级冒充成片。

## V3 城市形态与艺术化真实
旅游项目必须执行 CITY_DNA.md / ARTISTIC_REALISM.md；先原创形态候选、优质美术素材、再剪辑。城市形态不是 Claude 半圆模板，保护真实文化事实但允许美术化空间、形态过渡、光影与时间。独立 AI 素材优先，权利和披露单独审查。用 citycurve.py fit/check，填写实际 city_dna 和 rights；实片首中尾采点及人工审片后才可定稿。
