"""Does what publishRules() in Code.gs does, using clasp's saved Google sign-in.
Usage (from the repo root): python3 -I tools/publish_rules.py firestore.rules
Prints only status, never tokens."""
import json, sys, urllib.request, urllib.parse, urllib.error, os, ssl
CTX = ssl.create_default_context(cafile="/etc/ssl/cert.pem")

PROJECT = "chasyn-board"
rules_text = open(sys.argv[1]).read()
tok = json.load(open(os.path.expanduser("~/.clasprc.json")))["tokens"]["default"]

def refresh():
    body = urllib.parse.urlencode({"client_id": tok["client_id"], "client_secret": tok["client_secret"],
                                   "refresh_token": tok["refresh_token"], "grant_type": "refresh_token"}).encode()
    with urllib.request.urlopen("https://oauth2.googleapis.com/token", body, context=CTX) as r:
        return json.load(r)["access_token"]

access = refresh()
api = "https://firebaserules.googleapis.com/v1/projects/" + PROJECT

def call(method, url, body=None):
    req = urllib.request.Request(url, method=method, data=json.dumps(body).encode() if body is not None else None,
                                 headers={"Authorization": "Bearer " + access, "X-Goog-User-Project": PROJECT,
                                          "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req, context=CTX) as r:
            return r.status, json.load(r)
    except urllib.error.HTTPError as e:
        return e.code, e.read().decode()[:500]

STORAGE = os.path.basename(sys.argv[1]) == "storage.rules"
REL = "firebase.storage/%s.firebasestorage.app" % PROJECT if STORAGE else "cloud.firestore"
code, cur = call("GET", api + "/releases/" + REL)
print("current release:", code, cur.get("rulesetName") if isinstance(cur, dict) else cur)
code, rs = call("POST", api + "/rulesets", {"source": {"files": [{"name": os.path.basename(sys.argv[1]), "content": rules_text}]}})
if code >= 300:
    sys.exit("ruleset failed: %s %s" % (code, rs))
print("new ruleset:", rs["name"])
code, rel = call("PATCH", api + "/releases/" + REL,
                 {"release": {"name": "projects/%s/releases/%s" % (PROJECT, REL), "rulesetName": rs["name"]}})
if code >= 300:
    sys.exit("release failed: %s %s" % (code, rel))
print("released:", rel.get("rulesetName"))
