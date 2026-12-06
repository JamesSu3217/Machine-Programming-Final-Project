# WebPPL 试测小题集（pilot）

这是**方案 A（教材基准）的缩小版**：用 16 道从 probmods 教材改编的概率推理题，测 Claude Sonnet 5.5、
DeepSeek V4.1 Flash、Qwen 3.8 Flash 三个模型把自然语言题目翻译成 WebPPL 程序的能力，也就是它们在这些题上的准确率。

做法：模型只写 WebPPL 程序，不自己算答案。我们用精确枚举运行它的程序，把输出分布和标准答案比较。
代码写法不同没关系，只要分布一致就算对。

目的是**校准难度**：看三个模型在这 16 道题上大概能拿多少分、错在哪里，再决定正式题库要不要加难、
要不要加扰动版。这里不比较"直接作答 vs 写程序"（那是方案 B 的事）。

## 文件结构

```
pilot/
├── README.md            本文件
├── setup.sh             一次性配置：安装 WebPPL 并自检
├── package.json         WebPPL 版本（0.9.15）
├── .env.example         API key 模板（复制成 .env 再填）
├── models.json          要测的模型：名称、接口地址、模型 ID
├── run_eval.py          主脚本：调用模型、判分、出汇总表
├── grader.py            判分器：精确枚举 + 分布比较；从回复里抽代码
├── providers.py         调用 Anthropic / OpenAI 兼容接口（只用 Python 标准库）
├── costs.py             把一次调用的 token 按 ../prices.json 换算成美元（出题和 scheme B 评测共用）
├── prompts.py           提示词
├── summarize.py         把结果整理成 summary.md / summary.csv
├── build_truth.py       重新计算标准答案（改题后运行）
├── selftest.py          自检（不需要 API key）
└── problems/
    ├── problems.json    题目：题面、返回格式要求、关键概率
    ├── truth.json       标准答案：每题的精确分布和关键概率
    ├── reference/       每题的参考 WebPPL 程序（P01.wppl … P16.wppl）
    └── variants/
        └── scenario.json  同样 16 道题的"情境"版题面（见下文"题面变体"）
```

## 一、一次性配置（Mac）

1. 安装 Node.js：终端里运行 `brew install node`，或者到 https://nodejs.org 下载安装包。
2. 确认有 Python 3（终端运行 `python3 --version` 查看，需要 3.8 以上）。
3. 在终端进入本文件夹，运行：

```bash
cd "/Users/yuyibo/Desktop/26fall/machine programming/final project/task1-textbook/pilot"
bash setup.sh
```

最后看到 `ALL CHECKS PASSED` 就说明环境、标准答案和判分器都正常。不需要安装任何 Python 包。

## 二、填写 API key 和模型名

1. 复制模板：`cp .env.example .env`，然后用文本编辑器打开 `.env` 填入 key：
   - `ANTHROPIC_API_KEY`：Claude
   - `DEEPSEEK_API_KEY`：DeepSeek
   - `DASHSCOPE_API_KEY`：Qwen（阿里云百炼 / DashScope）
2. `models.json` 里三个模型的设置（2026-10-29 配好）：

   | 名称（`--models` 用） | 模型 ID | 思考模式 | 其他 |
   | --- | --- | --- | --- |
   | `claude-sonnet` | `claude-sonnet-5-5` | 关（`thinking: between_tools`），effort `medium` | 这个模型不接受 `disabled`，`between_tools` 就是它的"不思考"设置；不发 `temperature`：它只接受默认采样，发了会报 400 |
   | `deepseek-flash` | `deepseek-flash`（V4.1 Flash） | 关（`thinking: disabled`） | 不发 `reasoning_effort`：它只控制思考长短，关掉思考后没有可调的 |
   | `qwen-flash` | `qwen3.8-flash` | 关（`enable_thinking: false`） | 文档里没有 effort 参数；接口地址是我们工作空间的地址（北京区），key 必须来自同一个工作空间 |

   三个模型都关掉了思考，测的是"不思考、直接写程序"的能力。effort `medium` 只在 Claude 上有对应参数。
   三个模型的 `max_tokens` 都是 16000（DeepSeek 和 Qwen 在 2026-10-30 前是 8000，长的直接作答会被截断）。

   另外有三个**开思考**的版本，默认不跑，要用 `--models` 点名（2026-10-30 加，给方案 B 的难题试测用）：

   | 名称 | 思考设置 | 其他 |
   | --- | --- | --- |
   | `claude-sonnet-think` | `thinking: adaptive`，effort `medium` | 模型自己决定想多少 |
   | `deepseek-flash-think` | `thinking: enabled`，`reasoning_effort: high` | 它只有 low/high/max 三档；思考模式下温度不起作用，所以不发 |
   | `qwen-flash-think` | `enable_thinking: true` | 思考很长：一道难题常想到 6 万 token 以上、十几分钟，而且不受 `max_tokens` 限制 |

   三个开思考版本的 `max_tokens` 都是 64000，超时 1800 秒（思考也算在输出里，32000 时 DeepSeek 出现过想完了还没给答案）。

   想改设置或多测一个模型，就在 `models.json` 里改或复制一段。`extra_body` 里的字段会原样并进请求；
   任何兼容 OpenAI `/chat/completions` 的接口都能用 `openai_compatible`。

`.env` 只存在你自己的电脑上，不要发给别人，也不要传到 GitHub。

## 三、运行

先用 2 道题试一下，确认 key 和模型名没问题：

```bash
python3 run_eval.py --problems P01,P02
```

没问题就跑全部（3 个模型 × 16 题 = 48 次调用）：

```bash
python3 run_eval.py
```

中途断了，或者有 API 报错，加 `--resume` 重跑同一条命令：它会接着最近一次运行继续，已完成的跳过，
报错的重试。

```bash
python3 run_eval.py --resume
```

常用选项：

| 选项 | 作用 |
| --- | --- |
| `--models claude-sonnet,qwen-flash` | 只测部分模型 |
| `--problems P10,P11` | 只测部分题 |
| `--samples 3 --temperature 0.7` | 每题采样 3 次，看稳定性（Claude 不接受 `temperature`，始终用默认采样） |
| `--no-primer` | 提示词里不附 WebPPL 速查表 |
| `--variant scenario` | 用情境版题面（`problems/variants/scenario.json`），结果放进新文件夹 |
| `--resume` | 接着最近一次运行继续 |
| `--out results/my-run` | 指定结果文件夹（续跑时带上同一个 `--out` 即可，不用 `--resume`） |

结果在 `results/<年月日-时分秒>/`：

- `summary.md`：总表（各模型的准确率、按难度分、错误类型、逐题对错）。
- `<模型名>/<题号>__<序号>.json`：每次调用的完整记录（提示词、模型原话、抽出的代码、判分）。

## 四、判分规则

把模型写的 `model` 用精确枚举跑出分布，和标准分布比较**总变差距离**，小于 0.001 算对。
写对的程序算出的距离基本是 0，所以这个阈值只会挡掉真正写错的程序。结果状态：

- `pass`：对
- `wrong_distribution`：程序能跑，但分布错了（最值得分析的一类，例如漏了观测、忘了 `mem`）
- `format_mismatch`：返回值格式不符合题目要求（例如要求返回对象却返回了数组）
- `syntax_error` / `runtime_error` / `no_model` / `timeout` / `no_code`：代码有问题或没写出代码
- `api_error`：模型接口调用失败，不计入准确率，用 `--resume` 重试

## 五、题目一览

表中"关键概率"是每题最关心的那个概率（`problems.json` 里的 `question` 和 `query`），只是方便人对照，
不会发给模型；判分比较的是整个分布。

| 题号 | 难度 | 内容 | 考点 | 来源（probmods） | 关键概率 |
| --- | --- | --- | --- | --- | --- |
| P01 | 1 | 草地湿了，是下雨还是洒水器？ | 基础条件化 | 练习 conditioning 5a | 0.4615 |
| P02 | 1 | 乳腺癌筛查阳性 | 基础条件化（忽视基础概率） | 章节 conditioning | 0.0776 |
| P03 | 1 | 死因推断（癌症/感冒/其他） | 极小概率事件 | 练习 conditional-dependence 1 | 0.4286 |
| P04 | 1 | 学生挂科：试卷公平吗？ | 两个原因 | 章节 conditional-dependence | 0.6250 |
| P05 | 2 | C 发生但 A 没发生，B 呢？ | 解释消除 | 章节 conditional-dependence | 0.8182 |
| P06 | 2 | 5 种疾病、4 种症状的诊断 | noisy-OR 因果模型 | 章节 conditioning | 0.7520 |
| P07 | 2 | 大集合还是小集合？ | 尺寸原则（奥卡姆剃刀） | 章节 occams-razor | 0.1111 |
| P08 | 2 | 10 次全是正面：公平硬币还是作弊硬币？ | 从数据学习 | 章节 learning-as-conditional-inference | 0.6197 |
| P09 | 2 | 序列 00101 是随机产生的吗？ | 从数据学习 | 章节 learning-as-conditional-inference | 0.6041 |
| P10 | 3 | blicket 探测器：后向阻断 | `mem` + 递归 | 章节 conditional-dependence | 0.4484 |
| P11 | 3 | Bob 今天想找你要东西吗？ | 固定特质 vs 每天变化（`mem`） | 练习 conditioning 4b–c | 0.5198 |
| P12 | 3 | Polya 罐子 | 带状态的递归 | 章节 learning-as-conditional-inference | 0.2500 |
| P13 | 3 | 被药物强制咳嗽：病人抽烟吗？ | **干预而非观测**（陷阱题） | 改编自章节 dependence | 0.2000 |
| P14 | 4 | 看 Sally 按了哪个按钮，猜她想要什么 | 嵌套推理（逆向规划） | 章节 social-cognition | 0.9000 |
| P15 | 4 | 说"有些"意味着"不是全部" | 嵌套推理（语用学） | 章节 social-cognition | 0.1111 |
| P16 | 4 | 老师和学生互相揣测（2 层） | 递归嵌套推理 | 章节 social-cognition | 0.6399 |

题面是英文，按 probmods 原例改写成"不看代码也能独立建模"的描述，并写明了返回格式。
P13 是专门设计的陷阱题：病人"被药物强制咳嗽"，正确做法是把咳嗽直接设成 true（干预），
而不是用 `condition` 观测咳嗽；后者会错误地推高"抽烟"的概率。

### 题面变体

`problems/variants/scenario.json` 把 16 道题的题面从"规格"改写成"情境"：只讲世界里发生了什么、观察到什么，
不再写"后验""在……条件下""采样""level-k"这类程序步骤，让模型自己决定变量和结构。
确定唯一答案所需的数字和独立性假设都保留，所以参考程序和标准答案不变。
返回格式要求不变（判分需要），只有 P05、P07、P09、P15、P16 把抽象名称换成了故事里的名称。

变体文件只能改 `description`、`return_spec`、`question` 三个字段。一个结果文件夹只能放一种题面，
续跑时题面不一致会报错。

## 六、注意事项

- **数据污染**：题目来自公开多年的教材，模型可能见过原题。如果试测分数很高，正式题库要加扰动版
  （改数字、换故事）来区分"会做"和"背过"。
- **模型写的代码会在你的电脑上运行**（通过 Node.js 里的 WebPPL，每次限时 60 秒）。代码来自正规
  API、题目是普通概率题，风险很低；不要用这个脚本去运行来源不明的代码。
- **费用**：全量试测共 48 次调用，每次的输入和输出都只有一两千 token，费用很低。
- **截断**：如果某条记录的 `stop_reason` 是 `max_tokens` / `length`，说明输出被截断了，
  要在 `models.json` 里调大那个模型的 `max_tokens` 再用 `--force` 重跑那几题。
- **改题或加题**：编辑 `problems/problems.json` 并在 `problems/reference/` 放对应的 `.wppl`
  参考程序，然后运行 `python3 build_truth.py` 重新计算标准答案，再运行 `python3 selftest.py`。
  `build_truth.py` 也可以给别的题目文件夹算答案：`python3 build_truth.py ../schemeB-pilot/hard`。
- **写参考程序时 WebPPL 的两个坑**（2026-10-30 造难题时碰到的）：
  - 用 `mem(...)` 包起来的两个函数不能互相调用，会报 `ReferenceError`；互相递归的函数要用 `dp.cache(...)`。
  - `Math.min` / `Math.max` 只传一个数时返回 `NaN`（`Math.min(5)`、`Math.min.apply(null, [5])` 都是），
    普通 JavaScript 不会这样。程序照常运行，只是结果悄悄错了。

题目改编自 Goodman, Tenenbaum & The ProbMods Contributors,
*Probabilistic Models of Cognition*（第 2 版，https://probmods.org ，源码 https://github.com/probmods/probmods2 ）。
