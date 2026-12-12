import json
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from lexicon import Lexicon, Match, read_terms


class LexiconTest(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.words = Lexicon()

    def test_comments_bom_blanks_and_canonical_equivalence(self):
        with tempfile.TemporaryDirectory() as folder:
            fixture = Path(folder) / "terms.txt"
            fixture.write_text("\ufeff ; note\n# source\n\n ÉTÉ \ne\u0301te\u0301\nete\nà la fois\n",
                               encoding="utf-8")
            self.assertEqual(read_terms(fixture), {"été", "ete", "à la fois"})

    def test_exact_lookup(self):
        self.assertEqual(self.words.lookup(" Heureux "), "positive")
        self.assertEqual(self.words.lookup("ABUSER DE"), "negative")
        self.assertIsNone(self.words.lookup("un mot inventé pour le test"))

    def test_conflicts_keep_both_labels(self):
        self.assertIn("abasourdi", self.words.positive)
        self.assertIn("abasourdi", self.words.negative)
        self.assertEqual(self.words.lookup("Abasourdi"), "ambiguous")

    def test_all_entries_are_reachable(self):
        for label, terms in (("positive", self.words.positive), ("negative", self.words.negative)):
            self.assertTrue(terms)
            for term in terms:
                expected = "ambiguous" if term in self.words.ambiguous else label
                self.assertEqual(self.words.lookup(term), expected, term)
        self.assertIn("avec", self.words.stop_words)

    def test_scanner_finds_all_entries_with_their_exact_labels(self):
        for term in self.words.positive | self.words.negative:
            self.assertEqual(list(self.words.find(term)),
                             [Match(0, len(term), term, self.words.lookup(term))])

    def test_scan_stream_reports_source_coordinates_only_for_matches(self):
        script = Path(__file__).with_name("lexicon.py").resolve()
        with tempfile.TemporaryDirectory() as folder:
            result = subprocess.run(
                [sys.executable, "-B", str(script), "--scan"], cwd=folder,
                input="Heureux, abasourdi.\n\nabuser\u00a0de.\n",
                stdout=subprocess.PIPE, encoding="utf-8",
                check=True, timeout=15,
            )
        self.assertEqual([json.loads(line) for line in result.stdout.splitlines()], [
            {"line": 1, "start": 0, "end": 7, "term": "heureux", "label": "positive"},
            {"line": 1, "start": 9, "end": 18, "term": "abasourdi", "label": "ambiguous"},
            {"line": 3, "start": 0, "end": 9, "term": "abuser de", "label": "negative"},
        ])


class PhraseTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        with tempfile.TemporaryDirectory() as folder:
            root = Path(folder)
            (root / "Anis_Ayari_positive-world.txt").write_text(
                "été\nbien\ntrès bien\nd'accord\narc-en-ciel\nstraße\n", encoding="utf-8")
            (root / "Anis_Ayari_negative-world.txt").write_text(
                "très\npas d'accord\nété\na*c\n", encoding="utf-8")
            (root / "FrenchStopWords.txt").write_text("pas\n", encoding="utf-8")
            cls.words = Lexicon(root)

    def test_longest_phrase_and_shorter_fallback(self):
        text = "Très\u00a0 bien ! Très bref. Pas d’accord."
        found = list(self.words.find(text))
        self.assertEqual([(m.term, m.label) for m in found], [
            ("très bien", "positive"), ("très", "negative"), ("pas d'accord", "negative"),
        ])
        self.assertEqual([text[m.start:m.end] for m in found], ["Très\u00a0 bien", "Très", "Pas d’accord"])
        self.assertEqual(self.words.lookup("pas\tdʼaccord"), "negative")

    def test_offsets_survive_decomposed_accents_casefolding_and_hyphens(self):
        text = "🌤 E\u0301te\u0301, Straße ! ARC‑EN‐CIEL."
        found = list(self.words.find(text))
        self.assertEqual([m.term for m in found], ["été", "strasse", "arc-en-ciel"])
        self.assertEqual([text[m.start:m.end] for m in found], ["E\u0301te\u0301", "Straße", "ARC‑EN‐CIEL"])
        self.assertEqual(found[0].label, "ambiguous")

    def test_boundaries_and_literal_punctuation(self):
        text = "bienvenue x_bien bien2 très. bien, très\nbien ; abc a*c"
        self.assertEqual([m.term for m in self.words.find(text)],
                         ["très", "bien", "très", "bien", "a*c"])
        self.assertEqual(list(self.words.find("")), [])
