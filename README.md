# French sentiment and opinion words

The French lists were cleaned, merged and translated from the resources in
`english_input/`. Please cite the repository and author as requested in the
headers of the opinion files.

| File | Distinct entries | Multiword entries |
| --- | ---: | ---: |
| `Anis_Ayari_positive-world.txt` | 1,706 | 246 |
| `Anis_Ayari_negative-world.txt` | 5,879 | 732 |
| `FrenchStopWords.txt` | 154 | 0 |

Read one entry per line in UTF-8. Skip blank lines and lines beginning with
`;` or `#`. Splitting on whitespace would discard phrases such as *abuser de*.
Counts use Unicode NFC normalization and case folding, retaining accents.

## Look up terms

Use Python 3.6+ from the project directory. No packages are required.

```sh
python lexicon.py
python lexicon.py heureux "abuser de" abasourdi
python lexicon.py --overlap
```

The two opinion lists share **114 entries**. Exact lookup reports these as
`ambiguous` so their polarity can be reviewed in context. The source lists
retain both labels. Stop words are available separately. This tool performs no
stemming, negation handling or sentence scoring.

```python
from lexicon import Lexicon

words = Lexicon()
assert words.lookup("HEUREUX") == "positive"
assert words.lookup("abuser de") == "negative"
assert words.lookup("abasourdi") == "ambiguous"
assert "avec" in words.stop_words
# Unlisted terms return None.
```

For contributions, keep each phrase on one line, check the overlap with
`python lexicon.py --overlap`, update the counts above and run
`python -m unittest -v`.
