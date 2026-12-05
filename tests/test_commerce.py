import tempfile
import unittest
from pathlib import Path
from datetime import date
from commerce import Commerce

class CommercialTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.c = Commerce(Path(self.tmp.name)/"ledger.db")
        self.video = Path(self.tmp.name)/"movie.mp4"
        self.video.write_bytes(b"test video bytes")
        self.c.actor(dict(id="actor",kind="licensed_performer",name="Test performer",reviewed_by_operator=True,review_notes="Reviewed fictional test fixture only"))
        self.c.license(dict(id="grant",actor_id="actor",creator="creator",payee="performer",reviewer="reviewer",agreement_sha256="a"*64,verified_contract_by_operator=True,commercial_ai_video=True,advertising=True,territory="worldwide",platforms=["youtube"],royalty_bps=2000,starts="2020-01-01",expires="2099-01-01",review_notes="Reviewed fixture contract for unit testing"))
        self.m = dict(id="r1",project="movie",revision=1,creator="creator",reviewer="reviewer",channel="UC_test",platform="youtube",platform_fee_bps=1000,actors=[dict(actor_id="actor",license_id="grant")],synthetic=True,made_for_kids=False,title="Original test story",description="Test",script="An original dramatic story about an imaginary world",originality_notes="Reviewed original narrative and editing choices",rights_notes="Reviewed the mock asset rights manifest",asset_rights_evidence_sha256="b"*64,eligibility_evidence_sha256="c"*64,all_cast_declared=True,all_media_rights_reviewed=True,originality_reviewed=True,no_deceptive_endorsement=True,channel_owner_approved=True,advertising_eligibility_reviewed=True)

    def test_full_workflow(self):
        self.c.review(self.m,self.video)
        self.assertTrue(self.c.handoff("r1",self.video)["native_disclosure_required"])
        self.c.record_publication(dict(id="r1",remote_id="video",platform="youtube",channel="UC_test",publication_evidence_sha256="d"*64,operator_verified=True,native_disclosure_checked=True),self.video)
        d=dict(id="receipt",release="r1",remote_id="video",platform="youtube",channel="UC_test",report_sha256="e"*64,operator_verified_final_report=True,minor_units=1001,currency="USD",start="2020-01-01",end="2020-01-31")
        r=self.c.revenue(d)
        self.assertEqual([200,100,701],[x["minor_units"] for x in r["allocations"]])
        with self.assertRaises(ValueError): self.c.revenue(dict(d,id="another"))
        self.c.settlement(dict(id="receipt",currency="USD",allocations=r["allocations"],payment_evidence_sha256="f"*64,operator_verified_external_payment=True))
        self.assertTrue(all(x["state"]=="externally_paid" for x in self.c.dashboard()))
        self.assertTrue(self.c.graph()["edges"])

    def test_revocation_and_hash(self):
        self.c.review(self.m,self.video)
        self.video.write_bytes(b"changed")
        with self.assertRaises(ValueError): self.c.handoff("r1",self.video)
        self.video.write_bytes(b"test video bytes")
        self.c.revoke(dict(id="grant",reason="Test rights holder withdrew consent"))
        with self.assertRaises(ValueError): self.c.handoff("r1",self.video)

    def test_scope_and_review(self):
        with self.assertRaises(ValueError): self.c.review(dict(self.m,platform="instagram"),self.video)
        with self.assertRaises(ValueError): self.c.review(dict(self.m,reviewer="creator"),self.video)
        with self.assertRaises(ValueError): self.c.review(dict(self.m,originality_reviewed=False),self.video)

    def test_repetition(self):
        self.c.review(self.m,self.video)
        with self.assertRaises(ValueError): self.c.review(dict(self.m,id="r2",project="other"),self.video)

if __name__ == "__main__":
    unittest.main()
