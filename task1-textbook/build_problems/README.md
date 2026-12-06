# build_problems — 从种子到题目

Task 1 出题阶段的全部代码和产物，和挑种子的 `../bench/` 分开。流程和规则见 `../docs/CONSTRUCTION_PLAN.md` 第 5 节。最终做法的完整说明（写 report 用）见 `../docs/PROBLEM_CONSTRUCTION.md`。

## 一个种子怎么做（在 `task1-textbook/` 里运行）

1. Claude 照 `../bench/seeds/<seed>.md` 写三个文件：
   - `facts/<seed>.json`：事实表，即题目内容的全部条目。数字用占位符，格式说明在 `tools/facts.py` 开头。
   - `reference/<seed>.wppl`：WebPPL 参考程序，数字从 `PARAMS` 读。
   - `verify/<seed>.py`：Python 精确分数解，`solve(params)` 返回整个分布。
2. 依次运行：

```bash
python3 -I build_problems/tools/facts.py check S07
```

```bash
python3 -I build_problems/tools/draw_numbers.py S07
```

```bash
python3 -I build_problems/tools/story.py factcheck S07
```

```bash
python3 -I build_problems/tools/story.py write S07
```

```bash
python3 -I build_problems/tools/answers.py S07
```

```bash
python3 -I build_problems/tools/assemble.py
```

- `draw_numbers.py`：按规则随机选新数字，并检查答案的变化。只违反自身规则（等于原数、含 0.5）的参数单独重抽；违反联合约束或答案变化规则的整组重抽。
- 答案不能靠猜（12/04 起）：0、0.5、1、被问事件的先验（去掉 `model` 里的观察后的答案）、均匀猜测、已知的长期值（S56），落在判分误差 max(0.0005, 2%) 以内就不合规。`draw_numbers.py` 每抽一组数都用 `tools/guesses.py` 检查；查已入库的题：`python3 -I build_problems/tools/guesses.py check all`（约 1 分钟，不调用模型）。
- `story.py factcheck`：写手拿事实表和出处原文对照。有问题由 Claude 改事实表后再跑，最多 3 轮。
- `story.py write`：写手写故事，两个检查模型对照事实表核对，最多 3 轮，仍不过就交给 Yibo。每轮先由脚本做数字检查：事实表里的每个数（填好数字后）都要出现在题面里，防止写手漏写或抄错数；整数写成阿拉伯数字或英文单词都算（12/01 起，如 "Five students"）。只因数字检查停下的题，可以 `story.py write <题> --recheck` 保留最后一版题面、从第 1 轮重查。检查模型必须逐条回复：每条事实、问题和返回格式各一项，引用题面里说它的句子，标 same / differs / missing；少一项算格式错误重问，标了 differs 或 missing 的都算问题（11/28 起）。
- 写故事这一步记两个提示词指纹：写手用的和检查模型用的。只改了检查模型的提示词时，已写好的故事保留，作为第 1 轮重新检查（`story_result.json` 的 `story_v1_from` 记下它原来在哪个 `superseded_` 目录）；改了写手的提示词或事实表，才重写故事。
- 检查通过只对当时那版事实表（含数字和返回格式）有效。事实表之后再改（比如重新选数字），再跑这两步时，旧的检查记录会移到 `check/<种子>/superseded_<时间>/`（附 `why.txt` 说明原因），然后从第 1 轮重新查；`assemble.py` 也只收为当前事实表做完各步的题。
- `answers.py`：WebPPL 和 Python 两份答案必须一致；同时量出题目大小并定档：基础档按结构特征分 T1/T2，难题档手算量达到 `config.json` 里 `t4_line` 的进 T4（11/24 定为三类都是 300），否则进 T3。
- `assemble.py`：把各步都完成的题汇总到 `problem_set/`，并列出其余的题还差什么。

- 提示词也算在内：每次核对和写题面都记下所用提示词的指纹，提示词改过之后，之前通过的核对同样算作过期，重新跑。所以题目集合里的题都经过同一版提示词。

查看进度：`python3 -I build_problems/tools/story.py status`。

调用被拒（HTTP 429）时：每分钟的限速，工具等 1 分钟、2 分钟……再试，不算作一次尝试；每天的额度用完（Gemini 免费层每个模型每天 20 次），工具立刻停下并报出还要多久恢复，等恢复后重跑同一条命令即可。

## 事实表里的几个可选字段（格式全文在 `tools/facts.py` 开头）

- `number_rules.order`：要保持原题大小顺序的成对概率；`number_rules.constraints`：牵涉几个参数的条件；`number_rules.source_answer`：原题规模太大、没法枚举时，直接写原题的关键答案（附 `source_answer_note` 说明怎么算的）。
- `query`、`knobs` 里可以写 `{参数}` 占位符，比如关键答案"乘客都在不同楼层"写成 `v === {passengers}`，手算量写成 `"{floors} ** {passengers}"`。
- 放大时新加的数：`"original": null`。
- `knobs_note`：手算量是怎么数出来的。

## bnlearn 种子（S41、S44、S60、S61、S70、S72、S76）

不用 Claude 手写事实表、参考程序和 Python 解，由脚本从网络文件生成：

```bash
python3 -I build_problems/tools/bif.py info S44
```

```bash
python3 -I build_problems/tools/bif.py make S44
```

之后和其他种子一样，从 `draw_numbers.py` 往下跑。规则（11/23 Yibo 定，详见 `../docs/CONSTRUCTION_PLAN.md` 第 5 节"bnlearn 种子"）：

- 观察所有末端变量（没有子节点），问一个起点变量（没有父节点）取某个值的概率；问哪个、观察值是什么都由固定随机种子抽。
- 不影响答案的观察不放进题目（12/04）：和被问变量 d 分离（给定其他观察）的末端不观察。难题种子抽到的起点变量这样到不了 T3/T4 线时，在能到线的起点变量里重抽（随机流 `bif-question-redraw`），都到不了就取手算量最大的：S44 改问 PKC（243，T3），S61 改问 DISCONNECT（41,472，T4）；其余网络不变。
- 含 1 的概率表行原样保留，原表里的 0 保持为 0，其余重抽。
- 写手和检查模型看不到概率表；写手在问题前写一行 `[TABLES]`，`story.py` 把它换成脚本生成的表格。`stories/<seed>.json` 的 `problem` 是插好表格的全文，`problem_written` 是写手写的原文。
- 观察全部末端变量会超过 2^22 条枚举路径的网络（insurance S60、alarm S61）按 11/28 定的规则裁剪：末端变量用固定随机种子排好顺序，被问变量的后代在前，一个一个加进观察，加进来会超限的跳过、接着试下一个；题目只留被问变量、被观察变量和它们的祖先，网络和概率表不改。结果：S60 观察 4 个末端、15 个变量；S61 观察 7 个末端、20 个变量；都是 T4。不需要裁剪的网络，抽出的题目和以前完全一样。
- `--query`、`--evidence` 只用于测试，这样做出的事实表会被 `facts.py check` 拒收。
- 取值名里有数字的（child 的 `<5`、`5-12`），事实表用 `labels` 字段列出，数字检查会跳过它们。

## 每个种子的第二个实例（77×2，11/30 Yibo 定）

第二个实例编号 `<种子>-2`（如 `S23-2`），文件和第一个实例并排放；写手、检查模型和目标档在 `assignments.csv` 里各占一行（`instance` 列）。规则见 `../docs/CONSTRUCTION_PLAN.md` 第 5 节"每个种子的第二个实例"。起始文件：

```bash
python3 -I build_problems/tools/instance2.py copy S03 --redraw
```

```bash
python3 -I build_problems/tools/instance2.py copy S23
```

- `--redraw`（基础档，以及大小不能动的难题种子）：结构不变，数字清空后由 `draw_numbers.py` 全部重抽；整组数字不能和第一个实例完全相同，关键答案和第一个实例的也要相差至少 20%。
- 不加 `--redraw`（难题档）：数字沿用第一个实例，Claude 再按规则改大小、删掉用不到的数、把新加的数设为空，然后 `draw_numbers.py` 只抽新加的数。
- bnlearn 难题网络用 `bif.py make S44-2`。
- 之后和第一个实例一样跑 `facts.py check`、`draw_numbers.py`、`story.py factcheck`、`story.py write`、`answers.py`、`assemble.py`。

## E2 扫描实例（12/01）

每类挑 1 个种子，在两个主实验实例之外再做几个大小（`S69-4`、`S55-3` 等），登记在 `sweeps.json`（附计划档位），`assign.py` 据此在 `assignments.csv` 里加 `variant` 为 `sweep` 的行；起始文件用 `instance2.py copy <seed> --as <实例>`。`problem_set/problems.json` 里它们的 `variant` 是 `sweep`，主实验只用 `main`。选种和大小的规则见 `../docs/CONSTRUCTION_PLAN.md` 第 5 节"E2 难度扫描"。

## E4 版本（12/03）

基础档里有教材原文的 22 个种子（`seeds.csv` 的 `e4` 列），每个加两道题，只跑直接作答：`<种子>-e4o` 是教材原文版（教材那一小节的文字和代码原样照搬，代码后讲结果的文字去掉，后面补一句和主实验版相同的问题），`<种子>-e4n` 是只改数字版（同样的文字，能对上的数换成第一个实例的数）。规则见 `../docs/CONSTRUCTION_PLAN.md` 第 5 节"E4 子集"。

- Claude 写 `e4/<种子>.json`：出处、原文（G\&S 另存 PDF 提取的原样 `pdf_raw`）、问题、替换清单（每处 `old` → `new`，不只改数字的写 `why`）、没换的数和原因（`unmapped`）、算答案的方法（教材代码、参考程序或公式，可以几种一起，必须一致）、说明。格式全文在 `tools/e4.py` 开头。
- 检查并算答案（不调用模型）：

```bash
python3 -I build_problems/tools/e4.py check all
```

- 结果在 `e4/answers/<种子>.json`；`e4.py status` 看哪些还没做或过期。`assemble.py` 只收检查通过、而且比 `e4/<种子>.json` 新的；在 `problems.json` 里 `variant` 是 `e4_original` / `e4_numbers`，`modes` 只有 `direct`，`reference` 为空。
- `schemeB-pilot/run_b.py --set bench` 默认只跑 `variant` 为 `main` 的题，`--variants main,sweep,e4_original,e4_numbers` 选别的；题目自带的 `modes` 限定它跑哪些模式。

## 其他文件

- `config.json`：固定随机种子、思考设置、每轮次数上限、选数字规则。
- `assignments.csv`：每个种子的写手、两个检查模型、目标档（`tools/assign.py` 生成，不要手改）。
- `prompts/`：写手和检查模型的提示。
- `check/<seed>/`：每一次核对调用的提示、回复和结论。
- `logs/calls.jsonl`：每次调用的 token、缓存 token、思考 token 和费用（价格表 `../prices.json`，换算在 `../pilot/costs.py`）。`logs/check.csv`：每次核对的结论。
- `tools/bif.py`、`tools/bn_exact.py`：bnlearn 种子的生成和精确解（见上）。
- `tools/check_models.py`：给 6 个模型各发一句极短的请求，测连通，不打印 key。
- 模型配置在 `../pilot/models.json`；key 在 `final project/.env`。
