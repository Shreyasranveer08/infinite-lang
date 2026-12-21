# Contributing to Infinite Language

Thank you for helping make programming accessible in every human language.

## Add a New Language Pack (5 Minutes!)

You do not need to modify any compiler code to add a language to Infinite.

1. Create a new JSON file in `infinite/lang_packs/<code>.json` (see `infinite/lang_packs/gu.json` for an example):
   ```json
   {
     "code": "pa",
     "name": "Punjabi (ਪੰਜਾਬੀ)",
     "keywords": {
       "ਜੇ": "IF",
       "ਨਹੀਂ_ਤਾਂ": "ELIF",
       "ਨਹੀਂ": "ELSE",
       "ਜਦੋਂਤੱਕ": "WHILE",
       "ਹਰ": "FOR",
       "ਵਿੱਚ": "IN",
       "ਕੰਮ": "DEF",
       "ਵਾਪਸ": "RETURN",
       "ਸੱਚ": "TRUE",
       "ਝੂਠ": "FALSE"
     },
     "builtins": {
       "ਛਾਪੋ": "print",
       "ਲੰਬਾਈ": "len",
       "ਸੀਮਾ": "range"
     }
   }
   ```
2. Avoid reserving single-letter ASCII words (like `"y"` or `"o"`) as keywords in global auto-detect mode so everyday variable names never break.
3. Run the test suite:
   ```bash
   python -m unittest discover -s tests -v
   ```
4. Verify your language appears in:
   ```bash
   python inf.py --langs
   ```

## Reporting Bugs & Opening PRs

- Include a minimal `.inf` snippet reproducing the issue.
- Keep pull requests focused and ensure `python -m unittest discover -s tests -v` passes with zero errors.
