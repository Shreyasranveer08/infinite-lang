# Infinite Language

**Python-like syntax. Write in ANY human language.**

- **Official Website:** https://infinite-lang-code.web.app
- **Live Browser Code IDE:** https://infinite-lang-code.web.app/editor
- **GitHub Repository:** https://github.com/Shreyasranveer08/infinite-lang
- **Download Setup (.zip):** https://infinite-lang-code.web.app/dist/infinite-lang-4.0.0-setup.zip
- **Language Spec:** https://infinite-lang-code.web.app/SPEC.md

Infinite Language (`.inf`) is a clean, indentation-based programming language designed to be super easy to read and write — whether you prefer **English**, **Hinglish**, **Hindi**, **Spanish**, **French**, **German**, **Japanese**, **Chinese**, **Arabic**, **Russian**, **Portuguese**, **Bengali**, **Tamil**, **Telugu**, **Marathi**, **Urdu**, **Gujarati**, or even **mixing them in the same file**!

## Download & Install (Works in Every CMD / PowerShell / VS Code!)

### Windows (CMD / PowerShell)
Double-click **`install.bat`** — OR run in PowerShell:
```powershell
.\install.ps1
```
Close and reopen **CMD / PowerShell / VS Code terminal**, then run anywhere:
```powershell
infinite --version
infinite --playground
infinite examples/easy_syntax.inf
```

### macOS / Linux
```bash
chmod +x install.sh
./install.sh
```

### VS Code Extension (`.inf` Syntax Highlighting)
Copy the `vscode-infinite/` folder into your VS Code extensions directory:
- Windows: `%USERPROFILE%\.vscode\extensions\infinite-lang`
- macOS/Linux: `~/.vscode/extensions/infinite-lang`

Restart VS Code and every `.inf` file gets multilingual syntax highlighting (English, Hinglish, Hindi, Gujarati, Spanish, French, Japanese, Chinese, Arabic, Russian, etc.)!

## Quick Start

```powershell
# Run an example file
python inf.py examples/hello_hinglish.inf
python inf.py examples/hello_hindi.inf
python inf.py examples/multilingual_mix.inf
python inf.py examples/fibonacci.inf

# Start the interactive REPL
python inf.py

# List all supported languages
python inf.py --langs

# Lock to specific language pack(s)
python inf.py --lang hinglish examples/hello_hinglish.inf

# Launch the interactive Web Playground in your browser!
python inf.py --playground

# Translate ANY Infinite script into another human language!
python inf.py examples/hello_hinglish.inf --translate hi
python inf.py examples/hello_hinglish.inf --translate en
python inf.py examples/fibonacci.inf --translate ja

# Inspect tokens or AST
python inf.py --tokens examples/fibonacci.inf
python inf.py --ast examples/fibonacci.inf
```

## Supported Keywords (Sample)

| Concept | English | Hinglish | Hindi | Spanish | French | Japanese | Chinese |
|---------|---------|----------|-------|---------|--------|----------|---------|
| if | `if` | `agar` | `अगर` | `si` | `si` | `もし` | `如果` |
| elif | `elif` | `warna_agar` | `वरना_अगर` | `sino_si` | `sinon_si` | `さもなければもし` | `否则如果` |
| else | `else` | `warna` | `वरना` | `sino` | `sinon` | `そうでなければ` | `否则` |
| while | `while` | `jabtak` | `जबतक` | `mientras` | `tantque` | `あいだ` | `当` |
| for | `for` | `har` | `हर` | `para` | `pour` | `くりかえし` | `对于` |
| in | `in` | `mein` | `में` | `en` | `dans` | `の中` | `在` |
| def | `def` | `kaam` | `कार्य` | `funcion` | `fonction` | `関数` | `定义` |
| return | `return` | `wapas` | `वापस` | `retornar` | `retourner` | `返す` | `返回` |
| print | `print` | `dikhao` | `छापो` | `imprimir` | `afficher` | `表示` | `打印` |
| True/False | `True`/`False` | `sach`/`jhooth` | `सत्य`/`असत्य` | `Verdadero`/`Falso` | `Vrai`/`Faux` | `真`/`偽` | `真`/`假` |

## Add Your Own Language

Drop a `.json` file into `infinite/lang_packs/` (see [gu.json](infinite/lang_packs/gu.json) for an example) and Infinite automatically loads it!

## Features

- Python-style indentation (`INDENT` / `DEDENT`)
- Full Unicode identifiers & combining marks (Devanagari, Bengali, Tamil, Telugu, Gujarati, Arabic, Urdu, CJK, Cyrillic, Latin)
- Variables, augmented assignment (`+=`, `-=`, `*=`, `/=`, `%=`), lists, dicts, indexing & slicing
- `if` / `elif` / `else`, `while`, `for ... in ...`, `break`, `continue`, `pass`
- Functions with default parameters, closures, and recursion
- f-strings (`f"Hello {name}"`)
- `try` / `except` error handling
- Safe `import math`, `random`, `time`
- Source-annotated syntax & runtime errors with line/column caret pointers
