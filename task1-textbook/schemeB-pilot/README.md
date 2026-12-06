# 方案 B 小实验：直接作答 vs 写 WebPPL

用 `pilot/` 的 16 道题、同样三个模型，比较两种做法：

- **直接作答（direct）**：模型用文字一步步推理，不写代码，最后一行写 `FINAL ANSWER: <数字>`。
  数字是每题的"关键概率"（`problems.json` 里的 `question`）。和真值相差不超过 2%（最少 0.0005）算对。
- **写 WebPPL，带报错重试（repair）**：提示词和 `pilot/` 完全一样。程序跑不起来时（语法错误、运行时错误、
  没定义 `model`、超时、没有代码），把报错信息发回给模型让它改，最多再改 2 次。
  程序能跑但结果错的，**不给任何提示**（否则等于告诉它答案不对）。

两种做法都按关键概率判分，所以能直接比较。写 WebPPL 的程序另外也按 `pilot/` 的规则看整个分布对不对。

题目有三套，用 `--set` 选：

- `pilot`（默认）：`../pilot/` 的 16 道题。
- `hard`：`hard/` 里专门为方案 B 写的 10 道难题（2026-10-30），见下面"难题集"。
- `bench`：Task 1 的正式题库 `../build_problems/problem_set/`（主实验 154 道、E2 扫描 11 道、E4 44 道），默认只跑主实验，见下面 `--set bench`。

模型设置和 API key 都直接用 `../pilot/` 里的（`models.json`、`.env`），这个文件夹只放方案 B 的脚本、难题和结果。

## 文件

```
schemeB-pilot/
├── run_b.py         主脚本：调用模型、判分、出汇总
├── summarize_b.py   把结果整理成 summary.md
├── selftest_b.py    离线自检（不需要 API key）
└── hard/            难题集
    ├── problems.json    10 道题（字段和 pilot 的一样，level 统一记为 5）
    ├── reference/       每道题的 WebPPL 参考程序
    ├── truth.json       参考程序算出的标准答案（用 ../pilot/build_truth.py 生成）
    └── verify.py        用纯 Python 分数运算独立重算每道题，和 truth.json 逐项比对
```

## 运行（在本文件夹里）

```bash
python3 selftest_b.py
```

```bash
python3 run_b.py --samples 3 --temperature 1.0 --seed-run ../pilot/results/20261029-171104
```

- `--seed-run`：拿一次 `pilot/` 运行的程序当作"写 WebPPL"的第 1 次尝试（只有提示词和温度完全相同时才用），
  这样只有重试需要新调用。不加这个选项就从第 1 次开始全部重新调用。
- `--modes direct` 或 `--modes repair`：只跑一种做法。
- `--max-retries N`：报错后最多再改几次（默认 2）。
- `--resume`：接着最近一次运行继续，已完成的跳过，API 报错的重试。
- `--models`、`--problems`、`--samples`、`--temperature`、`--out` 和 `pilot/run_eval.py` 一样。
- 并发（12/04 加）：先跑 `python3 probe_concurrency.py`（不要和别的运行同时跑，约十几分钟，费用不到 $2），测出每个模型最多能同时接受多少个请求，写进 `concurrency.json`。`run_b.py` 每个模型（按模型 ID，同一家的思考关、开两份设置共用）从这个数开始并发；服务方回"请求太多"或"过载"（HTTP 429/529）时降一档（128、64、32、16、8、4、2、1），30 秒内最多降一次，每次降档打印出来并记进运行文件夹的 `concurrency_log.jsonl`。`concurrency.json` 里没有的模型用 `--jobs`；`--concurrency none` 让所有模型都用 `--jobs`。WebPPL 程序同时最多跑 CPU 核数个。
- 超时（12/04 加）：请求在模型设置的时限内没有回复，算一次失败的尝试，和跑不起来的程序一样最多再试 2 次、一共 3 次（直接作答也一样）；超时那次没有回复，下一次原样再问。3 次都不成功记为 `api_timeout`，算答错，续跑（`--resume`）不再重试；只有 `api_error` 会重试。`summary.md` 的"Calls until success"表列出每题平均调用几次、第几次才答对、出现过代码错误、超时、被截断的题数。
- `--samples-by-tier T1=1,T2=1,T3=3,T4=3`（12/04 加）：按题目的档定采样次数（`PLAN.md` 第 6 节：T3、T4 每题 3 次，T1、T2 每题 1 次），没列出的档用 `--samples`。E1 用它一次跑完，不用按档分两次跑。
- `--set hard`：用难题集。一个结果文件夹只能放一套题，续跑时题目集不一致会报错。
- `--set bench`：用 `../build_problems/problem_set` 的题库。题目带 `variant`（main、sweep、e4_original、e4_numbers），只跑 `--variants` 列出的几种，默认只跑 main（12/03 加）。题目自带的 `modes` 限定它跑哪些模式：E4 的 44 道只有 direct，没有参考程序。
- `--timeout`：每个程序最多跑几秒（默认 60）。难题集建议 120，因为写法笨一点的程序枚举量会大很多。

难题试测（2026-10-30）用的命令，每个模型配置单独一个进程、写进同一个文件夹，慢的模型不会拖住快的：

```bash
python3 run_b.py --set hard --models claude-sonnet-think --samples 3 --temperature 1.0 --timeout 120 --out results/<文件夹>
```

`--models` 换成 `claude-sonnet`、`deepseek-flash`、`deepseek-flash-think`、`qwen-flash`、`qwen-flash-think` 各跑一次。
开思考的三个配置见 `../pilot/README.md`。

结果在 `results/<年月日-时分秒>/`：`summary.md` 是汇总表（11/23 起含费用一节：按 `../prices.json` 换算的每题费用、每答对一题的费用、重试占比、思考开关对比；逐题明细在 `costs.csv`，每次调用记下开始时间 `called_at`），`direct/<模型>/` 和 `repair/<模型>/` 下是每次的完整记录
（提示词、模型原话、每次尝试的代码和判分、发回去的报错信息）。

## 难题集（hard/）

10 道题，都能精确枚举，答案都是一个具体的概率。分三类（`category` 字段冒号前的部分）：

| 类别 | 题目 | 难在哪 |
| --- | --- | --- |
| compute（计算量大） | H01 六种病五个症状、H02 隐马尔可夫、H06 硬币模型选择、H07 五次 blicket 实验、H10 工厂分层模型 | 要对几十到几百种情况求和 |
| nested（嵌套推理） | H03 只看到部分苹果的说话者、H04 区间教学（两层递归）、H09 三层捉迷藏 | 一个人推测另一个人怎么推测 |
| process（信息产生过程） | H05 青蛙随机游走、H08 五扇门 | 观测是怎么产生的要读准 |

每道题的标准答案有两份独立来源：WebPPL 参考程序（`truth.json`），以及 `verify.py` 里照题面直接写的 Python 分数运算。
两者在 10 道题上完全一致（差别小于 1e-14）。改题后要依次运行：

```bash
cd ../pilot && python3 build_truth.py ../schemeB-pilot/hard && cd ../schemeB-pilot
```

```bash
python3 -I hard/verify.py
```

```bash
python3 selftest_b.py
```

`verify.py` 里的解法是按题面写的，改了题面数字也要同步改它。

