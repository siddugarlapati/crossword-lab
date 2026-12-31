"""Focused synthetic regression checks; no real held-out data read."""
import unittest
from engine.model import load_day, tokens, PERSONAS, answer_form, headline_excerpt, repair_multiple_blanks
from engine.policy import CreatorPolicy
from engine.player import PersonaSolver

class TestCalibration(unittest.TestCase):
    def test_generated_candidates_are_source_backed_and_diverse(self):
        names = ["TIGER","ZEBRA","LION","BEAR","WHALE","RHINO","OTTER","PANDA"]
        raw_day={"date":"2025-01-01","articles":[{
            "title":"Alpha Bravo announces five conservation projects",
            "headline":"Alpha Bravo announces five conservation projects",
            "summary":" ".join(names),
            "topic":"current_affairs",
            "published_date":"2025-01-01",
            "url":"https://example.com/example",
            "candidates":[{"answer":n,"clue":"A reported animal"} for n in names]
        }]}
        candidates,_=load_day(raw_day)
        generated=[c for c in candidates if c.answer not in names]
        self.assertLessEqual(len(generated),2)
        self.assertGreaterEqual(len(generated),1)
        self.assertFalse({"ALPHA","BRAVO"} <= {c.answer for c in generated})
        self.assertTrue({"FIVE","ANNOUNCES"}.isdisjoint(c.answer for c in generated))
        for c in generated:
            self.assertTrue(c.headline_accessible)
            self.assertIn(c.answer.lower(),tokens(c.headline))
            self.assertEqual("2025-01-01",c.source["published_date"])
            self.assertNotIn(c.answer,answer_form(c.clue))

    def test_repeated_blank_uses_single_source_grounded_gap(self):
        body="Goods exports increased during November; the market report states capital goods have high demand across industries."
        clue=repair_multiple_blanks("___ exports and capital ___", "GOODS", body)
        self.assertEqual(1,clue.count("___"))
        self.assertNotIn("GOODS",answer_form(clue))
        from_url=repair_multiple_blanks("goods ___ http://example.com/goods", "GOODS", body+" https://example.com/goods")
        self.assertNotIn("://",from_url)
        self.assertNotIn("GOODS",answer_form(from_url))

    def test_excerpt_uses_whole_tokens_and_masks_answer(self):
        title="One story from India about T20I cricket Alpha Bravo and Charlie at Jaipur"
        excerpt=headline_excerpt(title,"ALPHA",max_words=7)
        self.assertNotIn("ALPHA",answer_form(excerpt))
        self.assertIn("___",excerpt)
        self.assertIn("T20I",excerpt)
        self.assertLessEqual(len(excerpt.replace("…","").split()),7)

    def test_publisher_title_is_the_only_public_headline(self):
        names=["TIGER","ZEBRA","LION","BEAR","WHALE","RHINO","OTTER","PANDA"]
        _,articles=load_day({"date":"2025-01-01","articles":[{
            "title":"Morning briefing","headline":"Private paraphrase includes TIGER",
            "summary":" ".join(names),"topic":"current_affairs",
            "published_date":"2025-01-01","url":"https://example.com/example",
            "candidates":[{"answer":n,"clue":"Reported animal"} for n in names]
        }]})
        self.assertEqual("Morning briefing",articles[0]["headline"])

    def test_exact_phrase_completion_uses_only_allowed_passage(self):
        word={"id":"1A","direction":"across","row":1,"col":1,"clue":"City council approved the ___ budget","length":5}
        view={"puzzle_id":"test","news_date":"2025-01-01","grid":[".....####"]+["#########"]*8,"words":[word]}
        visible=[{"headline":"City council approved the urban budget","body":""}]
        solver=PersonaSolver(view,visible)
        self.assertEqual("URBAN",solver.propose(word).guess)
        self.assertEqual(90.0,solver.propose(word).confidence)
        # A crossing that conflicts with the exact phrase must prevent that answer.
        solver.board[(0,0)]="R"
        self.assertNotEqual("URBAN",solver.propose(word).guess)
        other=PersonaSolver(view,[{"headline":"An unrelated sports story","body":""}])
        self.assertNotEqual("URBAN",other.propose(word).guess)

    def test_quota_follows_player_feedback(self):
        def observations(solved):
            return {"words":[{"id":"1A","topic":"sports","answer":"CAT"}],"plays":[
                {"persona":p,"words_solved":solved,"attempts":[]} for p in PERSONAS
            ]}
        easy=CreatorPolicy(); hard=CreatorPolicy()
        start=easy.headline_target
        easy.learn(observations(8)); hard.learn(observations(2))
        self.assertLess(easy.headline_target,start)
        self.assertGreater(hard.headline_target,start)
        for _ in range(100):
            easy.learn(observations(8)); hard.learn(observations(2))
        self.assertEqual(1.0,easy.headline_target)
        self.assertEqual(6.5,hard.headline_target)

    def test_player_new_instance_does_not_inherit_crossing_state(self):
        view={"words":[{"id":"1A","direction":"across","row":1,"col":1,"clue":"City ___ approved","length":7}]}
        a=PersonaSolver(view,[{"headline":"City council approved","body":""}])
        a.feedback(view["words"][0],"COUNCIL",True)
        self.assertTrue(a.board)
        b=PersonaSolver(view,[{"headline":"City council approved","body":""}])
        self.assertFalse(b.board)
        self.assertFalse(b.attempted)

if __name__=="__main__":
    unittest.main()
