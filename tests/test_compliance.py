import tempfile
import unittest
from pathlib import Path
from datetime import timedelta
from unittest.mock import patch
from compliance import Compliance,source_rules,today,filehash

class ComplianceTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.c=Compliance(Path(t.name)/"c.db")
        self.v=Path(t.name)/"v.mp4";self.v.write_bytes(b"test")
        self.h=filehash(self.v);now=today().isoformat();end=(today()+timedelta(days=10)).isoformat()
        sources={k:dict(url=url,version=now,evidence_hash="a"*64,summary="Reviewed synthetic policy fixture") for k,url in source_rules("youtube",[]).items()}
        self.c.snapshot(dict(id="policy",reviewer="r",platform="youtube",providers=[],reviewed=now,expires=end,sources=sources,operator_verified_current_sources=True))
        self.c.grant(dict(id="g",creator="creator",reviewer="r",holder="owner",asset_hash=self.h,evidence_hash="b"*64,notes="Reviewed test rights evidence",kind="video",rights=["reproduce","adapt","distribute","commercial"],platforms=["youtube"],territories=["WORLDWIDE"],start=now,end=end,signed_or_original_evidence_reviewed=True,no_deceptive_endorsement=True))
        self.c.provenance(dict(id="prov",manifest_hash="c"*64,verification_report_hash="d"*64,operator_reviewed_verifier_report=True,status="missing_credentials"),self.v)
        with patch("compliance.fingerprint",return_value={"sha256":self.h,"frames":["0"*16]*5}):
            self.c.screen(dict(id="screen",authorized_screening=True),self.v)
        days=[dict(day=(today()-timedelta(days=6-i)).isoformat(),views=100,ad_impressions=100,ad_clicks=1) for i in range(7)]
        self.c.traffic(dict(id="traffic",creator="creator",channel="channel",evidence_hash="e"*64,authorized_aggregate_report=True,days=days))
        self.m=dict(id="release",creator="creator",reviewer="r",channel="channel",platform="youtube",providers=[],snapshot="policy",release_hash="f"*64,inventory_evidence_hash="1"*64,checks={k:dict(decision="pass",evidence_hash="2"*64,notes="Reviewed synthetic check fixture") for k in sources},territories=["WORLDWIDE"],start=now,end=end,grants=["g"],all_assets_declared=True,no_deceptive_endorsement=True,real_likeness=False,replicated_voice=False,brand_use=False,music=False,synthetic=True,native_ai_disclosure_ready=True,paid_promotion=False,made_for_kids=False,provenance="prov",screen="screen",traffic="traffic",human_approved=True)
    def gate(self):return self.c.gate("release",self.v,"f"*64,"youtube","channel","creator",True,False)
    def test_gate_and_revocation(self):
        self.c.review(self.m,self.v);self.assertIn("pass",self.gate()["status"])
        self.c.revoke(dict(id="g",reason="Withdrawn test permission grant",evidence_hash="3"*64))
        with self.assertRaises(ValueError):self.gate()
    def test_missing_voice_and_disclosure(self):
        with self.assertRaises(ValueError):self.c.review(dict(self.m,replicated_voice=True),self.v)
        with self.assertRaises(ValueError):self.c.review(dict(self.m,native_ai_disclosure_ready=False),self.v)
    def test_claim_and_hash(self):
        self.c.review(self.m,self.v)
        self.c.claim(dict(id="claim",reviewer="r",target_hash=self.h,notice_hash="4"*64,kind="copyright",notes="Synthetic notice for test fixture"))
        with self.assertRaises(ValueError):self.gate()
        with self.assertRaises(ValueError):self.c.claim_event(dict(id="invalid",claim="claim",reviewer="r",evidence_hash="5"*64,notes="Invalid direct closing transition",state="resolved_closed"))
    def test_scope(self):
        with self.assertRaises(ValueError):self.c.review(dict(self.m,territories=["US"]),self.v)
        self.c.review(self.m,self.v)
        self.v.write_bytes(b"changed")
        with self.assertRaises(ValueError):self.gate()
