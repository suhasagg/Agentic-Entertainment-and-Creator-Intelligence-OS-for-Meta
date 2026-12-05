import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from video_intelligence import Intelligence

class VideoIntelligenceTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.i=Intelligence(Path(t.name)/"v.db")
        self.v=dict(id="v",creator="creator",project="p",performer="actor",revision=1,rights_reviewed=True,performer_authorized=True,consent_scope="aggregate_creative_analytics",genre="action",scenes=[dict(id="s1",start=0,end=10,tag="dialogue"),dict(id="s2",start=10,end=20,tag="action")])
        self.info=dict(duration=20,width=640,height=480,codec="h264",audio=True,video_hash="a"*64)
        self.quality=dict(dark_fraction=0,bright_fraction=0,hard_cut_candidates=[],audio=None)
        self.register(self.v)
        self.m=dict(id="m",video="v",remote="remote",channel="channel",platform="youtube",authorized_aggregate_report=True,start="2020-01-01",end="2020-01-31",views=1000,watch_seconds=10000,completions=400,likes=30,shares=20,comments=10,evidence_hash="b"*64,retention=[dict(second=0,ratio=1),dict(second=10,ratio=.7),dict(second=20,ratio=.4)])
        self.i.import_metrics(self.m)
    def register(self,v):
        with patch("video_intelligence.probe",return_value=self.info),patch("video_intelligence.analyze_media",return_value=self.quality):self.i.register(v,"mock.mp4")
    def test_retention_and_feedback(self):
        self.i.feedback(dict(id="f",video="v",authorized_anonymized_feedback=True,comments=["great","boring","unknown"]))
        r=self.i.report("v","m")
        self.assertEqual(r["average_watch_seconds"],10)
        self.assertAlmostEqual(r["scenes"][0]["drop"],.3)
        self.assertEqual(r["sentiment"]["positive"],1)
        self.assertEqual(len(r["recommendations"]),2)
        self.assertTrue(self.i.graph("creator","dialogue")["evidence"])
        self.assertEqual(self.i.refine(dict(id="draft",video="v",metric="m",reviewer="reviewer",approved_for_draft_only=True,direction="Test tighter dialogue"))["status"],"draft_brief_not_rendered_not_published")
    def test_duplicate_and_rights(self):
        with self.assertRaises(ValueError):self.i.import_metrics(dict(self.m,id="new"))
        with self.assertRaises(ValueError):self.register(dict(self.v,id="new",performer_authorized=False))
    def test_hold(self):
        self.i.annotations(dict(id="a",video="v",operator_reviewed=True,items=[dict(scene="s1",kind="brand_safety",severity="hold",note="review required",source="human")]))
        with self.assertRaises(ValueError):self.i.refine(dict(id="draft",video="v",metric="m",reviewer="reviewer",approved_for_draft_only=True,direction="new"))
    def test_experiment(self):
        self.register(dict(self.v,id="variant",revision=2))
        self.i.import_metrics(dict(self.m,id="variantm",video="variant",remote="remote2",completions=600))
        r=self.i.experiment(dict(id="e",control="m",variant="variantm",preregistered_randomized_disjoint_assignment=True,primary_metric="completion_rate",assignment_evidence_hash="c"*64))
        self.assertEqual(r["outcome"],"variant_positive")
        self.assertEqual(self.i.forecast("creator","youtube")["status"],"insufficient_history")
