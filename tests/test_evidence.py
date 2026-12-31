import unittest
from engine.evidence import digest, merge_bodies, evidence_report, require_full_evidence

class EvidenceTests(unittest.TestCase):
    def setUp(self):
        self.date="2026-12-23"
        self.url="https://example.test/sports"
        self.days=[{"date":self.date,"articles":[{"url":self.url,"published_date":self.date,"topic":"sports","summary":"Original summary"}]}]
        self.body="A genuine source text provided for the synthetic integrity test."
    def test_validated_full_body_is_counted(self):
        merged=merge_bodies(self.days,{self.url:{"body":self.body,"published_date":self.date,"sha256":digest(self.body)}})
        self.assertEqual(merged[0]["articles"][0]["body"],self.body)
        self.assertNotIn("body",self.days[0]["articles"][0])
        report=evidence_report(merged)
        self.assertTrue(report["complete"])
        self.assertEqual(report["full_bodies"],1)
        self.assertEqual(report["days"][0]["topics"]["sports"]["full"],1)
        require_full_evidence(report)
    def test_summary_not_counted_as_full(self):
        report=evidence_report(self.days)
        self.assertEqual(report["summary_only"],1)
        with self.assertRaises(ValueError):
            require_full_evidence(report)
    def test_digest_date_and_url_must_match(self):
        for date,sha,url in [("2026-12-24",digest(self.body),self.url),(self.date,"bad",self.url),(self.date,digest(self.body),"https://example.test/other")]:
            with self.assertRaises(ValueError):
                merge_bodies(self.days,{url:{"body":self.body,"published_date":date,"sha256":sha}})
    def test_other_topic_only_requires_headline(self):
        url="https://example.test/other"
        day={"date":self.date,"articles":[{"url":url,"published_date":self.date,"topic":"other","summary":"Summary"}]}
        report=evidence_report([day])
        self.assertFalse(report["missing"])
        self.assertEqual(report["own_topic_articles"],0)
        with self.assertRaises(ValueError): require_full_evidence(report)
