"""Local operator-only commercial rights, release and accounting workspace.
No identity verification, payment execution or platform approval is implied.
Keep the database private; never expose this CLI as a public API.
"""
import argparse
import hashlib
import html
import json
import re
import sqlite3
import sys
import time
from contextlib import contextmanager
from datetime import date
from pathlib import Path

PLATFORMS = {"youtube", "instagram", "facebook"}
NOTICE = "AI-generated or altered fictional entertainment. Not a real event or endorsement."

def digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":"),
                                     ensure_ascii=False).encode()).hexdigest()

def file_hash(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()

def require(condition, message):
    if not condition:
        raise ValueError(message)

def identifier(value):
    require(isinstance(value, str) and re.fullmatch(r"[A-Za-z0-9_.-]{1,100}", value), "Invalid identifier")
    return value

def sha(value):
    require(isinstance(value, str) and re.fullmatch(r"[a-f0-9]{64}", value), "SHA-256 required")
    return value

def words(value):
    require(isinstance(value, str) and 20 <= len(value.strip()) <= 2000, "Meaningful review notes required")
    return set(re.findall(r"\w+", value.lower()))

class Commerce:
    def __init__(self, path):
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self.tx() as c:
            c.execute("CREATE TABLE IF NOT EXISTS records (kind TEXT, id TEXT, body TEXT NOT NULL, PRIMARY KEY(kind,id))")
            c.execute("CREATE TABLE IF NOT EXISTS audit (seq INTEGER PRIMARY KEY, ts INTEGER, action TEXT, target TEXT)")
        self.path.chmod(0o600)

    @contextmanager
    def tx(self):
        c = sqlite3.connect(self.path, timeout=10)
        try:
            c.execute("BEGIN IMMEDIATE")
            yield c
            c.commit()
        except BaseException:
            c.rollback()
            raise
        finally:
            c.close()

    def _put(self, c, kind, key, body):
        c.execute("INSERT INTO records VALUES (?,?,?)", (kind, identifier(key), json.dumps(body, sort_keys=True)))
        c.execute("INSERT INTO audit(ts,action,target) VALUES (?,?,?)", (int(time.time()), kind, key))
        return body

    def _get(self, c, kind, key):
        row = c.execute("SELECT body FROM records WHERE kind=? AND id=?", (kind, identifier(key))).fetchone()
        require(row is not None, "Unknown " + kind + ": " + key)
        return json.loads(row[0])

    def _all(self, c, kind):
        return [json.loads(row[0]) for row in c.execute("SELECT body FROM records WHERE kind=? ORDER BY id", (kind,))]

    def _exists(self, c, kind, key):
        return bool(c.execute("SELECT 1 FROM records WHERE kind=? AND id=?", (kind, key)).fetchone())

    def actor(self, d):
        identifier(d["id"])
        require(d["kind"] in {"fictional", "licensed_performer"}, "Unknown actor kind")
        require(isinstance(d["name"], str) and 0 < len(d["name"]) <= 150, "Invalid name")
        require(d.get("reviewed_by_operator") is True, "Operator review required")
        words(d["review_notes"])
        if d["kind"] == "fictional":
            require(d.get("no_real_person_imitation") is True, "Fictional actor must not imitate a real person")
        with self.tx() as c:
            return self._put(c, "actor", d["id"], d)

    def license(self, d):
        for k in ("id", "actor_id", "creator", "payee", "reviewer"):
            identifier(d[k])
        require(d["reviewer"] != d["creator"], "Independent rights reviewer required")
        sha(d["agreement_sha256"])
        require(d.get("verified_contract_by_operator") is True, "Review signed agreement outside this application")
        require(d.get("commercial_ai_video") is True and d.get("advertising") is True, "Commercial AI video and advertising rights required")
        require(d.get("territory") == "worldwide", "Worldwide release rights required; geofencing is not implemented")
        require(isinstance(d["platforms"], list) and d["platforms"] and set(d["platforms"]) <= PLATFORMS, "Invalid platforms")
        require(isinstance(d["royalty_bps"], int) and not isinstance(d["royalty_bps"], bool) and 0 <= d["royalty_bps"] <= 10000, "Invalid royalty basis points")
        require(date.fromisoformat(d["starts"]) <= date.fromisoformat(d["expires"]), "Invalid term")
        words(d["review_notes"])
        with self.tx() as c:
            require(self._get(c, "actor", d["actor_id"])["kind"] == "licensed_performer", "Licence is for a real performer")
            return self._put(c, "license", d["id"], d)

    def revoke(self, d):
        words(d["reason"])
        with self.tx() as c:
            self._get(c, "license", d["id"])
            return self._put(c, "revocation", d["id"], {"id": d["id"], "reason": d["reason"]})

    def marketplace(self, creator):
        identifier(creator)
        with self.tx() as c:
            today = date.today().isoformat()
            return {"actors": [{"id": a["id"], "name": a["name"], "kind": a["kind"]} for a in self._all(c, "actor")],
                    "available_licenses": [{"id": x["id"], "actor_id": x["actor_id"], "platforms": x["platforms"], "expires": x["expires"], "royalty_bps": x["royalty_bps"]} for x in self._all(c, "license") if x["creator"] == creator and x["starts"] <= today <= x["expires"] and not self._exists(c, "revocation", x["id"])]}

    def _rights(self, c, m):
        today = date.today().isoformat()
        shares = {}
        actors = m["actors"]
        require(isinstance(actors, list) and 1 <= len(actors) <= 50, "Declare all cast")
        seen = set()
        for cast in actors:
            a = self._get(c, "actor", cast["actor_id"])
            require(a["id"] not in seen, "Duplicate actor")
            seen.add(a["id"])
            if a["kind"] == "fictional":
                require(not cast.get("license_id"), "Fictional actor does not need likeness licence")
                continue
            l = self._get(c, "license", cast["license_id"])
            require(not self._exists(c, "revocation", l["id"]), "Licence revoked")
            require(l["actor_id"] == a["id"] and l["creator"] == m["creator"] and m["platform"] in l["platforms"] and l["starts"] <= today <= l["expires"], "Licence scope or term mismatch")
            shares[l["payee"]] = shares.get(l["payee"], 0) + l["royalty_bps"]
        require(sum(shares.values()) + m["platform_fee_bps"] <= 10000, "Royalties exceed net revenue")
        return shares

    def review(self, d, video):
        for k in ("id", "project", "creator", "reviewer", "channel"):
            identifier(d[k])
        require(d["reviewer"] != d["creator"], "Independent review required")
        require(d["platform"] in PLATFORMS, "Invalid destination")
        require(type(d["revision"]) is int and d["revision"] > 0, "Revision required")
        require(type(d["platform_fee_bps"]) is int and 0 <= d["platform_fee_bps"] <= 10000, "Invalid fee")
        for k in ("all_cast_declared", "all_media_rights_reviewed", "originality_reviewed", "no_deceptive_endorsement", "channel_owner_approved", "advertising_eligibility_reviewed"):
            require(d.get(k) is True, "Missing review: " + k)
        sha(d["asset_rights_evidence_sha256"])
        sha(d["eligibility_evidence_sha256"])
        require(type(d["synthetic"]) is bool and type(d["made_for_kids"]) is bool, "Explicit disclosure choices required")
        require(isinstance(d["title"], str) and 1 <= len(d["title"]) <= 100, "Invalid title")
        require(isinstance(d["description"], str) and len(d["description"]) <= 4500, "Invalid description")
        require(isinstance(d["script"], str) and len(d["script"]) <= 100000, "Invalid script")
        tokens = words(d["script"])
        words(d["originality_notes"])
        words(d["rights_notes"])
        video = Path(video)
        require(video.is_file() and video.suffix.lower() in {".mp4", ".mov", ".webm"}, "Video file required")
        m = dict(d, video_sha256=file_hash(video), script_sha256=digest(d["script"]),
                 disclosure=NOTICE if d["synthetic"] else "")
        # Do not retain the original script; token hashes are a lexical proxy, not a plagiarism detector.
        m.pop("script")
        m["token_hashes"] = sorted(digest(t) for t in tokens)
        with self.tx() as c:
            m["royalty_bps"] = self._rights(c, m)
            for old in self._all(c, "release"):
                if old["creator"] != m["creator"] or old["project"] == m["project"]:
                    continue
                previous = set(old["token_hashes"])
                current = set(m["token_hashes"])
                overlap = len(previous & current) / max(1, len(previous | current))
                require(old["video_sha256"] != m["video_sha256"] and overlap < 0.9,
                        "Possible duplicate or repetitive release; commercial review held")
            m["review_hash"] = digest(m)
            return self._put(c, "release", m["id"], m)

    def _checked(self, c, release, video):
        m = self._get(c, "release", release)
        require(m["video_sha256"] == file_hash(video), "Reviewed video has changed")
        require(self._rights(c, m) == m["royalty_bps"], "Royalty agreement changed")
        return m

    def handoff(self, release, video):
        with self.tx() as c:
            m = self._checked(c, release, video)
            return {"release": release, "review_hash": m["review_hash"], "destination": m["platform"],
                    "channel": m["channel"], "title": m["title"], "description": m["description"] + ("\n\n" + m["disclosure"] if m["disclosure"] else ""),
                    "synthetic": m["synthetic"], "made_for_kids": m["made_for_kids"],
                    "status": "operator_handoff_not_published", "native_disclosure_required": m["synthetic"]}

    def youtube_upload(self, release, video, client_secrets, confirm):
        require(confirm is True, "Explicit public upload confirmation required")
        from compliance import require_commercial_gate
        with self.tx() as c:
            m = self._checked(c, release, video)
            require_commercial_gate(release, video, m["review_hash"], "youtube", m["channel"], m["creator"], m["synthetic"], m["made_for_kids"])
        from google_auth_oauthlib.flow import InstalledAppFlow
        from googleapiclient.discovery import build
        from googleapiclient.http import MediaFileUpload
        flow = InstalledAppFlow.from_client_secrets_file(client_secrets, [
            "https://www.googleapis.com/auth/youtube.upload",
            "https://www.googleapis.com/auth/youtube.readonly"])
        credentials = flow.run_local_server(port=0)
        service = build("youtube", "v3", credentials=credentials, cache_discovery=False)
        channels = service.channels().list(part="id", mine=True).execute().get("items", [])
        with self.tx() as c:
            m = self._checked(c, release, video)
            require(m["platform"] == "youtube" and any(x["id"] == m["channel"] for x in channels), "Authorized channel mismatch")
            policy = require_commercial_gate(release, video, m["review_hash"], "youtube", m["channel"], m["creator"], m["synthetic"], m["made_for_kids"])
            require(not self._exists(c, "attempt", release) and not self._exists(c, "publication", release), "Existing attempt; reconcile manually")
            self._put(c, "attempt", release, {"id": release, "state": "pending_or_unknown", "review_hash": m["review_hash"]})
        # Never automatically restart an ambiguous upload.
        body = {"snippet": {"title": m["title"], "description": m["description"] + ("\n\n" + m["disclosure"] if m["disclosure"] else "")},
                "status": {"privacyStatus": "public", "containsSyntheticMedia": m["synthetic"], "selfDeclaredMadeForKids": m["made_for_kids"]}}
        require(m["video_sha256"] == file_hash(video), "Reviewed video changed before upload")
        body["paidProductPlacementDetails"] = {"hasPaidProductPlacement": policy["paid_promotion"]}
        req = service.videos().insert(part="snippet,status,paidProductPlacementDetails", body=body, media_body=MediaFileUpload(str(video), chunksize=8*1024*1024, resumable=True))
        result = None
        while result is None:
            _, result = req.next_chunk(num_retries=0)
        remote = identifier(result["id"])
        with self.tx() as c:
            return self._put(c, "publication", release, {"id": release, "remote_id": remote, "platform": "youtube", "channel": m["channel"], "privacy": result.get("status", {}).get("privacyStatus", "unknown"), "source": "api_response"})

    def record_publication(self, d, video):
        identifier(d["remote_id"])
        sha(d["publication_evidence_sha256"])
        require(d.get("operator_verified") is True and d.get("native_disclosure_checked") is True, "Operator must verify actual publication and native label")
        with self.tx() as c:
            m = self._checked(c, d["id"], video)
            require(d["platform"] == m["platform"] and d["channel"] == m["channel"], "Publication scope mismatch")
            return self._put(c, "publication", m["id"], dict(d, source="operator_verified"))

    def revenue(self, d):
        identifier(d["id"])
        sha(d["report_sha256"])
        require(d.get("operator_verified_final_report") is True, "Only verified final net receipts; estimates are not payable")
        require(type(d["minor_units"]) is int and 0 <= d["minor_units"] <= 10**15, "Use nonnegative integer minor units")
        require(re.fullmatch(r"[A-Z]{3}", d["currency"]), "ISO currency code required")
        start, end = date.fromisoformat(d["start"]), date.fromisoformat(d["end"])
        require(start <= end <= date.today(), "Invalid period")
        with self.tx() as c:
            m = self._get(c, "release", d["release"])
            p = self._get(c, "publication", d["release"])
            require(d["remote_id"] == p["remote_id"] and d["platform"] == m["platform"] and d["channel"] == m["channel"], "Revenue source mismatch")
            for old in self._all(c, "revenue"):
                same = (old["platform"], old["channel"], old["remote_id"]) == (d["platform"], d["channel"], d["remote_id"])
                require(not same or d["end"] < old["start"] or d["start"] > old["end"], "Overlapping receipt period")
            amount = d["minor_units"]
            payouts = [{"role": "licensor", "payee": k, "minor_units": amount * b // 10000} for k,b in sorted(m["royalty_bps"].items())]
            payouts.append({"role": "platform", "payee": "cineverse", "minor_units": amount * m["platform_fee_bps"] // 10000})
            payouts.append({"role": "creator", "payee": m["creator"], "minor_units": amount - sum(x["minor_units"] for x in payouts)})
            return self._put(c, "revenue", d["id"], dict(d, allocations=payouts, state="accounted_not_paid"))

    def settlement(self, d):
        sha(d["payment_evidence_sha256"])
        require(d.get("operator_verified_external_payment") is True, "External payment confirmation required")
        with self.tx() as c:
            r = self._get(c, "revenue", d["id"])
            require(d["allocations"] == r["allocations"] and d["currency"] == r["currency"], "Settlement must match exact allocation")
            return self._put(c, "settlement", d["id"], d)

    def graph(self):
        with self.tx() as c:
            nodes, edges = [], []
            for kind in ("actor", "license", "release", "publication", "revenue", "settlement", "revocation"):
                for row in self._all(c, kind):
                    key = kind + ":" + row["id"]
                    nodes.append({"id": key, "kind": kind})
                    refs = []
                    if kind == "license": refs.append(("actor", row["actor_id"], "licenses"))
                    if kind == "release":
                        for actor in row["actors"]:
                            refs.append(("actor", actor["actor_id"], "casts"))
                            if actor.get("license_id"): refs.append(("license", actor["license_id"], "authorized_by"))
                    if kind == "publication": refs.append(("release", row["id"], "publishes"))
                    if kind == "revenue": refs.append(("release", row["release"], "earns_from"))
                    if kind == "settlement": refs.append(("revenue", row["id"], "settles"))
                    if kind == "revocation": refs.append(("license", row["id"], "revokes"))
                    edges.extend({"source": key, "target": k+":"+v, "relation": rel} for k,v,rel in refs)
            return {"nodes": nodes, "edges": edges}

    def dashboard(self):
        with self.tx() as c:
            totals = {}
            for r in self._all(c, "revenue"):
                cur = r["currency"]
                state = "externally_paid" if self._exists(c, "settlement", r["id"]) else "accounted_not_paid"
                for item in r["allocations"]:
                    key = (cur, state, item["role"], item["payee"])
                    totals[key] = totals.get(key, 0) + item["minor_units"]
            return [{"currency": k[0], "state": k[1], "role": k[2], "payee": k[3], "minor_units": v} for k,v in sorted(totals.items())]

    def dashboard_html(self):
        rows = self.dashboard()
        keys = ("currency", "state", "role", "payee", "minor_units")
        return "<!doctype html><meta charset='utf-8'><title>Private creator revenue</title><style>body{font:16px system-ui;margin:2rem}td,th{padding:.6rem;border-bottom:1px solid #ddd;text-align:left}</style><h1>Creator revenue ledger</h1><p>Minor units per currency; verified imported receipts only.</p><table><thead><tr>" + "".join("<th>"+k+"</th>" for k in keys) + "</tr></thead><tbody>" + "".join("<tr>"+"".join("<td>"+html.escape(str(row[k]))+"</td>" for k in keys)+"</tr>" for row in rows) + "</tbody></table>"

def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--db", required=True)
    p.add_argument("action", choices=["actor","license","revoke","marketplace","review","handoff","youtube-upload","record-publication","revenue","settlement","graph","dashboard","dashboard-html"])
    p.add_argument("--input", help="JSON file for operator-reviewed records")
    p.add_argument("--video")
    p.add_argument("--release")
    p.add_argument("--creator")
    p.add_argument("--client-secrets")
    a = p.parse_args()
    c = Commerce(a.db)
    try:
        if a.action in {"actor","license","revoke","review","record-publication","revenue","settlement"}:
            require(a.input, "Input JSON required")
            d = json.loads(Path(a.input).read_text())
            require(isinstance(d, dict), "JSON object required")
            fn = getattr(c, a.action.replace("-", "_"))
            result = fn(d, a.video) if a.action in {"review","record-publication"} else fn(d)
        elif a.action == "marketplace": result = c.marketplace(a.creator)
        elif a.action == "handoff": result = c.handoff(a.release, a.video)
        elif a.action == "youtube-upload":
            require(a.client_secrets and a.video and a.release, "Upload arguments required")
            result = c.youtube_upload(a.release, a.video, a.client_secrets, input("Type PUBLIC UPLOAD to confirm: ") == "PUBLIC UPLOAD")
        else: result = getattr(c, a.action.replace("-", "_"))()
        print(result if isinstance(result, str) else json.dumps(result, indent=2))
    except (ValueError, KeyError, TypeError, sqlite3.IntegrityError) as e:
        print("Held: " + str(e), file=sys.stderr)
        sys.exit(2)

if __name__ == "__main__":
    main()
