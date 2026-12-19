"""QR intelligence: turns individual QR scans into phishing (quishing) campaigns.

Dangerous web-link scans (risk 60+) that point at the same server are one campaign.
"""
import re

IP_RE = re.compile(r"^\d{1,3}(\.\d{1,3}){3}$")


def campaigns(scans, shorteners):
    sh = set(shorteners)
    groups = {}
    for s in scans:
        if s["qr_type"] == "Web link" and s["score"] >= 60 and s["hosting_ip"]:
            groups.setdefault(s["hosting_ip"], []).append(s)
    out = []
    for ip, xs in groups.items():
        if len(xs) < 2:
            continue
        out.append({
            "scans": [x["scan_id"] for x in xs],
            "domains": sorted({x["domain"] for x in xs if x["domain"] not in sh}),
            "short_links": sorted({x["payload"] for x in xs if x["domain"] in sh}),
            "hosting_ips": [ip],
            "merchants": sorted({x["merchant_id"] for x in xs if x["merchant_id"]}),
            "first": min(x["timestamp"] for x in xs), "last": max(x["timestamp"] for x in xs),
            "max_score": max(x["score"] for x in xs),
            "imitates": sorted({x["imitates"] for x in xs if x["imitates"]})})
    out.sort(key=lambda c: (-len(c["scans"]), c["first"]))
    for i, c in enumerate(out, 1):
        c["id"] = f"PRH-QC-{i:03d}"
    return out


def known_ip(scans, domain, payload, shorteners):
    """Server address of a link: reuse what earlier scans learned, or the host itself if it is a raw IP."""
    if IP_RE.match(domain):
        return domain
    key = payload if domain in set(shorteners) else None
    for s in scans:
        if s["hosting_ip"] and ((key and s["payload"] == key) or (not key and s["domain"] == domain)):
            return s["hosting_ip"]
    return ""


def payment_check(merchant, acc, qr, crc_ok):
    """Score a payment QR against the shop's registered account and approved QR (done on the server, not trusted from the browser)."""
    reasons = []
    if acc != merchant["registered_account"]:
        reasons.append(f"Pays {acc}, not the shop's account {merchant['registered_account']}")
    if qr and qr != merchant["approved_qr_id"]:
        reasons.append(f"QR ID {qr} is not the shop's approved QR {merchant['approved_qr_id']}")
    if not crc_ok:
        reasons.append("QR data was altered (checksum failed)")
    if not reasons:
        reasons.append("Matches the registered shop")
    bad = len(reasons) > 1 or reasons[0] != "Matches the registered shop"
    if acc != merchant["registered_account"]:
        score = 90
    elif not crc_ok:
        score = 80
    elif bad:
        score = 40
    else:
        score = 0
    verdict = "Dangerous" if score >= 60 else "Suspicious" if score >= 30 else "Looks safe"
    return score, verdict, reasons
