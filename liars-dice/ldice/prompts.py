import json

def scenario(c):
    if 'histories' in c:
        from . import extension48
        return extension48.scenario(c)
    if c.get('difficulty') == 'joint':
        from . import joint
        return joint.scenario(c)
    if c.get('difficulty') in ('T3', 'T4'):
        from . import advanced
        return advanced.scenario(c)
    if 'signal' in c:
        from . import challenge
        return challenge.scenario(c)
    return bid_scenario(c)


def bid_scenario(c):
    policy = ("P(emit this bid | claim true)=1; P(emit this bid | claim false)=0.3."
              if c["condition"] == "adversarial" else
              "P(emit this bid | claim true)=0.5; P(emit this bid | claim false)=0.5. The bid is independent of all dice.")
    bidder = "The bidder knows both hands (stylized omniscient signal policy). " + policy
    if c["condition"] == "private_hand":
        bidder = ("The bidder sees only their own dice (the opponent dice hidden from the observer). "
                  "Let K count the target face in the bidder's hand alone. "
                  "P(emit this bid | K) is 0.1 for K=0, 0.4 for K=1, 0.8 for K=2, "
                  "and 1 for K>=3.")
    return f"""All hidden dice are independent fair six-sided dice. Ones are NOT wild.
Observer's known dice: {json.dumps(c['own_dice'])}.
Opponent has {c['hidden_dice']} hidden dice.
A fixed candidate claim was specified BEFORE any dice were rolled: at least {c['quantity']} dice show face {c['face']} across BOTH hands.
{bidder}
We observed that this candidate bid WAS emitted. Condition on this observation. Do not treat the claim itself as true evidence.
Infer the probability that this same claim is true after observing the bid.
"""

def build_prompt(c, method="webppl"):
    if c.get('difficulty') in ('T3', 'T4', 'joint', 'nested', 'sensor', 'dual'):
        raise ValueError("Advanced cases require the textbook runner")
    if method == "direct":
        return ("This is a simplified single-bid Liar's Dice inference task, not full gameplay.\n"
                + scenario(c)
                + 'Return only one JSON object with exactly the key "probability" and a numeric value '
                  'between 0 and 1. Give your probability directly; do not output code, '
                  'a percentage, a fraction, or an explanation.\n')
    if method != "webppl":
        raise ValueError(f"Unknown method: {method}")
    return ("Write only executable WebPPL source (no prose). This is a simplified single-bid Liar's Dice inference task, not full gameplay.\n" + scenario(c) + f"""Use Infer({{method:'enumerate', model:function(){{ ... }}}}) returning the Boolean claim; represent each hidden die explicitly (uniformDraw([1,2,3,4,5,6]) or equivalent).
Condition using observe(Bernoulli({{p: likelihood}}), true) or factor(Math.log(likelihood)). Use WebPPL functional style, var, map/repeat/filter/reduce; no mutable assignments or loops.
After inference, print exactly one result line using:
console.log('RESULT_JSON:' + JSON.stringify({{probability: Math.exp(dist.score(true))}}));
where dist is your inferred Boolean distribution. No imports, file operations, or external packages. Do not hardcode a computed answer.
""")

def _reference_function(c):
    # Enumerates concrete dice, independently of the oracle's binomial formula.
    own = c['own_dice'].count(c['face'])
    likelihood = '(truth ? 1 : 0.3)' if c['condition']=='adversarial' else '0.5'
    if c["condition"] == "private_hand":
        likelihood = "(matches === 0 ? 0.1 : matches === 1 ? 0.4 : matches === 2 ? 0.8 : 1)"
    return f"""function() {{
  var dice = repeat({c['hidden_dice']}, function() {{ return uniformDraw([1,2,3,4,5,6]); }});
  var matches = filter(function(d) {{ return d === {c['face']}; }}, dice).length;
  var truth = matches + {own} >= {c['quantity']};
  observe(Bernoulli({{p: {likelihood}}}), true);
  return truth;
}}"""

def reference_model(c):
    if 'histories' in c:
        from . import extension48
        return extension48.reference_model(c)
    if c.get('difficulty') == 'joint':
        from . import joint
        return joint.reference_model(c)
    if c.get('difficulty') in ('T3', 'T4'):
        from . import advanced
        return advanced.reference_model(c)
    if 'signal' in c:
        from . import challenge
        return challenge.reference_model(c)
    return bid_model(c)


def bid_model(c):
    return 'var model = ' + _reference_function(c) + ';\n'

def reference_program(c):
    if c.get('difficulty') in ('T3', 'T4', 'joint', 'nested', 'sensor', 'dual'):
        raise ValueError("Advanced cases require the textbook runner")
    if 'signal' in c:
        raise ValueError("V3 requires the textbook runner")
    return "var dist = Infer({method: 'enumerate', model: " + _reference_function(c) + """});
console.log('RESULT_JSON:' + JSON.stringify({probability: Math.exp(dist.score(true))}));
"""
