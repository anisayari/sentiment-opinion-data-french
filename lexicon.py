"""Read the French opinion lists without losing phrases or conflicting labels."""

import argparse
import json
import sys
from pathlib import Path
from typing import NamedTuple
from unicodedata import category, normalize

ROOT = Path(__file__).resolve().parent
TYPOGRAPHY = str.maketrans({"’": "'", "ʼ": "'", "‐": "-", "‑": "-"})
LINE_BREAKS = frozenset("\r\n\v\f\x85\u2028\u2029")


def normalize_term(text):
    """Match case and equivalent Unicode spellings, keeping accents intact."""
    text = " ".join(text.translate(TYPOGRAPHY).split())
    return normalize("NFC", text.casefold())


def read_terms(path):
    """Return distinct terms, one per non-comment line, in a UTF-8 file."""
    terms = set()
    with Path(path).open(encoding="utf-8-sig") as source:
        for line in source:
            term = normalize_term(line)
            if term and not term.startswith((";", "#")):
                terms.add(term)
    return frozenset(terms)


class Match(NamedTuple):
    """A normalized entry and its half-open span in the original text."""

    start: int
    end: int
    term: str
    label: str


def _word_character(char):
    # Modifier letter apostrophe is alphabetic in Unicode, but separates
    # tokens just like a straight apostrophe in French elisions.
    return char != "ʼ" and (char.isalnum() or char == "_" or category(char).startswith("M"))


def _token(text, start):
    """Keep offsets in the source even when case folding changes word length."""
    char = text[start]
    end = start + 1
    if char.isspace():
        while end < len(text) and text[end].isspace():
            end += 1
        return ("\n" if not LINE_BREAKS.isdisjoint(text[start:end]) else " "), end
    if _word_character(char):
        while end < len(text) and _word_character(text[end]):
            end += 1
    return normalize_term(text[start:end]), end


class Lexicon:
    def __init__(self, directory=ROOT):
        directory = Path(directory)
        self.positive = read_terms(directory / "Anis_Ayari_positive-world.txt")
        self.negative = read_terms(directory / "Anis_Ayari_negative-world.txt")
        self.stop_words = read_terms(directory / "FrenchStopWords.txt")
        self.ambiguous = self.positive & self.negative
        self._index = None

    def lookup(self, term):
        """Return a label for an entire term or None when it is unlisted."""
        term = normalize_term(term)
        if term in self.ambiguous:
            return "ambiguous"
        if term in self.positive:
            return "positive"
        if term in self.negative:
            return "negative"
        return None

    def _build_index(self):
        index = {}
        for term in self.positive | self.negative:
            node = index
            position = 0
            while position < len(term):
                token, position = _token(term, position)
                node = node.setdefault(token, {})
            node[None] = term
        return index

    def find(self, text):
        """Yield leftmost, longest non-overlapping entries, without crossing lines."""
        if self._index is None:
            self._index = self._build_index()
        start = 0
        while start < len(text):
            token, next_start = _token(text, start)
            node = self._index.get(token)
            end = next_start
            longest = None
            while node is not None:
                if None in node:
                    longest = (end, node[None])
                if end == len(text) or (len(node) == 1 and None in node):
                    break
                token, end = _token(text, end)
                node = node.get(token)
            if longest is None:
                start = next_start
            else:
                end, term = longest
                yield Match(start, end, term, self.lookup(term))
                start = end


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--scan", action="store_true", help="find phrases in stdin, output JSON lines")
    parser.add_argument("--overlap", action="store_true", help="print terms with both labels")
    parser.add_argument("terms", nargs="*", help="words or quoted phrases to look up")
    args = parser.parse_args()
    if args.scan and (args.terms or args.overlap):
        parser.error("--scan reads standard input and cannot be combined with terms or --overlap")
    words = Lexicon()
    if args.scan:
        for line_number, line in enumerate(sys.stdin, 1):
            for match in words.find(line):
                print(json.dumps({"line": line_number, **match._asdict()}, ensure_ascii=False))
        return
    if args.overlap:
        for term in sorted(words.ambiguous):
            print(term)
    for term in args.terms:
        print(f"{term}\t{words.lookup(term) or 'unlisted'}")
    if not args.overlap and not args.terms:
        print(f"Positive: {len(words.positive)}")
        print(f"Negative: {len(words.negative)}")
        print(f"Both labels: {len(words.ambiguous)}")
        print(f"Stop words: {len(words.stop_words)}")


if __name__ == "__main__":
    main()
