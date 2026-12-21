"""Estimate GLM API charges in CNY using reported token counts."""

def estimate(u):
    hit = (u.get('prompt_tokens_details') or {}).get('cached_tokens',0)
    return (8*u['prompt_tokens']-6*hit+28*u['completion_tokens'])/1e6
