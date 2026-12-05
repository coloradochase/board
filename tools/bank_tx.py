"""List bank charges the Plaid sync stored in Firestore (bankTx), for Claude to search.
Uses clasp's saved Google sign-in (project owner), like publish_rules.py.

Usage: python3 -I tools/bank_tx.py 2026-11-10 2026-11-20 [words to match ...]
Prints one line per charge: date | amount | merchant / name | city, region | account | id
Positive amounts are money out, negative are money in (Plaid's convention). Never prints tokens."""
import json, sys, os, ssl, urllib.request, urllib.parse

CTX = ssl.create_default_context(cafile="/etc/ssl/cert.pem")
PROJECT = "chasyn-board"
start, end = sys.argv[1], sys.argv[2]
words = [w.lower() for w in sys.argv[3:]]

tok = json.load(open(os.path.expanduser("~/.clasprc.json")))["tokens"]["default"]
body = urllib.parse.urlencode({"client_id": tok["client_id"], "client_secret": tok["client_secret"],
                               "refresh_token": tok["refresh_token"], "grant_type": "refresh_token"}).encode()
access = json.load(urllib.request.urlopen("https://oauth2.googleapis.com/token", body, context=CTX))["access_token"]
url = "https://firestore.googleapis.com/v1/projects/%s/databases/(default)/documents:runQuery" % PROJECT
q = {"structuredQuery": {"from": [{"collectionId": "bankTx"}],
     "where": {"compositeFilter": {"op": "AND", "filters": [
         {"fieldFilter": {"field": {"fieldPath": "date"}, "op": "GREATER_THAN_OR_EQUAL", "value": {"stringValue": start}}},
         {"fieldFilter": {"field": {"fieldPath": "date"}, "op": "LESS_THAN_OR_EQUAL", "value": {"stringValue": end}}}]}},
     "orderBy": [{"field": {"fieldPath": "date"}}], "limit": 2000}}
req = urllib.request.Request(url, data=json.dumps(q).encode(), method="POST",
                             headers={"Authorization": "Bearer " + access, "X-Goog-User-Project": PROJECT, "Content-Type": "application/json"})
rows = json.load(urllib.request.urlopen(req, context=CTX))

def val(f, k):
    v = f.get(k, {})
    for t in ("stringValue", "doubleValue", "integerValue", "booleanValue"):
        if t in v: return v[t]
    return ""

n = 0
for r in rows:
    d = r.get("document")
    if not d: continue
    f = d["fields"]
    line = " | ".join([str(val(f, "date")), "%.2f" % float(val(f, "amount") or 0),
                       (val(f, "merchant") or val(f, "name")) + (" / " + val(f, "name") if val(f, "merchant") and val(f, "name") != val(f, "merchant") else ""),
                       ", ".join(x for x in [val(f, "city"), val(f, "region")] if x), str(val(f, "category")),
                       str(val(f, "account")) + (" (pending)" if val(f, "pending") is True else ""), d["name"].split("/")[-1]])
    if words and not any(w in line.lower() for w in words): continue
    print(line); n += 1
print("-- %d charges" % n)
