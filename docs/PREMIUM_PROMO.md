# V2.2 高端目的地品牌影片｜制作规范

用户真实回归反馈：V2.1《大同，抬头见》60 秒预演虽有字幕、无旁白及真实建筑，却仍接近景点实拍拼接。自然、饮食、活态文化不足，画面缺乏广告美术。不能把 1080p、真实素材、通过技术检测或漂亮片名等同于高质量成片。

## 借鉴 Claude 发布片与 zahT3/China 的方法，而非抄画面
来源：[Claude Opus 5.5 发布片](https://x.com/claudeai/status/2102435511222890900)；[China 教程](https://github.com/zahT3/china/blob/main/教程.md)；[China 通用工作流](https://github.com/zahT3/china/blob/main/通用工作流.md)。上游作者记录：24 秒/36 镜，弧顶归一化取景，206 候选人工筛选；静帧、生成视频、程序动画和三维混合。不是每条片都复制 50.5% 弧线、36 镜或全部硬切。学习其跨素材的视觉语法、强构图、留白、色彩/明暗反差、节奏、精炼文字和候选筛选。不得使用上游成片、音乐、截图作为商用素材。上述数字为上游记录，非本项目复测。

## 七个不可绕过的制作步骤
1. 定义观众为何想去：目的地特色不是景点列表。研究自然风光、历史与人文、地方饮食、活态文化/生活；核查具体地方原型与来源。另有现代生活、夜游等按需要添加。
2. 确定全片的一个原创视觉机制（例如纹理、手势、轮廓、尺度、动作、色彩的转换），不是把同一特效盖到所有照片上。分析至少两部优秀广告参考片的视觉结构，记录有证据的规律和不适用之处。
3. 先做 6–15 秒真实视觉样片并获创作者确认。设计至少 3 个主视觉英雄镜头，至少 2 个实际使用 AI 美化、AI 生成、程序、3D 或合成资产。原始摄影只是候选，拒绝普通游客视角、平庸光线与拥挤背景。可用 GPT Image、Flow 等实际可用工具，按实物参考重建高级摄影条件；无生成工具或未获费用批准就交付明确标识的低成本样片和待办，不能用街拍顶替正式英雄镜头。
4. 美术候选先于动态生成：每个镜头至少 2 个实际视觉候选，英雄镜头至少 3 个（不同构图/光影/拍摄方式，不只是滤镜）；用 promo.py gallery 输出本地对照页。静帧、生成视频与可控动画混用。批准选择后才制作动态；用真正的摄影质感、构图、材质、环境、光影和局部细节评判。
5. 从大全景到微距，从静物到真实动作，从自然到人与食物。匹配剪辑用主体自有形状连接，不强行扭曲文物；用实际剪点两侧画面标注锚点，必要时改裁切或重生首帧。其他切点允许有意识的反差、动作、叙事与留白。
6. 无旁白为默认。字幕是节制的品牌文案；不堆砌地点说明，不每镜强制文字。声音以旋律、材质动作、环境与情绪发展组织；有意识地留白，片名与音乐释放呼应。不能仅凭峰值指标评价听感。
7. 实片独立评审：内容覆盖、英雄镜头艺术质量、切点连接、参考标准对照、旅游吸引力；未通过任何一项不得正式发布。人工看完整片，不允许 Agent 自签审核。

## 可执行门槛（全域综合文旅宣传；非单景点专片）
30 秒以上：自然风光≥12%，历史人文≥15%，美食≥12%，活态文化/生活≥12%，以时间轴唯一主类别计算，不重复计数；自然、人文、美食各至少 2 个不同具体主体，生活至少 1 个；单一主体连续占比≤22%。这些是初始防漏项下限，不是艺术配方；不需要均匀配额或固定镜头数量。30 秒以下四类均应出现。若委托明确为单景点专项片，单独立项并使用相应非全域流程，禁止以专项片冒充综合目的地片。

promo.json 的 shots 与 timeline 同 ID/顺序：category（nature/heritage/food/living_culture/other）、subject、local_evidence、visual_design、narrative_function、motion_reason、source_rights、method（photography/ai_retouch/ai_generated/procedural/3d/composite）、shot_size（macro/close/medium/wide/aerial）、hero、production_task、protected_features、candidates（file/treatment/decision/reason）。每镜选中的文件必须就是实际 timeline 素材。候选必须真实存在、可解码；选择及样片批准由人填写。不同标签不能证明真实内容，须人工核对。gallery 只显示首帧，视频必须正常观看。

cuts 为相邻镜头列表：from/to/type（match/contrast/action/narrative/breath）/reason。match 另填 feature、out_frame/in_frame（实际剪点截图）、out_anchor/in_anchor（人工标注归一化[x,y]），默认最大跳跃 4.5% 的归一化距离；该阈值只对选择的锚点适用，不是所有剪点的审美规则。几何测量不证明两条线本身形状相同。当前未实现自动轮廓识别、AI 调色、生成模型调用或自动艺术判断。

命令：python studio.py init projects/datong；填 promo.json 后 python promo.py gallery projects/datong；python promo.py check projects/datong；python studio.py render projects/datong。正式旅游 profile 自动要求这些数据并将样片、候选素材、剪点帧及 promo.json 纳入指纹。通过仅代表门控与证据完整；艺术是否优秀由创作者判断。

## 实际画面取景和剪点复验
静帧可在 timeline.shots 中使用 frame_anchor: {source:[.55,.5],target:[.5,.5],zoom:1.25}，以实际源图标注的点，通过保持比例的缩放与裁切对齐目标点，不扭曲真实结构；仅限 cover 静帧且不可与 motion 同时使用。无可行取景时拒绝渲染，不以拉伸弥补。候选不能只复制字节完全相同的文件；ai_retouch 必须有 V2.1 enhancement 原图与加工记录。正式 QA 会从实际渲染视频提取匹配剪点前后两帧至 output/cutframes，记录 SHA-256。人工在 review.json.actual_match_review 逐项填 from/to/out_anchor/in_anchor/evidence，按实际输出复验 4.5% 锚点阈值；不可沿用预演截图假装实际帧。该方法基于人工标注，不是自动图像识别。

## V3 继承关系
本规范的内容覆盖、候选和样片仍有效；城市形态、原创版权、艺术重构及其额外门控以 CITY_DNA.md 和 ARTISTIC_REALISM.md 为准。单点锚定只是辅助，城市形态使用多点轮廓拟合。
