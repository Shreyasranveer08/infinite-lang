"""Automated test suite for Infinite Language."""

import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from infinite.compiler import BytecodeCompiler, disassemble_program
from infinite.errors import InfiniteRuntimeError, LexerError, ParserError
from infinite.i18n import LanguageRegistry
from infinite.interpreter import Interpreter
from infinite.lexer import Lexer
from infinite.parser import Parser
from infinite.translator import translate_source
from infinite.transpiler import transpile_program
from infinite.vm import InfiniteVM


def eval_inf(source: str, languages=None):
    registry = LanguageRegistry()
    kw_map, aliases = registry.build_tables(languages)
    tokens = Lexer(source, kw_map).tokenize()
    print_names = {k for k, v in aliases.items() if v == "print"} | {"print"}
    program = Parser(tokens, source, kw_map, print_names=print_names).parse()
    outputs = []
    interp = Interpreter(builtin_aliases=aliases, source=source, output_fn=lambda s: outputs.append(s))
    result = interp.execute(program)
    return result, "".join(outputs), interp


class TestInfiniteLanguage(unittest.TestCase):
    def test_arithmetic_and_variables(self):
        code = """
x = 10
y = 3
x += 5
print(x + y, x - y, x * y, x // y, x % y, 2 ** 4)
"""
        _, out, _ = eval_inf(code)
        self.assertEqual(out.strip(), "18 12 45 5 0 16")

    def test_hinglish_full_program(self):
        code = """
kaam add(a, b=10):
    wapas a + b

total = 0
har i mein ginti(1, 5):
    agar i % 2 == 0:
        total += add(i, 0)
    warna:
        aage

dikhao(f"Total={total}")
"""
        _, out, _ = eval_inf(code)
        self.assertEqual(out.strip(), "Total=6")

    def test_hindi_devanagari(self):
        code = """
नाम = "भारत"
संख्या = 0
जबतक संख्या < 3:
    संख्या = संख्या + 1
अगर संख्या == 3 और सत्य:
    छापो(f"{नाम}:{संख्या}")
वरना:
    छापो("गलत")
"""
        _, out, _ = eval_inf(code)
        self.assertEqual(out.strip(), "भारत:3")

    def test_multilingual_mix(self):
        code = """
if True:
    print("EN")
agar sach:
    dikhao("HI-EN")
si verdadero:
    imprimir("ES")
もし 真:
    表示("JA")
如果 真:
    打印("ZH")
"""
        _, out, _ = eval_inf(code)
        self.assertEqual(out.strip().splitlines(), ["EN", "HI-EN", "ES", "JA", "ZH"])

    def test_gujarati_json_pack(self):
        code = """
જો સાચું:
    છાપો("નમસ્તે")
"""
        _, out, _ = eval_inf(code)
        self.assertEqual(out.strip(), "નમસ્તે")

    def test_recursion_and_closure(self):
        code = """
def make_adder(base):
    def inner(x):
        return base + x
    return inner

add5 = make_adder(5)

def fact(n):
    if n <= 1:
        return 1
    return n * fact(n - 1)

print(add5(7), fact(5))
"""
        _, out, _ = eval_inf(code)
        self.assertEqual(out.strip(), "12 120")

    def test_lists_dicts_slicing(self):
        code = """
nums = [10, 20, 30, 40, 50]
nums[1] = 25
user = {"name": "Raj", "score": 99}
print(nums[1:4], user["name"], len(nums))
"""
        _, out, _ = eval_inf(code)
        self.assertEqual(out.strip(), "[25, 30, 40] Raj 5")

    def test_try_except(self):
        code = """
try:
    x = 1 / 0
except err:
    print("caught:", err)
"""
        _, out, _ = eval_inf(code)
        self.assertEqual(out.strip(), "caught: Division by zero")

    def test_break_and_continue(self):
        code = """
out = []
for i in range(10):
    if i == 2:
        continue
    if i == 5:
        break
    out.append(i)
print(out)
"""
        _, out, _ = eval_inf(code)
        self.assertEqual(out.strip(), "[0, 1, 3, 4]")

    def test_import_math(self):
        code = """
import math
print(int(math.sqrt(16)))
"""
        _, out, _ = eval_inf(code)
        self.assertEqual(out.strip(), "4")

    def test_error_formatting(self):
        with self.assertRaises(InfiniteRuntimeError) as ctx:
            eval_inf("x = unknown_var\n")
        formatted = ctx.exception.format("test.inf")
        self.assertIn("line 1", formatted)
        self.assertIn("^", formatted)

    def test_bad_indentation(self):
        with self.assertRaises(LexerError):
            eval_inf("if True:\n    x = 1\n  y = 2\n")

    def test_missing_colon(self):
        # Single-line blocks still require ':' so there is no ambiguity
        with self.assertRaises(ParserError):
            eval_inf("if True x = 1\n")

    def test_easy_syntax_no_colons_no_parens_repeat(self):
        code = """
name = "Dost"
say "Hello", name
repeat 3 i
    say i
def double(n)
    return n * 2
if double(5) == 10
    say "OK"
else
    say "BAD"
dohrao 2
    dikhao "Mast"
"""
        _, out, _ = eval_inf(code)
        self.assertEqual(
            out.strip().splitlines(),
            ["Hello Dost", "0", "1", "2", "OK", "Mast", "Mast"],
        )

    def test_easy_syntax_hindi_repeat(self):
        code = """
दोहराओ 2 क
    छापो "नमस्ते", क
"""
        _, out, _ = eval_inf(code)
        self.assertEqual(out.strip().splitlines(), ["नमस्ते 0", "नमस्ते 1"])

    def test_bytecode_disassembler(self):
        code = """
def add(a, b)
    return a + b
x = add(2, 3)
say x
"""
        registry = LanguageRegistry()
        kw_map, aliases = registry.build_tables(None)
        tokens = Lexer(code, kw_map).tokenize()
        print_names = {k for k, v in aliases.items() if v == "print"} | {"print"}
        prog = Parser(tokens, code, kw_map, print_names=print_names).parse()
        asm = disassemble_program(prog, name="test.inf")
        self.assertIn("=== CODE test.inf", asm)
        self.assertIn("=== CODE add", asm)
        self.assertIn("MAKE_FUNCTION", asm)
        self.assertIn("BINARY_OP", asm)
        self.assertIn("CALL_FUNCTION", asm)

    def test_json_stdlib_and_multifile_import(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            (tmp_path / "helpers.inf").write_text("def triple(n)\n    return n * 3\n", encoding="utf-8")
            code = 'import helpers\nimport json\nsay helpers.triple(4)\nsay json.dumps({"ok": True})\n'
            registry = LanguageRegistry()
            kw_map, aliases = registry.build_tables(None)
            print_names = {k for k, v in aliases.items() if v == "print"} | {"print"}
            tokens = Lexer(code, kw_map).tokenize()
            prog = Parser(tokens, code, kw_map, print_names=print_names).parse()
            outputs = []
            interp = Interpreter(
                builtin_aliases=aliases,
                source=code,
                output_fn=lambda s: outputs.append(s),
                base_dir=tmp_path,
                kw_map=kw_map,
            )
            interp.execute(prog)
            lines = "".join(outputs).strip().splitlines()
            self.assertEqual(lines[0], "12")
            self.assertEqual(lines[1], '{"ok": true}')

    def test_universal_stdlib_db_stats_fs_crypto_web(self):
        import tempfile
        with tempfile.TemporaryDirectory() as tmp:
            fp = (Path(tmp) / "note.txt").as_posix()
            code = f"""
import stats
import db
import fs
import crypto
import web

say stats.mean([10, 20, 30])
say stats.dot([1, 2], [3, 4])

c = db.open(":memory:")
c.exec("CREATE TABLE items (name TEXT)")
c.exec("INSERT INTO items (name) VALUES (?)", ["Infinite"])
rows = c.query("SELECT name FROM items")
say rows[0]["name"]
c.close()

fs.write("{fp}", "hello")
say fs.read("{fp}")
say len(crypto.sha256("abc"))
say "<html>" in web.html("T", "<h1>Hi</h1>")
"""
            _, out, _ = eval_inf(code)
            lines = out.strip().splitlines()
            self.assertEqual(lines, ["20", "11", "Infinite", "hello", "64", "False"])

    def test_transpilers_js_py_c(self):
        code = """
def add(a, b)
    return a + b

repeat 3 i
    say add(i, 1)
"""
        reg = LanguageRegistry()
        kw_map, aliases = reg.build_tables(None)
        print_names = {k for k, v in aliases.items() if v == "print"} | {"print"}
        prog = Parser(Lexer(code, kw_map).tokenize(), code, kw_map, print_names=print_names).parse()

        js = transpile_program(prog, "js", aliases)
        py = transpile_program(prog, "py", aliases)
        c = transpile_program(prog, "c", aliases)

        self.assertIn("function add(a, b)", js)
        self.assertIn("console.log", js)
        self.assertIn("def add(a, b):", py)
        self.assertIn("for i in range(3):", py)
        self.assertIn("double add(double a, double b)", c)
        self.assertIn("printf(", c)

    def test_classes_and_oop(self):
        code = """
class Dog
    def init(self, name)
        self.name = name
    def bark(self)
        return f"{self.name} says woof!"

d = Dog("Rocky")
say d.bark()
"""
        _, out, _ = eval_inf(code)
        self.assertEqual(out.strip(), "Rocky says woof!")

    def test_list_comprehension(self):
        code = """
squares = [x * x for x in range(6) if x % 2 == 0]
say squares
"""
        _, out, _ = eval_inf(code)
        self.assertEqual(out.strip(), "[0, 4, 16]")

    def test_vm_execution(self):
        code = """
total = 0
repeat 5 i
    total += i + 1
say total
"""
        reg = LanguageRegistry()
        kw_map, aliases = reg.build_tables(None)
        print_names = {k for k, v in aliases.items() if v == "print"} | {"print"}
        prog = Parser(Lexer(code, kw_map).tokenize(), code, kw_map, print_names=print_names).parse()
        code_obj = BytecodeCompiler("vm_test").compile(prog)
        outputs = []
        InfiniteVM(builtin_aliases=aliases, output_fn=lambda s: outputs.append(s)).run(code_obj)
        self.assertEqual("".join(outputs).strip(), "15")

    def test_translator_hinglish_to_hindi_and_english(self):
        src = 'agar sach:\n    dikhao("Hello agar")\n'
        hi = translate_source(src, "hi")
        self.assertIn("अगर", hi)
        self.assertIn("छापो", hi)
        # Strings must NEVER be translated!
        self.assertIn('"Hello agar"', hi)

        en = translate_source(hi, "en")
        self.assertIn("if True:", en)
        self.assertIn('print("Hello agar")', en)

        # Translated code must still execute identically!
        _, out1, _ = eval_inf(src)
        _, out2, _ = eval_inf(hi)
        _, out3, _ = eval_inf(en)
        self.assertEqual(out1, out2)
        self.assertEqual(out2, out3)

    def test_translator_preserves_comments_and_attrs(self):
        src = '# agar comment\nnums = [1, 2]\nnums.append(3)\nprint(nums)\n'
        hi = translate_source(src, "hi")
        self.assertIn("# agar comment", hi)
        self.assertIn("nums.append(3)", hi)
        self.assertIn("छापो(nums)", hi)


if __name__ == "__main__":
    unittest.main()
