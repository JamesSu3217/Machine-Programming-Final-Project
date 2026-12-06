"""Write the manual duplicate judgments (2026-11-15; pilot problems included since 2026-11-21) into
bench/selection/review.csv. Each listed candidate brings its whole automatic group along; a leading "=" takes
that candidate alone. A merge may carry a fourth item, the date of the judgment (default 11/15).
Pilot problems are ordinary candidates: they get review rows like everything else.
Rows whose note starts with "去重" are replaced on every run; other review rows are kept.
Run inside task1-textbook/ after `select_seeds.py pool`, then run `select_seeds.py draw`."""
import csv
import os
from collections import defaultdict

pool = {r["cand_id"]: r for r in csv.DictReader(open("bench/selection/pool.csv", encoding="utf-8"))}
members = defaultdict(list)
for r in pool.values():
    members[r["group"]].append(r["cand_id"])

MERGES = [
 ("dedupe:politeness", "problang 礼貌用语 RSA 模型（Yoon 等）及其变体：forestdb 加了 QUD/情绪唤起的版本、forestdb 的'调侃'作业（同一套 phi 加权的认知/社交效用，换成负的社交效用和 QUD）",
  ["problang:09-politeness.md:91", "problang:09-politeness.md:199", "forestdb:torabian-politeness-QUDs.md:167",
   "forestdb:2025-problang-teasing.md:464"]),
 ("dedupe:restaurant-gridworld", "agentmodels 餐馆网格世界里的最优 MDP 智能体：正向规划，以及由轨迹反推偏好、时间成本、softmax 噪声，是同一个模型的不同问题",
  ["agentmodels:3a-mdp.md:357", "agentmodels:4-reasoning-about-agents.md:77", "agentmodels:4-reasoning-about-agents.md:232",
   "agentmodels:4-reasoning-about-agents.md:321"]),
 ("dedupe:bandit-pomdp", "多臂老虎机里的最优 POMDP 智能体：正向模拟和反推信念与偏好",
  ["agentmodels:3c-pomdp.md:186", "agentmodels:4-reasoning-about-agents.md:698", "agentmodels:4-reasoning-about-agents.md:748"]),
 ("dedupe:myopic-bandit", "老虎机里的'只看眼前奖励'智能体：正向规划、信念更新和反推",
  ["agentmodels:5c-myopic.md:43", "agentmodels:5c-myopic.md:237", "agentmodels:5d-joint-inference.md:303"]),
 ("dedupe:hyperbolic-restaurant", "餐馆世界里的双曲贴现智能体（天真/老练）：实现和反推",
  ["agentmodels:5b-time-inconsistency.md:57", "agentmodels:5e-joint-inference.md:69"]),
 ("dedupe:pomdp-implementation", "通用 POMDP 智能体的实现（正文和附录完整版）",
  ["agentmodels:3c-pomdp.md:105", "agentmodels:3c-pomdp.md:664"]),
 ("dedupe:reference-game", "蓝方块/蓝圆/绿方块的指称游戏 RSA：字面听者、说话者、语用听者，probmods 和 problang 是同一个例子（forestdb 里加说话成本、假同源词的页面随自动分组一起并入）；problang BDA 附录用实验数据反推这个模型的 alpha 和成本，是同一模型的不同问题；forestdb overinf 的'vanilla'模型只是把物体换成大小/颜色（同页的'relaxed semantics'模型另算）",
  ["probmods:chapters/150-agents-as-programs.md:310", "problang:01-introduction.md:57", "problang:01-introduction.md:170",
   "problang:01-introduction.md:193", "problang:01-introduction.md:210",
   "problang:app-04-BDA.md:204", "problang:app-04-BDA.md:315", "problang:app-04-BDA.md:484", "=forestdb:overinf.md:25"]),
 ("dedupe:comparison-class", "比较类（comparison class）模型：forestdb kachakeche 把身高换成箱子重量、把比较类换成说话人身份，同一现象、同一结构",
  ["forestdb:2025-problang-comparison-class.md:269", "forestdb:kachakeche-comparison-class.md:449"]),
 ("dedupe:gs-gamblers-ruin", "G&S 12.2 节都是赌徒破产（每次赢输一元、两端吸收的随机游走），轮盘押红也是同一个模型",
  ["gs-12.2-03", "gs-12.2-07", "gs-12.2-09", "gs-12.2-11"]),
 ("dedupe:gs-birthday", "生日问题：n 个人（或总统的忌日）里至少两人同一天/同一个月，只是天数和人数不同",
  ["gs-3.1-04", "gs-3.1-17"]),
 ("dedupe:gs-sons-chain", "儿子上哪所大学/从事哪类职业由父亲决定的三状态马尔可夫链（例 11.6、11.7 和职业版），只是标签和数字不同",
  ["gs-11.1-04", "gs-11.1-05", "gs-11.1-11"]),
 ("dedupe:gs-coin-patterns", "反复抛硬币直到出现某个模式（如 HTH）：等待时间、Penney 游戏里哪个模式先出现，是同一个过程的不同问题",
  ["gs-11.2-28", "gs-11.2-30", "gs-11.2-36"]),
 ("dedupe:plurals", "复数谓词（集合/分配解读）模型：forestdb 页面自己说明是 problang 第 6 章模型的 WebPPL 版",
  ["problang:06-plurals.md:317", "forestdb:plural-predication-webppl.md:202"]),
 ("dedupe:generics", "类属句（generics）模型：先验、解释模型和加了程度形容词的扩展，以及 forestdb 里的同类页面",
  ["problang:07-generics.md:101", "problang:07-generics.md:223", "problang:07-generics.md:273", "problang:07-generics.md:576"]),
 ("dedupe:causal-power", "因果力（noisy-OR 的 causal power）模型：章节例子、练习和 Occam 一章比较 causal power 与 causal support 的答案",
  ["probmods:chapters/learning-as-conditional-inference.md:468", "probmods:exercises/learning-as-conditional-inference.md:156",
   "probmods:solutions/occams-razor.md:393"]),
 ("dedupe:barrels", "probmods 层级模型练习 2：桶、商店、城市逐层加层级（练习 2.1–2.4 和对应答案）",
  ["probmods:exercises/hierarchical-models.md:81", "probmods:exercises/hierarchical-models.md:107",
   "probmods:exercises/hierarchical-models.md:148", "probmods:solutions/hierarchical-models.md:86",
   "probmods:solutions/hierarchical-models.md:114", "probmods:solutions/hierarchical-models.md:161",
   "probmods:solutions/hierarchical-models.md:200"]),
 ("dedupe:shared-prototype-hierarchy", "几袋弹珠的共享原型层级模型（含'抽象的好处'和伪计数练习）：就是 H10（工厂和机器的离散层级模型）的出处",
  ["pilot:H10", "probmods:chapters/hierarchical-models.md:39", "probmods:chapters/hierarchical-models.md:145",
   "probmods:solutions/hierarchical-models.md:22"]),
 ("dedupe:coin-bias-grid", "由 20 次抛硬币里 15 次正面学硬币的偏向：H06（硬币偏向取离散网格）已经覆盖",
  ["pilot:H06", "probmods:chapters/bayesian-data-analysis.md:69"]),
 ("dedupe:tictactoe", "井字棋：状态转移演示和下棋智能体是同一个游戏",
  ["agentmodels:7-multi-agent.md:146", "agentmodels:7-multi-agent.md:244"]),
 ("dedupe:spector-rsa", "forestdb 同一页面里 Spector 词义不确定 RSA 模型的两个版本",
  ["forestdb:spector-rsa.md:15", "forestdb:spector-rsa.md:215"]),
 ("dedupe:term-answers", "problang 'Anne/Bob' 问答：字面听者和加了说话者知情程度的扩展版",
  ["problang:08-lexical-uncertainty.md:127", "problang:08-lexical-uncertainty.md:157"]),
 ("dedupe:hyperbole", "problang 水壶价格夸张（Kao 等）模型",
  ["problang:03-nonliteral.md:58", "problang:03-nonliteral.md:232"]),
 ("dedupe:quantifier-imprecision", "problang 数量词加感知误差（432 个物体）模型",
  ["problang:app-05-quantifiers.md:217", "problang:app-05-quantifiers.md:254"]),
 ("dedupe:scalar-implicature", "标量含义 some/all：就是 pilot P15 的出处模型",
  ["pilot:P15", "problang:02-pragmatics.md:57", "agentmodels:7-multi-agent.md:448"]),
 ("dedupe:partial-knowledge-implicature", "只看到部分苹果的说话者：就是 pilot H03 的出处模型",
  ["pilot:H03", "problang:02-pragmatics.md:258", "problang:02-pragmatics.md:337", "problang:02-pragmatics.md:508",
   "problang:02-pragmatics.md:645"]),
 ("dedupe:one-step-planning", "一步决策的'规划即推理'（选动作得到想要的结果）：P14 自动售货机模型里的智能体部分",
  ["pilot:P14", "probmods:chapters/150-agents-as-programs.md:120", "probmods:chapters/social-cognition.md:141",
   "probmods:chapters/social-cognition.md:358"]),
 ("dedupe:schelling-coordination", "Schelling 协调博弈：pilot H09（捉迷藏）就是由它改出来的",
  ["pilot:H09", "agentmodels:7-multi-agent.md:17", "agentmodels:7-multi-agent.md:38"]),
 ("dedupe:monty-hall", "Monty Hall：pilot H08 是它的变体",
  ["pilot:H08", "probmods:solutions/social-cognition.md:153", "gs-4.1-63"]),
 ("dedupe:cause-of-death", "死因推断（流行病学习题）：就是 pilot P03 的出处",
  ["pilot:P03", "probmods:solutions/conditional-dependence.md:16"]),
 ("dedupe:bob-smiles", "Bob 的微笑模型：就是 pilot P11 的出处",
  ["pilot:P11", "probmods:exercises/conditioning.md:124", "probmods:solutions/conditioning.md:300", "probmods:solutions/conditioning.md:333"]),
 ("dedupe:sprinklers", "洒水器和下雨（probmods 条件化练习 5）：练习答案和 pilot P01 是同一个模型（P01 的出处没有加引号，自动规则没并上）",
  ["pilot:P01", "probmods:solutions/conditioning.md:381"], "11/21"),
 ("dedupe:cough-intervention", "咳嗽模型上比较干预和条件化：和 pilot P13 是同一个知识点、同一类医学模型",
  ["pilot:P13", "probmods:solutions/conditioning.md:132"]),
]

REVIEW = "bench/selection/review.csv"
FIELDS = ["cand_id", "group", "category", "exclude", "note"]
rows, seen = [], set()
for group, note, ids, *date in MERGES:
    expanded = []
    for cid in ids:
        alone = cid.startswith("=")
        cid = cid.lstrip("=")
        assert cid in pool, cid
        for m in ([cid] if alone else members[pool[cid]["group"]]):
            if m not in expanded:
                expanded.append(m)
    for cid in expanded:
        if cid in seen:
            continue
        seen.add(cid)
        rows.append({"cand_id": cid, "group": group, "category": "", "exclude": "", "note": "去重 %s：%s" % ((date or ["11/15"])[0], note)})
other = [r for r in csv.DictReader(open(REVIEW, encoding="utf-8"))
         if not r["note"].startswith("去重")] if os.path.exists(REVIEW) else []
clash = sorted({r["cand_id"] for r in other} & seen)
assert not clash, "candidates with both a dedupe row and another review row: %s" % clash
with open(REVIEW, "w", newline="", encoding="utf-8") as f:
    w = csv.DictWriter(f, fieldnames=FIELDS)
    w.writeheader()
    w.writerows(rows + other)
print("dedupe rows:", len(rows), "merge groups:", len(MERGES), "other review rows kept:", len(other))
