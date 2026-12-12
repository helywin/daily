"""Small editorial vocabulary. Matches are retrieval cues, not citation claims."""

from datetime import date
import json
import re

# Each rule is (field, question, heading pattern, optional evidence pattern).
# Only a work's own title/section can place it on a branch. Recaps and lists
# of sources would otherwise connect unrelated projects from the same day.
RULES = {
    "rewrite": ("定位建图", "回环之后，哪些信息得跟着变？",
                r"回环纠正|回环后端|回环不只|Loop Closure 之后|回环修|子地图.*回环|回环.*子地图|回环.*拓扑|长期 LiDAR 地图.*Submap",
                r"(?:回环修正|回环纠正|loop closure).{0,30}(?:重建|重积分|重新融合|重新定位|形变|旧坐标)"),
    "loop": ("定位建图", "两处长得很像，怎么确认真的回来过？",
             r"回环(?:检测|几何|候选|识别|验证)|(?:筛选|拒绝|识别|匹配|核验)回环|地点识别|地点检索|重定位|场所识别|位置识别",
             r"回环候选|回环几何|几何核验|回环检测|重定位候选|全局描述子"),
    "degenerate": ("定位建图", "隧道和长走廊里，定位还靠得住吗？",
                   r"几何退化|弱纹理|走廊方向|隧道退化|退化.{0,8}(?:LIO|SLAM|定位|里程计)|退化方向",
                   r"(?:LiDAR|激光|几何|定位|观测|点云).{0,12}(?:退化方向|退化检测|退化场景|弱可观|长走廊|可观测性)"),
    "moving": ("定位建图", "周围的东西都在动，哪些点还能用？",
               r"动态点|动态物体|动态场景|动态环境|运动物体|动态目标|静态背景|动态分割",
               r"(?:去除|分割|过滤|剔除|抑制).{0,12}(?:动态点|运动物体|动态物体|动态目标)"),
    "scale": ("定位建图", "单目重建的尺度，从哪里来？",
              r"单目.*尺度|尺度.*(?:单目|漂移|位姿|锚定|回环|恢复)|公制尺度|米制尺度",
              r"(?:单目|视觉里程计|子地图).{0,38}(?:尺度漂移|尺度锚定|尺度恢复|真实尺度|公制尺度|度量尺度)"),
    "calibration": ("定位建图", "传感器不在同一时空，怎么对齐？",
                    r"外参|时间同步|硬件同步|时钟同步|时空标定|雷达.*标定|相机.*标定|在线标定|无靶标|时延标定",
                    r"(?:在线|联合|激光|相机).{0,10}(?:外参标定|时间偏移标定|时空标定)"),
    "dense": ("定位建图", "稠密地图如何边建边改？",
              r"稠密地图|稠密建图|高斯地图|3DGS.*SLAM|GS-SLAM|Splatting.*地图|地图重建|室内重建",
              r"(?:TSDF|稠密地图|高斯地图).{0,20}(?:融合|积分|更新|在线|修正|形变|建图)"),
    "mpc": ("规划控制", "控制周期很短，MPC 怎么算得完？",
            r"\b(?:N?MPC|MPPI|MPCs)\b|[μ-]MPC|模型预测控制|采样MPC|采样式控制",
            r"(?:MPC|MPPI).{0,22}(?:求解|采样|预测时域|控制频率|滚动优化)"),
    "obstacle": ("规划控制", "前路被挡住了，怎样绕行更安全？",
                 r"动态避障|避碰|动态障碍|人群导航|避障|绕障|防碰撞|拥挤.*(?:导航|走廊)",
                 r"(?:速度障碍|动态障碍物|人群运动).{0,22}(?:避碰|规划|避障|约束)"),
    "robust": ("规划控制", "跟踪误差会把轨迹带出安全范围吗？",
               r"安全走廊|跟踪误差|误差管|鲁棒规划|可达集|安全过滤|安全约束|控制屏障|约束违反|安全控制|\bCBF\b",
               r"控制屏障函数|鲁棒不变集|控制障碍函数|安全过滤器"),
    "navigate": ("规划控制", "没有完整地图，下一步往哪走？",
                 r"主动探索|自主探索|未知环境|前沿探索|拓扑规划|拓扑导航|主动回环|探索前沿|导航捷径|主动SLAM",
                 r"拓扑导航|前沿探索|探索前沿|Frontier 探索|主动建图"),
    "terrain": ("规划控制", "下一脚踩在哪里，机器人怎么看地形？",
                r"楼梯|高程图|落脚|地形感知|感知登梯|楼梯几何|可通行性|足端规划|复杂地形",
                r"(?:地形|高程图|楼梯|踏面).{0,20}(?:策略|落脚|足端|步态|机载|控制器)"),
    "vla": ("具身学习", "VLA 执行中途犯错，能怎样纠偏？",
            r"VLA.{0,24}(?:纠|失败|推理|延迟|执行|恢复|动作|改变|实时)|动作块|动作分块|动作延迟",
            r"(?:VLA|视觉语言动作).{0,20}(?:重规划|纠偏|失败恢复|动作分块|执行延迟)"),
    "touch": ("具身学习", "手指刚碰到物体，接下来怎么判断？",
              r"触觉|力觉|插接|灵巧手|接触力|指尖|接触状态|触感|抓取|接触丰富",
              r"(?:触觉|指尖).{0,22}(?:反馈|滑移|形变|传感器|力控|抓取)"),
    "demo": ("具身学习", "同样是示教，哪些动作值得学？",
             r"示教|模仿学习|遥操作|人类演示|示范数据|行为克隆|接管数据",
             r"(?:示教轨迹|示教数据|人类示范).{0,22}(?:训练|重定|筛选|策略|泛化)"),
    "sim": ("具身学习", "仿真里学会了，真机上为什么会失手？",
            r"sim.to.real|sim2real|仿真到真机|虚实迁移|迁移到真机|域随机化|真机迁移|仿真差距",
            r"域随机化|仿真到真机|sim.to.real.{0,15}(?:差距|迁移|部署|校准)"),
    "memory": ("AI 工程", "Agent 记住的旧信息，什么时候还可信？",
               r"(?:Agent|对话|上下文|检索|LLM|memory|MGMem|BRIDGE|MemOS).{0,26}(?:记忆|保留原始)|记忆.{0,12}(?:Agent|检索|对话|LLM)|Agent Memory|长程记忆",
               r"LongMemEval|对话记忆|长期记忆.{0,15}(?:召回|检索|上下文)"),
    "context": ("AI 工程", "上下文装不下，哪些信息该留下？",
                r"上下文|仓库索引|上下文压缩|冗余输出|命令输出|长任务|Token 消耗|KV Cache",
                r"上下文.{0,10}(?:压缩|截断|工程|预算|窗口|管理)"),
    "evaluation": ("AI 工程", "Agent 报告完成，怎么知道真的做对了？",
                   r"SpecMut|agentest|Agent.{0,20}(?:评测|评估|验证|测试|轨迹规则|验收|合规|审计)|测试.{0,15}(?:需求|Agent)|SWE.bench|可验证的代理|技能评估|OverclaimBench|Groundability",
                   r"(?:Coding Agent|Agent 执行).{0,24}(?:评测|验证|合规|测试集|失败案例)"),
    "retrieval": ("AI 工程", "资料检索到了，怎样选出有用的证据？",
                  r"RAG\b|混合检索|检索系统|检索器|检索记忆|重排模型|证据路由|检索增强|rerank|检索与生成|历史证据|检索召回",
                  r"(?:BM25|reranker|语义检索|证据路由).{0,30}(?:排序|检索|召回|证据|文档|Reader)"),
    "models": ("AI 工程", "模型放到设备上，算力和内存怎么分？",
               r"RK3588|端侧.{0,12}(?:模型|部署|推理|大模型)|(?<![a-z])NPU(?![a-z])|边缘推理|模型量化|推理加速|低比特|显存占用",
               r"(?:RK3588|NPU|Jetson).{0,20}(?:量化|推理|延迟|部署|吞吐量)"),
    "audio": ("AI 工程", "实时语音的等待发生在哪一环？",
              r"语音|实时音频|语音合成|TTS\b|音频模型",
              r"首包音频|语音合成|流式音频"),
}

# A branch name must be supported by a matching phrase in this very section.
LENSES = {
    "rewrite": [(r"重放历史点云|变形表面|形变表面", "体素表面"),
                (r"语义对象|语义记忆", "物体坐标"),
                (r"拓扑规划|像素回环", "路径连通性"),
                (r"尺度锚定", "子图尺度"), (r"Submap", "子图证据"),
                (r"流式重建|streaming reconstruction", "重建后端")],
    "memory": [(r"双时间|valid_at", "有效时间"), (r"混合检索", "混合检索"),
               (r"原始对话|对话原文", "保留原文"), (r"有效决策", "决策更新"),
               (r"对话摘要|短摘要", "摘要"), (r"记忆更新|记忆维护", "记忆维护")],
    "loop": [(r"声纳", "声纳"), (r"按需|次要传感器", "传感器选择"),
             (r"LiDAR|点云", "点云"), (r"图像|跨视角|视觉", "视觉"), (r"雷达", "雷达")],
    "mpc": [(r"快速适配|快慢|慢速更新", "双时间尺度"), (r"Koopman", "Koopman"),
            (r"热启动", "热启动"), (r"模仿学习|Imitation", "模仿学习"), (r"采样", "采样")],
    "vla": [(r"潜变量", "潜变量"), (r"世界模型", "世界模型"), (r"相对距离", "相对距离")],
    "context": [(r"线性聊天历史", "历史记录"), (r"无价值上下文", "上下文筛选"),
                (r"声明式配置", "声明式配置"), (r"命令输出", "命令输出")],
    "evaluation": [(r"修改需求|需求变异", "需求变异"), (r"执行轨迹|轨迹规则", "轨迹核查"),
                   (r"测试集|测试用例", "测试用例"), (r"泛化", "泛化测试")],
}
# A handful of editorial prompts for the first click. These are questions,
# never attributed to the papers as claims or fabricated measurements.
QUESTIONS = {
    "rewrite": "把同一段走廊的两次扫描对齐。墙面已经重合，机器人记住的杯子和通往它的路线还对得上吗？",
    "loop": "让机器人进入两条外观相同的走廊。哪一步能拦住错误的回环？",
    "memory": "撤回一条旧约定，再发起新任务。系统还能找到原文吗？它还会把旧约定当成有效指令吗？",
    "evaluation": "只改需求中的一个条件，保留原来的测试。哪些方法能发现测试已经不足以验收？",
    "mpc": "把控制周期缩短一半，先减少采样数、缩短预测时域，还是换个求解器？",
    "sim": "如果仿真和真机只能对齐一个量，先量执行时延、接触参数，还是传感器噪声？",
}

PATTERNS = {k: (re.compile(h, re.I), re.compile(b, re.I)) for k, (_, _, h, b) in RULES.items()}


def short_name(title):
    name = re.sub(r"^(?:\d+\. |组件\s*\d+\s*[｜|]\s*)", "", title)
    return re.split(r"[：｜]|: ", name, 1)[0].strip()


def classify(item_id, meta, heading, body, url):
    if not body or not (re.match(r"^\d+\. ", heading) or "：" in heading or ": " in heading):
        return {}, None
    sample = body[:900]
    same_field = []
    for key, (primary, secondary) in PATTERNS.items():
        title_hit = primary.search(heading)
        evidence = secondary.search(sample)
        if not (title_hit or evidence):
            continue
        if key in ("memory", "context", "retrieval", "evaluation") and re.search(
                r"机器人|导航|VLA|SLAM|感知|定位|语义地图|公制地图|真机|轨迹规划|机械臂|人形|世界模型", heading, re.I):
            continue
        if key == "context" and not re.search(r"Agent|大模型|LLM|Codex|Coding|prompt|对话|仓库|模型上下文|Token|Claude|GPT|压缩|代码", heading + sample[:320], re.I):
            continue
        if key == "moving" and not re.search(r"SLAM|里程计|定位|地图|建图|VINS|激光|点云|雷达|RGB-D", heading + sample[:360], re.I):
            continue
        if key == "models" and not title_hit and not re.search(
                r"(?:Jetson|RK3588|NPU).{0,34}(?:\d+\.?\d*\s*(?:ms|Hz|FPS|W)|量化(?:后|模型))", sample, re.I):
            continue
        score = (6 if title_hit else 0) + (2 if evidence else 0)
        if title_hit and key == "rewrite":
            score += 4
        if key == "evaluation" and re.search(r"验收|轨迹规则|需求|OverclaimBench", heading, re.I):
            score += 5
        same_field.append((key, score, title_hit or evidence))
    if not same_field:
        return {}, None
    same_field.sort(key=lambda row: -row[1])
    domain = RULES[same_field[0][0]][0]
    relevant = [row for row in same_field if RULES[row[0]][0] == domain][:3]
    tags = {k: score for k, score, _ in relevant}
    cues = {key: matched.group(0)[:24] for key, _, matched in relevant}
    lenses = {}
    for key in tags:
        for i, (pattern, label) in enumerate(LENSES.get(key, [])):
            if re.search(pattern, heading + " " + sample, re.I):
                lenses[key] = label
                if key == "rewrite" and i < 3:
                    tags[key] += 8
                break
    card = {"id": item_id, "date": meta["date"], "url": url, "title": heading,
            "label": short_name(heading), "cues": cues, "lenses": lenses}
    hint = meta.get("related")
    if isinstance(hint, dict) and all(isinstance(hint.get(k), str) and hint[k].strip()
                                     for k in ("work", "date", "peer", "note")):
        if hint["work"].casefold() == short_name(heading).casefold() and len(hint["note"]) <= 120:
            try:
                gap = (date.fromisoformat(meta["date"]) - date.fromisoformat(hint["date"])).days
            except ValueError:
                gap = 0
            if 0 < gap <= 30:
                card["hint"] = hint
    return tags, card


def publish_topics(db, affected, periods, out, save, period_days, epoch):
    """Materialize small entry points and linked, fixed-duration history pages."""
    folder = out / "g"
    catalog = []
    for key, (domain, question, *_) in RULES.items():
        if db.execute("SELECT 1 FROM membership WHERE topic=? LIMIT 1", (key,)).fetchone():
            catalog.append([key, domain, question, QUESTIONS.get(key, "")])
    save(folder / "index.js", catalog)

    def node(payload, key):
        card = json.loads(payload)
        hint = card.pop("hint", None)
        if hint:
            # Only one named, earlier work already on this same branch qualifies.
            target_day = (date.fromisoformat(hint["date"]) - epoch).days
            peers = [json.loads(row[0]) for row in db.execute(
                "SELECT payload FROM items WHERE day=?", (target_day,))]
            peers = [x for x in peers if key in x["cues"] and
                     x["label"].casefold() == hint["peer"].casefold()]
            if len(peers) == 1:
                peer = peers[0]
                card["related"] = [peer["label"], peer["url"], hint["note"]]
        return card

    for key in affected:
        def page_before(day):
            row = db.execute("SELECT day FROM membership WHERE topic=? AND day<? "
                             "ORDER BY day DESC LIMIT 1", (key, day)).fetchone()
            return row[0] // period_days if row else None

        def cards(condition, args):
            sql = ("SELECT i.payload FROM membership m JOIN items i ON i.id=m.id "
                   "WHERE m.topic=? " + condition)
            return [node(row[0], key) for row in db.execute(sql, (key, *args))]

        best = cards("ORDER BY m.score DESC, m.day DESC, m.id LIMIT 6", ())
        recent = cards("ORDER BY m.day DESC, m.id LIMIT 6", ())
        unique = {x["id"]: x for x in best + recent}
        has_more = db.execute("SELECT 1 FROM membership WHERE topic=? LIMIT 1 OFFSET ?",
                              (key, len(unique))).fetchone()
        save(folder / (key + ".js"), {"nodes": list(unique.values()),
                                     "older": page_before(10**7) if has_more else None})
        # Also repair the nearest later page when a period appears/disappears.
        touched = set(periods)
        for period in periods:
            row = db.execute("SELECT day FROM membership WHERE topic=? AND day>=? "
                             "ORDER BY day LIMIT 1", (key, (period + 1) * period_days)).fetchone()
            if row:
                touched.add(row[0] // period_days)
        for period in touched:
            start = period * period_days
            nodes = cards("AND m.day>=? AND m.day<? ORDER BY m.day DESC, m.id",
                          (start, start + period_days))
            save(folder / f"{key}-{period}.js", {"nodes": nodes, "older": page_before(start)})
