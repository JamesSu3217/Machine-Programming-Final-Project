"""Check that each model in pilot/models.json answers: one tiny request per model, keys never printed.

usage (inside task1-textbook/):
  python3 -I build_problems/tools/check_models.py                  # the six benchmark models and their *-think versions
  python3 -I build_problems/tools/check_models.py claude glm-think # only these

Each model gets the prompt "Reply with the single word OK." with a small token limit; the script prints whether the
call worked, the reply, the latency and the token usage reported by the provider. Keys are read by pilot/providers.py
from the environment or the shared key file final project/.env.
"""
import json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))   # task1-textbook/
PILOT = os.path.join(ROOT, "pilot")
sys.path.insert(0, PILOT)
import providers   # noqa: E402

BENCH = ["claude", "gpt", "gemini", "deepseek", "glm", "qwen"]


def main():
    providers.load_env()
    configs = {c["name"]: c for c in json.load(open(os.path.join(PILOT, "models.json"), encoding="utf-8"))["models"]}
    names = sys.argv[1:] or [n for b in BENCH for n in (b, b + "-think")]
    failed = 0
    for name in names:
        cfg = dict(configs[name])
        cfg["max_tokens"] = 4000 if name.endswith("-think") else 200     # small limit; thinking needs some room
        cfg["timeout"] = 300
        temp = None if cfg.get("sampling_params") is False else cfg.get("temperature")
        try:
            out = providers.complete(cfg, "You are a helpful assistant.", "Reply with the single word OK.", temperature=temp)
            reply = (out["text"] or "").strip().replace("\n", " ")[:40]
            print("ok    %-15s %-22s %6.1fs  reply=%r  stop=%s  usage=%s" % (
                name, cfg["model"], out["latency_s"], reply, out.get("stop_reason"), json.dumps(out.get("usage"))[:160]))
        except providers.ProviderError as e:
            failed += 1
            print("FAIL  %-15s %-22s %s" % (name, cfg["model"], str(e)[:300]))
    print("%d of %d models answered" % (len(names) - failed, len(names)))
    sys.exit(1 if failed else 0)


if __name__ == "__main__":
    main()
