# V2.0 制作流程

G0 项目任务书 -> G1 三种机制、淘汰证据与选定方向 -> G2 Visual Bible 和关键帧评审 -> G3 分镜及低成本预演 -> G4 素材生产、混合渲染 -> G5 技术 QA 与独立人工艺术审核 -> G6 定稿及反馈。

每关保留实际产物、决策、版本和成本；艺术与技术分别验收。人工确认是外部决策，不是 Agent 可以自行填写的状态。详见 AGENTS.md、ART_CHARTER.md、VISUAL_BIBLE.md、REVIEW_PROTOCOL.md。

项目目录由 studio.py init 创建：brief.md、design.json、timeline.json、review.json、feedback.json、review.md、assets、output、versions。reference 命令输出候选剪点和关键帧；结合人审决定构图、色彩与运动规律。分析不复制受保护原素材。design 检查字段完整性及分镜 ID，不评判内容真伪。

生成与剪辑前先做低成本候选筛选。按实际能力采用静帧、实拍、代码动画、三维或生成视频；收费前批准报价。记录每镜素材、权利、提示词、参数、实际费用。使用 studio.py render 绑定输入和预览哈希，QA 读取 render.json。预览不等于正式片。修正后保留版本并重新运行 QA、人工审查。不得把未核验项目标作完成。
