import io, sys
f = sys.argv[1]
t = io.open(f, encoding="utf-8").read()
a = "E1 思考开的 Gemini（295/724）与 Qwen（144/724）未跑完"
b = "E1 思考开的 Gemini（完成 295 次 Direct）与 Qwen（144 次 Direct）未跑完，两者都没有 WebPPL 记录"
assert a in t; t = t.replace(a, b)
a = "Gemini、Qwen 只有 Textbook 思考关（思考开 295/724、144/724 中止）"
b = "Gemini、Qwen 只有 Textbook 思考关（思考开只跑了 295 次、144 次 Direct 后中止）"
assert a in t; t = t.replace(a, b)
io.open(f, "w", encoding="utf-8", newline="\n").write(t)
print("patched")
