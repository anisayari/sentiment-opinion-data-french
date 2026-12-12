import tempfile
import unittest
from pathlib import Path

from lexicon import Lexicon, read_terms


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
