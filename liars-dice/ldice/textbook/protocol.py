# Adapted from task1-textbook/schemeB-pilot/run_b.py at ad6db0cad20890794772633adef00b3856d765f1.
import re

RUN_ERRORS = {"syntax_error", "runtime_error", "no_model", "timeout", "no_code", "format_mismatch"}

TRY_AGAIN = RUN_ERRORS | {"api_timeout"}

TIMEOUT_KEY = {"status": "api_timeout", "value": None, "abs_error": None}

DIRECT_SYSTEM = "You are an expert in probability."

DIRECT_TEMPLATE = """Answer the following probability question. You may reason step by step, but do not write or run any code.

Problem:
{description}

Question: {question}

Give the answer as a decimal number with at least 4 significant digits.
End your reply with a final line of the form:
FINAL ANSWER: <number>"""

FEEDBACK_TEMPLATE = """I ran your program with WebPPL 0.9.15 (exact enumeration on `model`) and it failed:

{error}

Please fix the program. All the earlier requirements still apply. Reply with the complete corrected program in exactly one code block: ```javascript ... ```"""

NUM = r"[-+]?(?:\d+\.?\d*|\.\d+)(?:[eE][-+]?\d+)?"

def parse_number(s):
    s = s.strip().rstrip(".").replace(",", "")
    m = re.fullmatch(r"(%s)\s*/\s*(%s)" % (NUM, NUM), s)
    if m:
        return float(m.group(1)) / float(m.group(2))
    m = re.fullmatch(r"(%s)\s*%%" % NUM, s)
    if m:
        return float(m.group(1)) / 100.0
    if re.fullmatch(NUM, s):
        return float(s)
    return None

def extract_answer(text):
    """The number after the last 'FINAL ANSWER:' (decimals, fractions like 13/27, and percents)."""
    if not text:
        return None
    for hit in reversed(re.findall(r"FINAL ANSWER\s*[:：]\s*\**\s*([^\n*]+)", text, re.I)):
        m = re.search(r"(%s\s*/\s*%s|%s\s*%%|%s)" % (NUM, NUM, NUM, NUM), hit)
        if m:
            v = parse_number(m.group(1))
            if v is not None:
                return v
    return None

def tolerance(truth):
    """Absolute tolerance on the key probability: 2% relative, but at least 0.0005."""
    return max(0.0005, 0.02 * abs(truth))

def grade_value(truth, value):
    if value is None:
        return {"status": "no_answer", "value": None, "abs_error": None}
    err = abs(value - truth)
    return {"status": "pass" if err <= tolerance(truth) else "wrong_answer", "value": value,
            "abs_error": round(err, 6)}

def error_message(grade):
    s = grade["status"]
    if s == "format_mismatch":
        return ("The return format is invalid. Every execution of model must return "
                "a Boolean (true or false). Return the claim indicator on each path.")
    if s == "timeout":
        return "The program did not finish within the time limit (it may enumerate too many possibilities)."
    if s == "no_code":
        return "I could not find a code block with your program in the reply."
    return grade.get("detail") or s

def attempt_record(text_in, resp, code, grade, key):
    return {"input": text_in, "response": resp.get("text"), "usage": resp.get("usage"),
            "latency_s": resp.get("latency_s"), "stop_reason": resp.get("stop_reason"), "called_at": resp.get("called_at"),
            "code": code, "grade": grade, "key": key}
