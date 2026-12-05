import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
from video_intelligence import Intelligence
from video_intelligence_advanced import Advanced,fit,probability,brier

class AdvancedTests(unittest.TestCase):
    def setUp(self):
        t=tempfile.TemporaryDirectory();self.addCleanup(t.cleanup)
        self.db=Advanced(Path(t.name)/"v.db")
        v=dict(id="v",creator="owner",project="p",performer="actor",revision=1,genre="action",franchise="world",scenes=[dict(id="s",start=0,end=10,tag="action",description="adventure")],media=dict(duration=10,video_hash="a"*64,audio=True),quality=dict(dark_fraction=0,hard_cut_candidates=[]))
        with self.db.tx() as c:
            self.db.put(c,"video","v",v);self.db.put(c,"video","v2",dict(v,id="v2",revision=2))
    def test_scope(self):
        with self.assertRaises(ValueError):self.db.owned_video("other","v")
    def test_trial(self):
        self.db.create_trial(dict(id="t",creator="owner",control="v",variant="v2",approved_private_experiment=True,max_participants=20))
        d=dict(trial="t",creator="owner",participant_token="random-test-token",participant_consent=True)
        a=self.db.assign(d);self.assertEqual(a,self.db.assign(d))
        self.db.outcome(dict(creator="owner",assignment=a["id"],completed=True,operator_verified=True))
        self.assertEqual(self.db.trial_results(dict(creator="owner",trial="t"))["status"],"incomplete_or_insufficient")
    def test_fit(self):
        w=fit([([1,-1],0),([1,1],1)]*20)
        self.assertGreater(probability(w[0]+w[1]),probability(w[0]-w[1]))
        self.assertEqual(brier([0,1],[0,1]),0)
    def test_semantic_search(self):
        with self.db.tx() as c:self.db.put(c,"embedding","e",dict(id="e",creator="owner",video="v",semantic="obs",model="test",entries=[dict(scene="s",text="action",vector=[1.,0.])]))
        with patch.dict("os.environ",{"VIDEO_EMBED_MODEL":"test"}),patch("video_intelligence_advanced.vector",return_value=[1.,0.]):
            r=self.db.semantic_search(dict(creator="owner",query="action",external_processing_authorized=True))
            self.assertEqual(r["evidence"][0]["scene"],"s")
            self.assertEqual(self.db.semantic_search(dict(creator="other",query="action",external_processing_authorized=True))["evidence"],[])
