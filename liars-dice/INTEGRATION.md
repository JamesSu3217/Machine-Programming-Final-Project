# Team integration

Use [V2 cases](data/v2/cases.jsonl) as inputs and join [answers](data/v2/answers.jsonl) by id after inference. Keep the answer file out of model inputs. V1 remains available in [data/cases.jsonl](data/cases.jsonl).

- Each case asks for the probability that the fixed claim is true given the observed bid. Ones are ordinary faces. The opponent and bidder are the same player.
- Compare the eight shared positions across policies by position_id. The other 24 tasks vary by policy. Difficulty labels describe design groups, not measured difficulty.
- The private-hand policy uses only the bidder's own count K of the target face. Bid probabilities are 0.1, 0.4, 0.8 and 1 for K of 0, 1, 2 and 3 or more. See [policy definitions](data/v2/README.md).
- Use the same input text and generation settings across models for each method. Record invalid responses and runtime failures separately. Record revised prompts or repair attempts as separate experimental conditions.

From the liars-dice directory, a Python runner can reuse the following functions.

```python
import json
from pathlib import Path
from ldice.prompts import build_prompt
from ldice.oracle import exact
from ldice.scoring import score

for line in Path("data/v2/cases.jsonl").read_text().splitlines():
    case = json.loads(line)
    direct = build_prompt(case, "direct")
    webppl = build_prompt(case, "webppl")
    target = exact(case)["posterior"]
    # After inference, call score(predicted_probability, target).
```

The current live adapter supports Bedrock Converse. Other providers need a compatible adapter. See [December Haiku results and setup](README.md).
