# 补充素材

用来构造更难题目的素材，2026-10-29 下载。仓库都是浅克隆（`--depth 1`），只用来阅读和改编，
不要在这里运行它们自带的脚本（`npm install`、`build.sh`、`jekyll` 等）。总共约 124 MB。

| 文件夹 | 内容 | 来源（分支 / 版本） | 语言 | 许可证 |
| --- | --- | --- | --- | --- |
| `agentmodels/` | *Modeling Agents with Probabilistic Programs*：MDP、POMDP、逆向规划、有限理性、多智能体 | github.com/agentmodels/agentmodels.org（gh-pages，4d9cc14） | WebPPL | 未声明，默认版权归作者 |
| `webppl-agents/` | agentmodels 用的网格世界 / 智能体库（运行那些代码要用） | github.com/agentmodels/webppl-agents（master，1058779） | WebPPL + JS | MIT |
| `problang/` | *Probabilistic Language Understanding*（problang.org 现行版）：各种 RSA 语用模型 | github.com/gscontras/probLang（gh-pages，430d8fb） | WebPPL | 未声明，默认版权归作者 |
| `problang-v2/` | 同一本书的新版，模型相同，改用 Python 的 `memo` 库（精确枚举） | github.com/stanford-soil/problang-v2（main，b872923） | Python / memo | CC BY-SA 4.0 |
| `forestdb/` | 生成模型库，214 个模型（其中 98 个 WebPPL、112 个 Church） | github.com/forestdb/forestdb.org（gh-pages，83edc90） | WebPPL / Church | 网站代码 MIT；`models/` 里的旧模型版权归各自作者，新投稿为 CC BY 4.0（文字）+ MIT（代码） |
| `probmods-v1/` | probmods 第 1 版（Church） | github.com/probmods/chapters（master，c2e4dbc） | Church | 未声明，默认版权归作者 |
| `grinstead-snell/prob.pdf` | Grinstead & Snell, *Introduction to Probability*（第 2 版，518 页） | math.dartmouth.edu/~prob/prob/prob.pdf | 文字与习题 | GNU FDL，可以改编 |
| `bnlearn/*.bif` | 离散贝叶斯网络：asia、cancer、earthquake、sachs、survey（小）；alarm、child、insurance（中） | bnlearn.com/bnrepository | BIF 格式 | 页面为 CC BY-SA；网络本身出自各篇论文，引用原文 |

"未声明"的素材在课程项目里改写后使用、注明出处一般没问题；如果以后要公开发布题库，最好只用改写过的题，
或者先问作者。probmods 第 2 版（项目里的 `probmods2/`）也没有声明许可证，情况相同。

## 可用代码块统计

口径和 probmods 第 2 版的统计一样：只含离散变量 = 没有 gaussian、beta、uniform 等连续分布；
嵌套推理 = 代码块里有 2 个以上 `Infer`（Church 是 query），或有函数返回 `Infer`。
不写 `method` 的 `Infer` 在离散模型上会精确枚举（已用 WebPPL 0.9.15 验证），所以"只含离散变量"的代码都能精确判分，
只要状态空间不太大。

| 来源 | 调用推理的代码块 | 只含离散变量 | 离散且含嵌套推理 |
| --- | --- | --- | --- |
| probmods 第 2 版（对照，章节+练习+答案） | 350 | 197 | 62 |
| agentmodels | 74 | 70 | 48 |
| problang（WebPPL 版） | 81 | 67 | 45 |
| forestdb 的 WebPPL 模型 | 326 | 269 | 194 |
| forestdb 的 Church 模型 | 109 | 94 | 67 |
| probmods 第 1 版（Church） | 134 | 94 | 24 |
| problang-v2 | 58 个 `@memo` 模型 | 全部离散 | 大部分 |

这些是粗略数字：同一模型的逐步变体会被重复计数。forestdb 的 WebPPL 模型里 71 个属于"语言与语用"类，
很多是课程学生作业，质量参差；problang 和 probmods 第 2 版的 social-cognition 章有重叠
（例如标量含义），agentmodels 和 probmods 第 2 版的 agents-as-programs、sequential-decisions 两章也有重叠。
Church 代码要翻译成 WebPPL 才能用。
