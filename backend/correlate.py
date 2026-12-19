"""Prohori correlation engine.

Takes registry + transactions + incidents and rebuilds everything the bank console shows:
indicators (IOCs), shared-indicator links, fraud cases (campaigns) with risk scores,
evidence, recommendations, a Markdown report per case, and the connection graphs.

Incidents are linked into a case when they share a beneficiary account, device, IP address
or QR identifier. IPs/devices used by many ordinary shops are treated as shared infrastructure
and never create a link. Scores use the same illustrative weights as the prototype.
"""
import math
from datetime import datetime

FIELDS = [("beneficiary_account", "Beneficiary account"), ("device_id", "Device ID"),
          ("ip_address", "IP address"), ("qr_id", "QR identifier")]
EDGE_LABEL = {"beneficiary_account": "Shared beneficiary", "device_id": "Same device",
              "ip_address": "Same IP", "qr_id": "Same QR identifier"}
# order used in the "Confidence" sentence and in the "Detection" sentence
REASON_ORDER = ["beneficiary_account", "device_id", "ip_address", "qr_id"]
DETECT_ORDER = ["ip_address", "device_id", "qr_id", "beneficiary_account"]
TYPE_WORD = {"beneficiary_account": "Shared beneficiary", "device_id": "Same device",
             "ip_address": "Same IP", "qr_id": "Same QR identifier"}
FILTERED = "Shared infrastructure (filtered)"
SHARED_INFRA_MIN_SHOPS = 3        # an IP/device seen in normal traffic at this many shops is infrastructure
NOTE = ("This is evidence-based clustering, not attribution. Shared indicators show the incidents are related; "
        "whether one actor is responsible must be confirmed by analyst investigation. "
        "Scores use illustrative prototype weights, not a validated banking risk model.")


def ts(s):
    return datetime.strptime(s, "%Y-%m-%d %H:%M")


def num(x):
    x = round(float(x), 1)
    return str(int(x)) if x == int(x) else str(x)


def risk_level(score):
    return "High" if score >= 70 else "Medium" if score >= 40 else "Low"


def recency(last, ref):
    hrs = (ref - ts(last)).total_seconds() / 3600
    return 15 if hrs <= 24 else 7.5 if hrs <= 72 else 0


def multi(n):
    return 30 if n >= 3 else 20 if n == 2 else 0


CATEGORIES = {"qr_id": "Cloned QR sticker", "device_id": "One device behind many payments",
              "beneficiary_account": "QR payments redirected to one account", "ip_address": "Same internet connection"}


def category_of(types):
    """Case category from the kinds of shared indicator (same priority the app uses for case titles)."""
    for t in ("qr_id", "device_id", "beneficiary_account", "ip_address"):
        if t in types:
            return CATEGORIES[t]
    return "Single complaint"


def build(registry, transactions, incidents, decisions=None, force=None):
    """force: incident ids the analyst chose to open as their own case even without a shared indicator."""
    decisions = decisions or {}
    force = set(force or ())
    reg = {m["merchant_id"]: m for m in registry}
    tx = {t["transaction_id"]: t for t in transactions}
    inc = {}
    for i in incidents:
        t = tx.get(i.get("related_transaction") or "", {})
        inc[i["incident_id"]] = {
            **i, "tx": t, "beneficiary_account": i["beneficiary_account"],
            "device_id": t.get("device_id", ""), "ip_address": t.get("ip_address", ""),
            "qr_id": t.get("qr_id", "")}
    times = [t["timestamp"] for t in transactions] + [i["timestamp"] for i in incidents]
    ref = max(ts(x) for x in times)

    # --- normal traffic per value: shops that saw it in ordinary (verified, un-reported) payments
    normal = {}
    for t in transactions:
        if t["qr_verdict"] == "VERIFIED" and not t.get("incident_id"):
            for f, _ in FIELDS:
                if t.get(f):
                    normal.setdefault((f, t[f]), set()).add(t["merchant_id"])

    def infra(f, v):
        return f in ("device_id", "ip_address") and len(normal.get((f, v), ())) >= SHARED_INFRA_MIN_SHOPS

    # --- links: a value shared by 2+ incidents
    by_val = {}
    for iid, i in inc.items():
        for f, _ in FIELDS:
            v = i[f]
            if v and not infra(f, v):
                by_val.setdefault((f, v), set()).add(iid)
    links = [{"type": f, "value": v, "incidents": sorted(ids)} for (f, v), ids in sorted(by_val.items()) if len(ids) >= 2]

    # --- connected components -> cases
    parent = {k: k for k in inc}

    def find(x):
        while parent[x] != x:
            parent[x] = parent[parent[x]]
            x = parent[x]
        return x
    for l in links:
        for other in l["incidents"][1:]:
            parent[find(other)] = find(l["incidents"][0])
    groups = {}
    for k in inc:
        groups.setdefault(find(k), []).append(k)
    comps = [sorted(g) for g in groups.values() if len(g) >= 2 or (len(g) == 1 and g[0] in force)]
    comps.sort(key=lambda g: min((inc[x]["timestamp"], x) for x in g))

    # --- tx touching a value
    def tx_with(f, v):
        return [t for t in transactions if t.get(f) == v]

    def score_parts(ids, link_types, f_type=None):
        n = len(ids)
        mism = sum(1 for x in ids if inc[x]["qr_verdict"] != "VERIFIED")
        ratio = mism / n if n else 0
        return n, ratio

    campaigns = []
    for idx, ids in enumerate(comps, 1):
        cid = f"PRH-CAMP-{idx:03d}"
        ls = [l for l in links if set(l["incidents"]) & set(ids)]
        n = len(ids)
        ratio = sum(1 for x in ids if inc[x]["qr_verdict"] != "VERIFIED") / n
        first = min(inc[x]["timestamp"] for x in ids)
        last = max(inc[x]["timestamp"] for x in ids)
        types = {l["type"] for l in ls}
        bd = {"multi_incident": multi(n), "shared_beneficiary": 25 if "beneficiary_account" in types else 0,
              "qr_mismatch": round(20 * ratio, 1), "recent_activity": recency(last, ref),
              "device_ip": 10 if types & {"device_id", "ip_address"} else 0}
        score = round(sum(bd.values()), 1)
        ordered = [t for t in REASON_ORDER if t in types]
        if not ordered:
            conf = "Low"
            why = "a single complaint with no shared indicator yet"
        elif len(ordered) >= 2:
            conf = "High"
            why = f"{len(ordered)} independent indicator types ({', '.join(TYPE_WORD[t] for t in ordered)}) across {n} incidents"
        elif ordered == ["beneficiary_account"]:
            conf = "High" if n >= 3 else "Medium"
            why = f"same beneficiary account received money from {n} different incidents"
        else:
            conf = "Medium" if n >= 3 else "Low"
            why = f"only {TYPE_WORD[ordered[0]]} links {n} incidents" + ("" if n >= 3 else " - could be coincidence")
        detection = (" + ".join(TYPE_WORD[t] for t in DETECT_ORDER if t in types) + " correlation") if types else "Single complaint, no shared indicator yet"
        merchants = sorted({inc[x]["merchant_id"] for x in ids})
        benes = sorted({inc[x]["beneficiary_account"] for x in ids})
        recs = []
        for f, label in (("beneficiary_account", "b"), ("device_id", "d"), ("ip_address", "i"), ("qr_id", "q")):
            for l in ls:
                if l["type"] != f:
                    continue
                v = l["value"]
                recs.append({
                    "b": f"Review beneficiary account {v}: KYC, account opening date, inflow/outflow pattern; consider a hold request via fraud team.",
                    "d": f"Check all sessions from device {v} for other suspicious activity and linked customer profiles.",
                    "i": f"Search logs for other transactions or logins from IP {v} in the same time window.",
                    "q": f"Trace where QR payload {v} is displayed; ask affected merchants to inspect and replace stickers."}[label])
        recs += [f"Verify merchant identity and physical QR display at: {', '.join(merchants)}.",
                 "Pull full transaction logs for the campaign window and look for unreported victims.",
                 "Escalate to the fraud investigation team if the analyst confirms the campaign."]
        evidence = []
        for x in sorted(ids, key=lambda k: (inc[k]["timestamp"], k)):
            i, t = inc[x], inc[x]["tx"]
            m = reg.get(i["merchant_id"], {})
            evidence.append({
                "incident_id": x, "timestamp": i["timestamp"], "incident_type": i["incident_type"],
                "reported_by": i["reported_by"], "transaction_id": t.get("transaction_id", ""),
                "merchant_id": i["merchant_id"], "merchant_name": m.get("merchant_name", i["merchant_id"]),
                "beneficiary_account": i["beneficiary_account"], "registered_account": m.get("registered_account", ""),
                "qr_id": i["qr_id"], "approved_qr_id": m.get("approved_qr_id", ""), "device_id": i["device_id"],
                "ip_address": i["ip_address"], "amount": t.get("amount", i.get("amount", 0)),
                "qr_verdict": i["qr_verdict"], "mismatch_reason": t.get("mismatch_reason") or i.get("mismatch_reason", "")})
        # possible unreported victims: other payments touching the shared indicators
        vals = {(l["type"], l["value"]) for l in ls if set(l["incidents"]) & set(ids)}
        inc_tx = {inc[x]["tx"].get("transaction_id") for x in inc}
        victims = sorted({t["transaction_id"] for f, v in vals for t in tx_with(f, v) if t["transaction_id"] not in inc_tx})
        status = decisions.get(min(ids, key=lambda k: (inc[k]["timestamp"], k)), "Requires analyst investigation")
        c = {"id": cid, "incidents": ids, "links": [l for l in ls if set(l["incidents"]) <= set(ids)], "merchants": merchants,
             "beneficiaries": benes, "first": first, "last": last, "score": score, "breakdown": bd,
             "risk": risk_level(score), "confidence": conf, "confidence_reason": why, "detection": detection,
             "status": status, "category": category_of(types), "recommendations": recs, "evidence": evidence, "anchor": min(ids, key=lambda k: (inc[k]["timestamp"], k)),
             "victims": victims}
        c["report_md"] = report_md(c, ref)
        campaigns.append(c)
    in_case = {x: c["id"] for c in campaigns for x in c["incidents"]}

    # --- IOCs
    iocs = []
    seen = set()

    def classify(f, v, ids):
        verdict_bad = any(inc[x]["qr_verdict"] != "VERIFIED" for x in ids)
        if f == "beneficiary_account":
            return "Suspicious indicator" if verdict_bad else "Benign (registered merchant account)"
        if f == "qr_id":
            return "Suspicious indicator" if verdict_bad else "Benign (approved merchant QR)"
        if infra(f, v):
            return FILTERED
        return "Suspicious indicator" if verdict_bad else "Observed (no suspicious context)"

    def ioc_row(f, v, ids, kind, cls):
        ts_all = [inc[x]["timestamp"] for x in ids]
        txs = tx_with(f, v) if f != "merchant_id" else [t for t in transactions if t["merchant_id"] == v]
        ts_all += [t["timestamp"] for t in txs]
        n = len(ids)
        raw = sum(1 for x in ids if inc[x]["qr_verdict"] != "VERIFIED") / n
        ratio = round(raw, 2)
        last = max(ts_all)
        bd = {"multi_incident": multi(n), "shared_beneficiary": 0, "qr_mismatch": round(20 * raw, 1),
              "recent_activity": recency(last, ref), "device_ip": 0}
        if f == "beneficiary_account" and ratio > 0:
            bd["shared_beneficiary"] = 25 if n >= 2 else 10
        if f in ("device_id", "ip_address") and n >= 2 and cls != FILTERED:
            bd["device_ip"] = 10
        score = round(sum(bd.values()), 1)
        if cls == FILTERED:
            score = min(score, 15.0)
        if cls == "Context":
            score = min(score, 30.0)
        merchants = sorted({t["merchant_id"] for t in txs} | {inc[x]["merchant_id"] for x in ids})
        benes = sorted({t["beneficiary_account"] for t in txs} | {inc[x]["beneficiary_account"] for x in ids})
        first_inc = min(ids, key=lambda k: (inc[k]["timestamp"], k))
        links_inc = n >= 2 and cls != FILTERED and f != "merchant_id"
        row = {"ioc_type": kind, "ioc_field": f, "value": v, "classification": cls,
               "first_seen": min(ts_all), "last_seen": last, "related_incidents": n,
               "incident_ids": ", ".join(sorted(ids)), "total_transactions": len(txs),
               "unreported_transactions": sum(1 for t in txs if not t.get("incident_id")),
               "associated_merchants": ", ".join(merchants), "associated_beneficiaries": ", ".join(benes),
               "normal_traffic_merchants": len(normal.get((f, v), ())) if f in ("device_id", "ip_address") else 0, "mismatch_ratio": ratio,
               "risk_score": score, "risk_level": risk_level(score),
               "confidence": "High" if n >= 2 and cls != FILTERED else "Low",
               "evidence_source": inc[first_inc]["reported_by"], "links_incidents": links_inc}
        row["score_breakdown"] = bd
        return row

    for f, kind in FIELDS + [("merchant_id", "Merchant ID")]:
        vals = {}
        for x, i in inc.items():
            v = i[f] if f != "merchant_id" else i["merchant_id"]
            if v:
                vals.setdefault(v, []).append(x)
        for v in sorted(vals):
            cls = "Context" if f == "merchant_id" else classify(f, v, vals[v])
            iocs.append(ioc_row(f, v, vals[v], kind, cls))
    iocs.sort(key=lambda r: -r["risk_score"])
    cls_of = {(r["ioc_field"], r["value"]): r["classification"] for r in iocs}

    # --- graphs
    def node(kind, label, ids_cls, camp=""):
        return {"id": f"{kind}: {label}", "kind": kind, "label": label, "cls": ids_cls, "campaign": "", "title": f"{kind}: {label}"}

    def inc_node(x):
        i = inc[x]
        return {"id": x, "kind": "Incident", "label": x, "cls": "", "campaign": in_case.get(x, ""),
                "title": f"{x} | {i['incident_type']} | {i['timestamp']}"}

    def graph(ids, shared_only):
        nodes, edges, seen_n = [], [], set()
        for x in sorted(ids):
            nodes.append(inc_node(x))
            seen_n.add(x)
            for f, kind in FIELDS:
                v = inc[x][f]
                if not v:
                    continue
                if shared_only and not (f, v) in by_val.keys() and not infra(f, v):
                    continue
                if shared_only and (f, v) in by_val and len(by_val[(f, v)]) < 2:
                    continue
                cls = cls_of.get((f, v), "Suspicious indicator")
                nid = f"{kind}: {v}"
                if nid not in seen_n:
                    seen_n.add(nid)
                    nodes.append(node(kind, v, cls))
                edges.append({"s": nid, "t": x, "label": EDGE_LABEL[f], "cls": cls})
        layout(nodes, edges)
        return {"nodes": nodes, "edges": edges}

    graphs = {"ALL": graph(list(inc), True)}
    for c in campaigns:
        graphs[c["id"]] = graph(c["incidents"], False)
    shared_nodes = [f"{dict(FIELDS)[l['type']]}: {l['value']}" for l in links]
    anchors = {c["id"]: c.pop("anchor") for c in campaigns}
    for c in campaigns:
        c.pop("victims", None)
    return {"anchors": anchors, "iocs": iocs, "links": links, "shared_nodes": shared_nodes, "campaigns": campaigns,
            "graphs": graphs, "generated": ref.strftime("%Y-%m-%d %H:%M")}


def layout(nodes, edges):
    """Small deterministic spring layout, scaled to 0..1."""
    n = len(nodes)
    if not n:
        return
    pos = {nd["id"]: [0.5 + 0.4 * math.cos(2 * math.pi * k / n), 0.5 + 0.4 * math.sin(2 * math.pi * k / n)]
           for k, nd in enumerate(nodes)}
    kk = math.sqrt(1.0 / n)
    t = 0.12
    for _ in range(80):
        disp = {k: [0.0, 0.0] for k in pos}
        ids = list(pos)
        for a in range(n):
            for b in range(a + 1, n):
                dx, dy = pos[ids[a]][0] - pos[ids[b]][0], pos[ids[a]][1] - pos[ids[b]][1]
                d = math.hypot(dx, dy) or 0.01
                f = kk * kk / d
                disp[ids[a]][0] += dx / d * f; disp[ids[a]][1] += dy / d * f
                disp[ids[b]][0] -= dx / d * f; disp[ids[b]][1] -= dy / d * f
        for e in edges:
            dx, dy = pos[e["s"]][0] - pos[e["t"]][0], pos[e["s"]][1] - pos[e["t"]][1]
            d = math.hypot(dx, dy) or 0.01
            f = d * d / kk
            disp[e["s"]][0] -= dx / d * f; disp[e["s"]][1] -= dy / d * f
            disp[e["t"]][0] += dx / d * f; disp[e["t"]][1] += dy / d * f
        for k in pos:
            d = math.hypot(*disp[k]) or 0.01
            pos[k][0] += disp[k][0] / d * min(d, t)
            pos[k][1] += disp[k][1] / d * min(d, t)
        t *= 0.95
    xs = [p[0] for p in pos.values()]; ys = [p[1] for p in pos.values()]
    x0, x1, y0, y1 = min(xs), max(xs), min(ys), max(ys)
    for nd in nodes:
        p = pos[nd["id"]]
        nd["x"] = round((p[0] - x0) / ((x1 - x0) or 1), 4)
        nd["y"] = round((p[1] - y0) / ((y1 - y0) or 1), 4)


def report_md(c, ref):
    link_rows = "\n".join(f"| {TYPE_WORD[l['type']]} | {l['value']} | {', '.join(l['incidents'])} |" for l in c["links"]) or "| none yet | - | - |"
    b = c["breakdown"]
    ev = c["evidence"]
    rows = "\n".join(f"| {e['incident_id']} | {e['timestamp'][5:]} | {e['merchant_id']} {e['merchant_name']} | {e['beneficiary_account']} | "
                     f"{e['qr_id']} | {e['device_id']} | {e['ip_address']} | {e['qr_verdict']} |" for e in ev)
    mism = "\n".join(f"- {e['incident_id']}: {e['mismatch_reason']}" for e in ev if e["mismatch_reason"])
    victims = (f"**Possible unreported victims:** {len(c['victims'])} transaction(s) touch the same indicators without a complaint: "
               f"{', '.join(c['victims'])}.\n\n") if c["victims"] else ""
    steps = "\n".join(f"{k}. {r}" for k, r in enumerate(c["recommendations"], 1))
    return (f"# Prohori Intelligence Report - {c['id']}\n_Generated {ref.strftime('%Y-%m-%d %H:%M')} | Classification: INTERNAL - synthetic demo data_\n\n"
            f"## 1. Summary\n- **Risk:** {c['risk']} ({num(c['score'])}/100)\n- **Confidence:** {c['confidence']} - {c['confidence_reason']}\n"
            f"- **Related incidents:** {len(c['incidents'])} ({', '.join(c['incidents'])})\n"
            f"- **Affected merchants:** {len(c['merchants'])} ({', '.join(c['merchants'])})\n"
            f"- **Observed window:** {c['first']} to {c['last']}\n- **Detection:** {c['detection']}\n- **Status:** {c['status']}\n\n"
            f"## 2. Shared indicators (IOCs)\n| Type | Indicator | Incidents |\n|---|---|---|\n{link_rows}\n\n"
            f"## 3. Risk score breakdown\n| Factor | Points |\n|---|---|\n"
            f"| Multiple incident association (30) | {num(b['multi_incident'])} |\n| Shared beneficiary (25) | {num(b['shared_beneficiary'])} |\n"
            f"| QR identity mismatch (20) | {num(b['qr_mismatch'])} |\n| Recent suspicious activity (15) | {num(b['recent_activity'])} |\n"
            f"| Device/IP association (10) | {num(b['device_ip'])} |\n| **Total** | **{num(c['score'])}** |\n\n"
            f"## 4. Supporting evidence\n| Incident | Time | Merchant | Beneficiary | QR | Device | IP | Verdict |\n|---|---|---|---|---|---|---|---|\n{rows}\n\n"
            f"**Mismatch details:**\n{mism}\n\n{victims}"
            f"## 5. Recommended investigation steps\n{steps}\n\n## 6. Analyst note\n{NOTE}")
