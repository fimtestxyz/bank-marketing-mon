#!/usr/bin/env python3
"""Reproducible lexicon sentiment scorer for bank news/social text.

Method: curated finance/banking lexicon with weights, simple negation flip
(within 3 tokens), intensifier scaling. Score = tanh(sum(weights)/3) in [-1,1].
Labels: >=0.15 positive, <=-0.15 negative, else neutral.
Also tags dimension: market (share price/earnings/macro) vs product-service
(customers, products, service, campaigns) vs corporate (strategy/leadership/ESG).
Every score carries rationale = matched terms with weights.

Phase B: bilingual. Chinese finance/marketing lexicon (simplified + traditional
variants) matched as substrings, longest-term-first with span exclusion so
利润增长 does not double-count 增长; negation = negator char within 3 chars
before the match (terms that themselves start with a negator, e.g. 不及预期,
are never flipped); intensifiers scale. Rationale entries carry lang en/zh.
Chinese dimension keywords feed the same market vs product-service split.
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

# --- Chinese lexicon (Phase B): simplified + traditional variants ---
POS_ZH = {
 "利润增长":2,"利潤增長":2,"净利增长":2,"淨利增長":2,"盈利增长":2,"盈利增長":2,
 "净利润创新高":2,"淨利潤創新高":2,"创新高":1.5,"創新高":1.5,"超预期":2,"超預期":2,
 "优于预期":2,"優於預期":2,"好于预期":2,"好於預期":2,"业绩亮眼":1.5,"業績亮眼":1.5,
 "上调评级":1.5,"上調評級":1.5,"上调目标价":1.5,"上調目標價":1.5,"增持":1,
 "股息增加":1.5,"增加派息":1.5,"派息增加":1.5,"回购股份":1,"回購股份":1,
 "增长":1,"增長":1,"上升":0.8,"上涨":1,"上漲":1,"攀升":1.2,"飙升":1.5,"飆升":1.5,
 "强劲":1.2,"強勁":1.2,"稳健":1,"穩健":1,"最佳":1.2,"获奖":1.5,"獲獎":1.5,"荣获":1.5,"榮獲":1.5,
 "推出":0.5,"上线":0.5,"上線":0.5,"新产品":0.5,"新產品":0.5,"合作":0.5,"战略合作":0.8,"戰略合作":0.8,
 "扩张":0.5,"擴張":0.5,"开设分行":0.5,"開設分行":0.5,"新分行":0.5,
 "调高存款利率":1,"調高存款利率":1,"上调利率":0.8,"上調利率":0.8,"提高利率":0.8,
 "存款利率上调":1,"存款利率上調":1,"高息":0.8,"优惠":0.5,"優惠":0.5,"回赠":0.5,"回贈":0.5,
 "现金回赠":0.8,"現金回贈":0.8,"奖赏":0.5,"獎賞":0.5,"受欢迎":1,"受歡迎":1,"好评":1.2,"好評":1.2,
 "满意":1,"滿意":1,"便捷":1,"方便":0.7,"里程碑":1,"创新":1,"創新":1,"首家":0.5,"首間":0.5,
 "可持续":0.5,"可持續":0.5,"捐赠":0.5,"捐贈":0.5,"招聘":0.5,
 "获批":0.5,"獲批":0.5,"复苏":1,"復甦":1,"反弹":1,"反彈":1,"乐观":1,"樂觀":1,"提振":1,
 "财富流入":1.5,"財富流入":1.5,"资金流入":1.2,"資金流入":1.2,"资产管理规模增长":1.5,"資產管理規模增長":1.5,
 "新资金":1,"新資金":1,"翻倍":1.2,"倍增":1.2,"三倍":1,"破纪录":1.5,"破紀錄":1.5,
 "成功阻止":1.5,"成功攔截":1.5,"成功拦截":1.5,"追回":1,"保护客户":0.8,"保護客戶":0.8,
 "赞助":0.5,"贊助":0.5,"支持中小企业":0.5,"支持中小企業":0.5,
}
NEG_ZH = {
 "利润下降":2,"利潤下降":2,"净利下降":2,"淨利下降":2,"盈利下降":2,"利润下滑":2,"利潤下滑":2,
 "不及预期":2,"不及預期":2,"低於預期":2,"低于预期":2,"逊于预期":2,"遜於預期":2,"下调评级":1.5,"下調評級":1.5,
 "下调目标价":1.5,"下調目標價":1.5,"减持":1,"減持":1,"抛售":2,"拋售":2,"暴跌":2,"大跌":1.8,
 "下跌":1,"下滑":1.2,"重挫":1.8,"走低":1,"亏损":1.5,"虧損":1.5,"疲弱":1.2,"疲软":1.2,"疲軟":1.2,
 "逆风":1,"逆風":1,"压力":0.7,"壓力":0.7,"风险":0.5,"風險":0.5,"系统故障":2,"系統故障":2,
 "服务中断":2,"服務中斷":2,"中断":1.2,"中斷":1.2,"故障":1.5,"投诉":1.5,"投訴":1.5,"不满":1.2,"不滿":1.2,
 "愤怒":1.5,"憤怒":1.5,"诈骗":1.5,"詐騙":1.5,"欺诈":1.5,"欺詐":1.5,"钓鱼":1.5,"釣魚":1.5,
 "数据泄露":2,"數據洩露":2,"泄露":1.5,"洩露":1.5,"黑客":1.5,"罚款":1.5,"罰款":1.5,"处罚":1.5,"處罰":1.5,
 "调查":1.2,"調查":1.2,"诉讼":1.5,"訴訟":1.5,"起诉":1.2,"起訴":1.2,"裁员":1.5,"裁員":1.5,
 "关闭分行":1,"關閉分行":1,"收费上调":1.5,"收費上調":1.5,"调高收费":1.5,"調高收費":1.5,
 "警告":1,"谨慎":0.7,"謹慎":0.7,"看淡":1.2,"负面":1,"負面":1,"担忧":0.7,"擔憂":0.7,"忧虑":0.7,"憂慮":0.7,
 "失望":1.5,"放缓":1,"放緩":1,"收缩":1,"收縮":1,"违约":1.5,"違約":1.5,"不良贷款":1.5,"不良貸款":1.5,
 "坏账":1.5,"壞賬":1.5,"拨备":0.5,"撥備":0.5,"减值":1.5,"減值":1.5,"下调利率":0.5,"下調利率":0.5,
 "存款外流":1.5,"资金外流":1.2,"資金外流":1.2,"辞职":1,"辭職":1,"卸任":0.7,"争议":1.2,"爭議":1.2,
 "批评":1,"批評":1,"道歉":1,"延迟":0.7,"延遲":0.7,"排队":0.5,"排隊":0.5,"无法登录":1.5,"無法登錄":1.5,
 "无法登入":1.5,"無法登入":1.5,"错误":0.5,"錯誤":0.5,"受害":1,"损失":1,"損失":1,"被骗":1.2,"被騙":1.2,
}
INTENS_ZH = {"大幅":1.5,"显著":1.4,"顯著":1.4,"强劲":1.3,"強勁":1.3,"急剧":1.5,"急劇":1.5,"创纪录":1.3,"創紀錄":1.3}
NEGATORS_ZH = "不没沒未无無非勿"
MARKET_ZH = ["股价","股價","股票","股息","派息","盈利","利润","利潤","净利","淨利","业绩","業績",
 "息差","美联储","美聯儲","分析师","分析師","目标价","目標價","估值","季度","季报","季報","财报","財報","抛售","拋售"]
PRODUCT_ZH = ["账户","賬戶","帐户","賬號","账号","存款","定存","储蓄","儲蓄","理财","理財","财富","財富",
 "私人银行","私人銀行","信用卡","分行","客户","客戶","诈骗","詐騙","服务","服務","收费","收費",
 "手机银行","手機銀行","网上银行","網上銀行","优惠","優惠","回赠","回贈","黄金","黃金","保险","保險","基金"]

def _score_zh(text):
    """Chinese lexicon pass. Returns (total, matched) with span exclusion."""
    total, matched, used = 0.0, [], []
    terms = sorted([(t, w, 1) for t, w in POS_ZH.items()] +
                   [(t, w, -1) for t, w in NEG_ZH.items()], key=lambda x: -len(x[0]))
    for term, w, sign in terms:
        start = 0
        while True:
            idx = text.find(term, start)
            if idx < 0:
                break
            start = idx + len(term)
            if any(idx < u[1] and idx + len(term) > u[0] for u in used):
                continue  # overlaps a longer term already counted
            used.append((idx, idx + len(term)))
            mult = 1.0
            before = text[max(0, idx - 3):idx]
            if term[0] not in NEGATORS_ZH and any(c in NEGATORS_ZH for c in before):
                mult = -0.8
            for k, v in INTENS_ZH.items():
                if text[max(0, idx - len(k)):idx] == k:
                    mult *= v
                    break
            val = sign * w * mult
            total += val
            matched.append({"term": term, "weight": round(val, 2), "lang": "zh"})
    return total, matched

def detect_language(text):
    """zh / mixed / en by script counts in title+excerpt. Basis kept simple
    and stated: CJK chars vs Latin letters."""
    cjk = len(re.findall(r"[\u4e00-\u9fff]", text))
    latin = len(re.findall(r"[A-Za-z]", text))
    if cjk >= 6 and cjk * 2 >= latin:
        return "zh"
    if cjk >= 4:
        return "mixed"
    return "en"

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
                matched.append({"term": term, "weight": round(val, 2), "lang": "en"})
    zh_total, zh_matched = _score_zh(text)
    total += zh_total
    matched += zh_matched
    s = math.tanh(total / 4.0)
    label = "positive" if s >= 0.15 else "negative" if s <= -0.15 else "neutral"
    dim_scores = {"market": sum(t.count(k) for k in MARKET) + sum(text.count(k) for k in MARKET_ZH),
                  "product-service": sum(t.count(k) for k in PRODUCT) + sum(text.count(k) for k in PRODUCT_ZH)}
    dim = max(dim_scores, key=dim_scores.get) if max(dim_scores.values()) > 0 else "corporate"
    if dim_scores["market"] and dim_scores["product-service"]:
        dim = "market" if dim_scores["market"] > dim_scores["product-service"] else "product-service"
    return {"score": round(s, 3), "label": label, "dimension": dim,
            "rationale": sorted(matched, key=lambda x: -abs(x["weight"]))[:6]}
