# The Infinite Language Specification (v2.0)

> *"Simple enough for a first program. Universal enough for every human language."*

## 1. Philosophy
Infinite is a Python-inspired, indentation-based, multilingual programming language. Every source file (`.inf`) is compiled into a single canonical token stream and AST, regardless of the human language used to write it.

Design principles:
1. **Zero Friction**: Optional colons before indented blocks, parenthesis-free print (`say "Hello"`), and natural `repeat N` loops.
2. **Universal**: First-class Unicode identifiers (including combining marks for Devanagari, Bengali, Tamil, Telugu, Gujarati, Marathi, Arabic, and Urdu) and 17 built-in language packs — mixable in a single file.
3. **Inspectable**: Built-in `--tokens`, `--ast`, `--bytecode`, `--translate`, and interactive `--playground`.
4. **Extensible**: Add any human language on Earth by dropping a `.json` file into `infinite/lang_packs/`.

## 2. Lexical Structure
- **Encoding**: UTF-8
- **Comments**: `#` to end of line
- **Indentation**: 4 spaces (or tabs aligned to 4-space stops); emits `INDENT` / `DEDENT` tokens
- **Identifiers**: Start with `_` or Unicode letter (`L*`); continue with `_`, `L*`, combining mark (`M*`), or digit (`Nd`/`Nl`)
- **Literals**:
  - Numbers: integers (`42`, `1_000`) and floats (`3.14`)
  - Strings: `'...'`, `"..."`, triple-quoted `"""..."""`, and interpolated f-strings `f"Hello {name}"`
  - Booleans & Null: canonical `TRUE`, `FALSE`, `NONE` (localized in every pack)
- **Operators**: `+`, `-`, `*`, `/`, `//`, `%`, `**`, `==`, `!=`, `<`, `>`, `<=`, `>=`, `and`, `or`, `not`, `in`, `not in`, `=`, `+=`, `-=`, `*=`, `/=`, `%=`

## 3. Core Grammar (EBNF Summary)
```ebnf
program     ::= { statement | NEWLINE } EOF
statement   ::= if_stmt | while_stmt | for_stmt | repeat_stmt
              | func_def | try_stmt | simple_stmt NEWLINE
block       ::= [ ':' ] NEWLINE INDENT { statement | NEWLINE }+ DEDENT
              | ':' simple_stmt NEWLINE

if_stmt     ::= IF expr block { ELIF expr block } [ ELSE block ]
while_stmt  ::= WHILE expr block
for_stmt    ::= FOR IDENT IN expr block
repeat_stmt ::= REPEAT expr [ IDENT ] block
func_def    ::= DEF IDENT '(' [ params ] ')' block
try_stmt    ::= TRY block EXCEPT [ IDENT ] block

simple_stmt ::= RETURN [ expr ] | BREAK | CONTINUE | PASS
              | IMPORT IDENT
              | PRINT_NAME expr { ',' expr }
              | target ( '=' | '+=' | '-=' | '*=' | '/=' | '%=' ) expr
              | expr
```

## 4. Runtime Semantics
- **Scoping**: Lexical scoping with full closure capture and recursion.
- **Types**: `int`, `float`, `str`, `bool`, `none`, `list`, `dict`, `function`, `module`.
- **String concatenation**: `+` coerces non-string operands cleanly when concatenated with a string.
- **Errors**: `LexerError`, `ParserError`, and `InfiniteRuntimeError` report exact line, column, source snippet, and caret (`^`) pointer.
- **Modules**: `import <name>` loads built-in stdlib modules (`math`, `random`, `time`, `json`) or a local `<name>.inf` file.

## 5. Toolchain Commands
```text
infinite [file.inf]                Run file or start interactive REPL
infinite --playground [--port N]   Launch browser IDE (default port 8765)
infinite file.inf --translate L    Translate keywords & built-ins to language L
infinite file.inf --tokens         Show lexer tokens
infinite file.inf --ast            Show abstract syntax tree
infinite file.inf --bytecode       Show compiled stack bytecode
infinite --langs                   List all installed language packs
```
