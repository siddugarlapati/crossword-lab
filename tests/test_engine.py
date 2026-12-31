import copy
from datetime import date
import json
from pathlib import Path
import unittest

from engine.model import (load_day, mask_answer, answer_form, persona_evidence,
                          public_puzzle, PERSONAS)
from engine.grid import create_puzzle, State, add
from engine.player import PersonaSolver, play_puzzle
from engine.policy import CreatorPolicy
from engine.run import choose_dates, experiment
from engine.validation import validate
from engine.evidence import merge_bodies, load_body_map

ROOT=Path(__file__).resolve().parents[1]

class TestEngine(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.data=merge_bodies(json.loads((ROOT/"data/news.json").read_text()), load_body_map(ROOT/"data/pib_bodies.json"))
        cls.artifacts=experiment(cls.data,date(2026,12,31),require_full=True)

    def test_date_partition(self):
        train,final=choose_dates(self.data,date(2026,12,31))
        self.assertEqual(len(train),5)
        self.assertEqual(len(final),3)
        self.assertEqual(final[-1]["date"],"2026-12-30")
        self.assertTrue(set(x["date"] for x in train).isdisjoint(x["date"] for x in final))

    def test_missing_prior_date_rejected(self):
        with self.assertRaises(ValueError):
            choose_dates(self.data,date(2027,1,1))

    def test_duplicate_date_rejected(self):
        with self.assertRaises(ValueError):
            choose_dates(self.data+self.data[:1],date(2026,12,31))

    def test_every_emitted_puzzle_valid(self):
        puzzles=[p for name,p in self.artifacts.items() if name!="improvement_log.json"]
        self.assertEqual(len(puzzles),8)
        for p in puzzles:
            with self.subTest(puzzle=p["puzzle_id"]):
                self.assertTrue(validate(p))

    def test_mask_cross_token_leak(self):
        self.assertNotIn("GOA",answer_form(mask_answer("A goal or go again", "GOA")))

    def test_player_sees_neither_answers_nor_sources(self):
        puzzle=self.artifacts["final-1.json"]
        view=public_puzzle(puzzle)
        self.assertTrue(set("".join(view["grid"]))<={"#","."})
        for word in view["words"]:
            self.assertEqual(set(word),{"id","direction","row","col","clue","length"})
        with self.assertRaises(ValueError):
            PersonaSolver(puzzle,[])

    def test_persona_access_only_own_body(self):
        _,articles=load_day(self.data[0])
        for persona,(own,_) in PERSONAS.items():
            evidence=persona_evidence(articles,persona)
            for source,visible in zip(articles,evidence):
                self.assertEqual(set(visible),{"headline","body"})
                self.assertEqual(visible["body"],source["summary"] if source["topic"]==own else "")

    def test_full_body_optional(self):
        day=copy.deepcopy(self.data[0])
        article=day["articles"][0]
        article["body"]=article["summary"]+" Added authorized article body."
        _,articles=load_day(day)
        self.assertIn("Added authorized article body.",persona_evidence(articles,"sports_fan")[0]["body"])
        self.assertEqual("",persona_evidence(articles,"entertainment_fan")[0]["body"])

    def test_illegal_after_giveup_rejected(self):
        p=copy.deepcopy(self.artifacts["final-1.json"])
        sports=next(x for x in p["plays"] if x["persona"]=="sports_fan")
        sports.update(attempts=[{"word":w["id"],"guess":""} for w in p["words"][:4]],
                      gave_up=True,words_solved=0)
        with self.assertRaises(ValueError):
            validate(p)

    def test_leaky_clue_rejected(self):
        p=copy.deepcopy(self.artifacts["final-1.json"])
        p["words"][0]["clue"]="This is "+p["words"][0]["answer"]
        with self.assertRaises(ValueError):
            validate(p)

    def test_bad_grid_rejected(self):
        p=copy.deepcopy(self.artifacts["final-1.json"])
        p["grid"][0]="A"+p["grid"][0][1:]
        # Force discrepancy in case original letter happened to be A.
        p["words"][0]["row"]=10
        with self.assertRaises(ValueError):
            validate(p)

    def test_policy_depends_on_feedback_not_puzzle_identity(self):
        # Policy is driven by observed scores rather than round/date IDs.
        p=self.artifacts["train-1.json"]
        a=CreatorPolicy(); b=CreatorPolicy()
        p2=copy.deepcopy(p); p2["puzzle_id"]="unrelated"; p2["news_date"]="1990-01-01"
        self.assertEqual(a.learn(p)[1],b.learn(p2)[1])

    def test_no_holdout_learning_and_five_updates(self):
        log=self.artifacts["improvement_log.json"]
        self.assertEqual(len(log["rounds"]),5)
        for previous,current in zip(log["rounds"],log["rounds"][1:]):
            self.assertEqual(previous["after"],current["before"])
        self.assertEqual(log["rounds"][-1]["after"],log["frozen_policy"])
        self.assertEqual(len(log["holdout"]),3)
        for h,b in zip(log["holdout"],log["paired_baseline"]):
            self.assertEqual(h["news_date"],b["news_date"])
        self.assertEqual(log["summary"]["final"]["total_persona_plays"],9)
        self.assertTrue(any(row["changes"] for row in log["rounds"]))

if __name__=="__main__":
    unittest.main()
