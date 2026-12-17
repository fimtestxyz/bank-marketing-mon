#!/usr/bin/env python3
"""Reproducible lexicon sentiment scorer for bank news/social text.

Method: curated finance/banking lexicon with weights, simple negation flip
(within 3 tokens), intensifier scaling. Score = tanh(sum(weights)/3) in [-1,1].
Labels: >=0.15 positive, <=-0.15 negative, else neutral.
Also tags dimension: market (share price/earnings/macro) vs product-service
(customers, products, service, campaigns) vs corporate (strategy/leadership/ESG).
Every score carries rationale = matched terms with weights.
"""
import math, re

POS = {
 "record profit":2,"record earnings":2,"profit rises":2,"profit rose":2,"net profit up":2,
 "beats estimates":2,"beat estimates":2,"better than expected":2,"upgrade":1.5,"upgraded":1.5,
 "outperform":1.5,"dividend increase":1.5,"higher dividend":1.5,"share buyback":1,
 "growth":1,"grows":1,"grew":1,"surge":1.5,"surged":1.5,"rally":1.5,"rallies":1.5,
 "gains":1,"gained":1,"rises":1,"rose":1,"climbs":1,"jumps":1.5,"soars":2,"strong":1,
 "robust":1.5,"resilient":1.5,"best":1.5,"award":1.5,"wins":1.5,"won":1.5,"named best":2,
 "launches":0.5,"launch":0.5,"new product":0.5,"partnership":0.5,"expands":0.5,"expansion":0.5,
 "higher rates":0.5,"rate hike benefit":1,"attractive":1,"popular":1,"praise":1.5,"praised":1.5,
 "satisfaction":1,"seamless":1.5,"convenient":1,"reward":0.5,"rewards":0.5,"cashback":0.5,
 "bonus":0.5,"promotion":0.5,"offer":0.3,"free":0.3,"milestone":1,"first bank":0.5,
 "innovation":1,"innovative":1,"ai-powered":0.5,"sustainable":0.5,"green":0.3,"donates":0.5,
 "hiring":0.5,"invests":0.5,"acquires":0.5,"approval":0.5,"approved":0.5,"recovery":1,
 "rebound":1,"optimistic":1,"positive":1,"boost":1,"boosts":1,"lift":0.5,"tops":1,
 "wealth inflows":1.5,"interest rate raised":1,"rate raised":0.8,"rates raised":0.8,
 "interest rate goes up":1,"rate goes up":0.8,"boosts interest":1,"raise interest rates":0.8,
 "raises interest":0.8,"higher interest":0.8,"earn up to":0.5,"up to 5.25":0.5,"recovers":1,
 "recover":0.7,"foils":1,"seized":0.5,"triple":0.7,"doubles cashback":1,"aum growth":1.5,"record aum":2,"net new money":1.5,"inflows":1,
}
NEG = {
 "profit falls":2,"profit fell":2,"profit drops":2,"net profit down":2,"misses estimates":2,
 "missed estimates":2,"worse than expected":2,"downgrade":1.5,"downgraded":1.5,"underperform":1.5,
 "selloff":2,"sell-off":2,"plunge":2,"plunges":2,"plunged":2,"slump":1.5,"tumbles":2,
 "falls":1,"fell":1,"drops":1,"dropped":1,"declines":1,"declined":1,"slides":1.5,"sinks":1.5,
 "loss":1.5,"losses":1.5,"weak":1,"headwinds":1,"pressure":0.7,"risks":0.7,"risk":0.5,
 "outage":2,"disruption":1.5,"downtime":2,"glitch":1.5,"complaint":1.5,"complaints":1.5,
 "angry":1.5,"frustrated":1.5,"frustration":1.5,"scam":1.5,"fraud":1.5,"phishing":1.5,
 "breach":2,"hack":2,"leak":1.5,"fine":1.5,"fined":2,"penalty":1.5,"probe":1.5,
 "investigation":1.5,"lawsuit":1.5,"sued":1.5,"layoffs":1.5,"job cuts":1.5,"retrench":1.5,
 "closure":1,"closes branch":1,"fee hike":1.5,"higher fees":1.5,"charges":0.5,"complaints rise":2,
 "warning":1,"warns":1,"caution":0.7,"bearish":1.5,"negative":1,"concern":0.7,"concerns":0.7,
 "disappointing":1.5,"disappointed":1.5,"slowdown":1,"contraction":1,"defaults":1.5,
 "bad loans":1.5,"npl":1,"provision":0.5,"impairment":1.5,"write-down":1.5,"writedown":1.5,
 "rate cut":0.5,"lower rates":0.5,"cuts rates":0.5,"deposit outflows":1.5,"outflows":1,
 "resigns":1,"resignation":1,"steps down":0.7,"controversy":1.5,"backlash":1.5,"criticism":1,
 "criticised":1,"criticized":1,"apologises":1,"apologizes":1,"sorry":0.5,"delay":0.7,
 "delayed":0.7,"queue":0.5,"waiting":0.5,"cannot login":1.5,"can't login":1.5,"error":0.7,
}
INTENS = {"very":1.4,"sharply":1.6,"steeply":1.6,"heavily":1.5,"record":1.3,"massive":1.6,"huge":1.5}
NEGATORS = {"not","no","never","without","fails","failed","fail","despite"}

MARKET = ["share","shares","stock","sti","dividend","earnings","profit","net interest","nim",
 "fed","federal reserve","rate hike","interest rate","selloff","sell-off","market cap",
 "analyst","broker","target price","valuation","quarter","q3","q2","results"]
PRODUCT = ["account","deposit","savings","premier","treasures","privilege","multiplier","360",
 "one account","wealth","investment","unit trust","insurance","card","app","digital","branch",
 "customer","campaign","promotion","cashback","reward","scam","outage","service","fee"]

def score_text(text):
    t = " " + re.sub(r"\s+", " ", text.lower()) + " "
    tokens = re.findall(r"[a-z']+", t)
    total, matched = 0.0, []
    for lex, sign in ((POS, 1), (NEG, -1)):
        for term, w in lex.items():
            for m in re.finditer(r"(?<![a-z])" + re.escape(term) + r"(?![a-z])", t):
                before = tokens[:len(re.findall(r"[a-z']+", t[:m.start()]))]
                mult = 1.0
                if any(x in NEGATORS for x in before[-3:]):
                    mult = -0.8
                if before and before[-1] in INTENS:
                    mult *= INTENS[before[-1]]
                val = sign * w * mult
                total += val
                matched.append({"term": term, "weight": round(val, 2)})
    s = math.tanh(total / 4.0)
    label = "positive" if s >= 0.15 else "negative" if s <= -0.15 else "neutral"
    dim_scores = {"market": sum(t.count(k) for k in MARKET),
                  "product-service": sum(t.count(k) for k in PRODUCT)}
    dim = max(dim_scores, key=dim_scores.get) if max(dim_scores.values()) > 0 else "corporate"
    if dim_scores["market"] and dim_scores["product-service"]:
        dim = "market" if dim_scores["market"] > dim_scores["product-service"] else "product-service"
    return {"score": round(s, 3), "label": label, "dimension": dim,
            "rationale": sorted(matched, key=lambda x: -abs(x["weight"]))[:6]}
