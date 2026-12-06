# 题源盘点（2026-11-15）

目的：估计 probmods 和 `../materials/` 最多能造出多少道"能精确判分"的题。
做法是把每本书的 WebPPL 代码块全部抽出来，用 WebPPL 0.9.15 各跑两遍：一遍按原样跑，一遍把所有 `Infer` 强制改成精确枚举。
`viz` 调用和 `editor.put` 换成空函数，每次限时 30 秒。

## 结果

| 来源 | 代码块 | 调用推理、可运行的块 | 能精确枚举的块 | 去掉完全重复的 | 相似变体合并后的"模型族" |
| --- | --- | --- | --- | --- | --- |
| probmods 第 2 版（章节 + 练习 + 答案） | 632 | 365 | 147 | 134 | 66 |
| problang（WebPPL 版） | 131 | 81 | 74 | 74 | 49 |
| agentmodels（加载 webppl-agents 库，库内部用精确枚举） | 122 | 约 70 | 55 | 55 | 40 |
| forestdb 的 98 个 WebPPL 模型 | 554 | 316 | 294 | 272 | 124（其中 120 个是"语言与语用"类） |

probmods 里不能精确枚举的块：139 个用了连续分布或无限支撑，包括 13 个推理算法演示族；55 个依赖前面的代码块、外部数据，或是带 `...` 的练习骨架；8 个枚举超时；另有 12 个用 agents 库的块按原样能跑。

"模型族"是用启发式合并的：同一个模型的逐步改写（改观测、改问题）算一族。合并规则在 `analyze.py` 里，结果只是粗略数字，选题时要人工复核。

## 文件

- `inventory/<来源>_blocks.jsonl`：每个代码块一行，内容包括出处（文件、行号、小节标题）、代码、特征（嵌套推理、`mem`、连续分布……），以及两遍运行的结果。
- `inventory/<来源>_families.csv`：能精确枚举的模型族，每族一行，给出第一块的出处。选题从这里开始。
- `survey_any.py`：抽取代码块并运行。`rerun.py`：修正 `Infer({model: f})` 写法的识别，再给用 agents 库的块重跑。`analyze.py`：分类和合并。
- `agents_prelude.wppl`：webppl-agents 的 `.wppl` 源文件拼在一起（不含可视化部分），作为 agentmodels 代码的前缀。

重跑 probmods（在 `task1-textbook/` 里执行）：

```bash
python3 -I survey/survey_any.py pilot/node_modules/.bin/webppl /tmp/probmods2_blocks.jsonl - chapters=probmods2/chapters exercises=probmods2/exercises solutions=probmods2/solutions
```

```bash
python3 -I survey/rerun.py pilot/node_modules/.bin/webppl /tmp/probmods2_blocks.jsonl survey/agents_prelude.wppl
```

```bash
python3 -I survey/analyze.py /tmp/probmods2_blocks.jsonl --families /tmp/probmods2_families.csv
```
