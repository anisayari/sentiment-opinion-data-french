"""Read the French opinion lists without losing phrases or conflicting labels."""

import argparse
from pathlib import Path
from unicodedata import normalize

ROOT = Path(__file__).resolve().parent


def normalize_term(text):
    """Match case and equivalent Unicode spellings, keeping accents intact."""
    return normalize("NFC", text.strip().casefold())


def read_terms(path):
    """Return distinct terms, one per non-comment line, in a UTF-8 file."""
    terms = set()
    with Path(path).open(encoding="utf-8-sig") as source:
        for line in source:
            term = normalize_term(line)
            if term and not term.startswith((";", "#")):
                terms.add(term)
    return frozenset(terms)


class Lexicon:
    def __init__(self, directory=ROOT):
        directory = Path(directory)
        self.positive = read_terms(directory / "Anis_Ayari_positive-world.txt")
        self.negative = read_terms(directory / "Anis_Ayari_negative-world.txt")
        self.stop_words = read_terms(directory / "FrenchStopWords.txt")
        self.ambiguous = self.positive & self.negative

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


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--overlap", action="store_true", help="print terms with both labels")
    parser.add_argument("terms", nargs="*", help="words or quoted phrases to look up")
    args = parser.parse_args()
    words = Lexicon()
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
