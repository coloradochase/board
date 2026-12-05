"""Put charges into the Finances "To review" list, where Chase checks or X's them.
Uses clasp's saved Google sign-in (project owner), like publish_rules.py.

Usage: python3 -I tools/add_review.py charges.json
charges.json: {"batch": "Orlando Expenses", "charges": [
    {"date": "2026-11-14", "who": "Hilton Orlando", "amount": 412.18,
     "what": "Hotel, 2 nights", "category": "Travel", "source": "Visa 1234"}, ...]}
Prints only counts, never tokens."""
import json, sys, os, ssl, time, re, urllib.request, urllib.parse

CTX = ssl.create_default_context(cafile="/etc/ssl/cert.pem")
PROJECT = "chasyn-board"
spec = json.load(open(sys.argv[1]))
batch = str(spec["batch"]).strip()[:80]
assert batch, "batch name is required"

tok = json.load(open(os.path.expanduser("~/.clasprc.json")))["tokens"]["default"]
body = urllib.parse.urlencode({"client_id": tok["client_id"], "client_secret": tok["client_secret"],
                               "refresh_token": tok["refresh_token"], "grant_type": "refresh_token"}).encode()
access = json.load(urllib.request.urlopen("https://oauth2.googleapis.com/token", body, context=CTX))["access_token"]
URL = "https://firestore.googleapis.com/v1/projects/%s/databases/(default)/documents/payReview" % PROJECT
HDR = {"Authorization": "Bearer " + access, "X-Goog-User-Project": PROJECT, "Content-Type": "application/json"}

def field(v):
    if isinstance(v, bool): return {"booleanValue": v}
    if isinstance(v, (int, float)): return {"doubleValue": float(v)}
    return {"stringValue": str(v)}

ok = 0
for i, c in enumerate(spec["charges"]):
    date = str(c.get("date", ""))
    if not re.match(r"^\d{4}-\d{2}-\d{2}$", date):
        print("skipped (bad date):", i); continue
    d = {"batch": batch, "date": date, "amount": round(abs(float(c.get("amount", 0))), 2), "decision": "",
         "who": str(c.get("who", ""))[:120], "what": str(c.get("what", ""))[:200],
         "currency": str(c.get("currency", "USD"))[:3].upper(), "category": str(c.get("category", ""))[:40],
         "source": str(c.get("source", ""))[:80], "createdAt": int(time.time() * 1000) + i}
    d = {k: v for k, v in d.items() if v != "" or k == "decision"}
    req = urllib.request.Request(URL, data=json.dumps({"fields": {k: field(v) for k, v in d.items()}}).encode(), method="POST", headers=HDR)
    urllib.request.urlopen(req, context=CTX); ok += 1
print("added %d of %d charges to '%s'" % (ok, len(spec["charges"]), batch))
