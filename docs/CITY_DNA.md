# V3.0 一城一形｜City Morphology DNA

## 核心原则
一城一形，一城一韵。自然、人文、饮食、活态生活的形态关联构成独立的电影语言；不复制 Claude 的固定半圆，也不把城市标识直接叠在画面上。真实原型用于研究、识别和保护文化事实；最终画面以艺术表达、原创性、商业广告级美术为优先，允许艺术化真实。必须区分纪录画面与艺术演绎。

## 创作步骤
1. 城市研究：从自然地貌、建筑/文物、地方美食、生活与工艺四类搜集具体原型和可核验出处。每类说明天然轮廓如何关联，不把猜测当官方城市符号。
2. 从至少三个真正不同的形态候选中选一个，记录城市独特性、参考对照和淘汰原因。允许开口曲线、折线、回环、S 形或不对称轮廓；闭合轮廓用起终点明确的连续路径表示。曲线可以分段采样，不用强制贝塞尔。坐标为 [x,y]，0–1；沿同一方向标注，3–128 点。人工先批准。使用 city_dna.json。
3. 从主体中选择自然存在的匹配形态。美术设计、AI独立生成、实拍、3D、原创程序合成皆可。参考资料不等于可使用素材。初始候选优先比较构图、形状、光影与商业摄影质感；不要为曲线硬扭文物或食物结构。
4. 先静帧精确取景，再做视频：在 timeline.shots 中用 curve_frame:{source:[[...]],target:[[...]]}；只适用于 fit=cover 的静帧，不与 motion/frame_anchor 共用。source 为实际源图轮廓，target 为选定城市形态。引擎使用弧长等距重采样、统一倍率缩放和平移裁切搜索（1–1.6倍），不拉伸、不旋转、不形变。不可行则重选构图/候选。动态片段须先制作已取景视频，在 entry_points/exit_points 标注可见轮廓。
5. 每个镜头在 city_dna.shots 中使用 id、mode:follow/break、reason；follow 需要 feature 及 source_points（静帧）或 entry_points/exit_points（视频）。允许有意打破形态用于情绪释放。初始最低要求：形态贯穿≥70%片长，各地域内容类别≥50%时长。不是每帧必须有同一条线。
6. 技术检测：33 点弧长重采样；按画面对角线归一化的位置 RMSE≤3.5%，最大偏差≤8.5%；粗段切线平均方向差≤25°、转角平均差≤30°。这些是启发式工程阈值，不是客观美学指标。比较允许方向一致的真实形态，不能用编造的点冒充观察。
7. 实片 QA 从最终视频逐个 follow 镜头提取首、中、尾代表帧，记录哈希。review.json.city_curve_review 对每张实际帧填写 shot/index/points/evidence，重新计算。保留 V2.2 实际匹配剪点锚点复验。最终人审必须确认全片自然连续，检测样本之间的运动、闪烁、结构和轮廓是否异常。几何门槛通过不意味着艺术优秀。

## 命令
```bash
python studio.py init projects/datong
python citycurve.py fit source.json target.json --source-size 1920 1080 --output-size 1920 1080
python citycurve.py check projects/datong
python promo.py gallery projects/datong
python studio.py render projects/datong
python studio.py qa projects/datong
```
citycurve.py fit 输出合法缩放、裁切、投影坐标与误差。source.json / target.json 是人工观察得到的点列表。独立 fit 不需要第三方依赖。当前实现不是自动语义轮廓检测、聚类、城市识别、AI图像生成或自动剪辑排序；候选设计、主体识别、采点及视觉选择由 Codex 与人完成。

## 大同试验
《大同·造化之弧》可比较山岳轮廓、不对称石刻曲线、具有回环的手工形态。候选必须研究真实当地火山/土林/恒山、石窟衣纹、刀削面和地方工艺等形态，不能事先断言它们都符合某条固定曲线。最终曲线经实际候选和创作者选择决定。尚未批准或生成实片。
