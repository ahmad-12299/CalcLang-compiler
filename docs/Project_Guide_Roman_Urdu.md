---
title: "CalcLang Compiler: Poora Project Roman Urdu Mein"
subtitle: "CS-415 Compiler Construction: files, code aur report ki wazahat"
---

# 1. Project kya hai?

**CalcLang** ek chhoti si programming language hai jo calculator ki tarah kaam karti hai. **CalcLang Compiler** ek desktop application (Python + Tkinter) hai jo is language ka program parhta hai, check karta hai, usko **bytecode** (virtual machine ke instructions) mein translate karta hai aur chala kar jawab nikalta hai.

Ek CalcLang program aisa dikhta hai:

```
x = 10;
y = 5;
z = x + y * 2;
print(z);
```

Jawab: `20`

Language mein ye cheezein hain: `+ - * / ^`, unary `+` aur `-`, brackets `( )`, variables (assignment `x = 5;`), aur `print(...)`. Har statement `;` par khatam hota hai.

**Project ka asal maqsad** ye samajhna hai ke ek compiler/interpreter ke pehle phases asal mein kaise kaam karte hain. Isi liye har hissa **haath se likha gaya hai**: `eval()` istemal nahi hua aur koi parser generator (jaise ANTLR, yacc) bhi nahi.

# 2. Program 4 phases mein kaam karta hai

| Phase | Naam | Kaam | File |
|---|---|---|---|
| 1 | Lexical analysis (Scanner) | Text ko tokens mein todta hai | `core/lexer.py` |
| 2 | Syntax analysis (Parser) | Check karta hai ke tokens grammar ke mutabiq hain, aur tree banata hai | `core/parser.py` |
| 3 | Code generation | Tree ko stack-machine ke instructions (bytecode) mein badalta hai | `core/codegen.py` |
| 4 | Virtual machine | Bytecode ko chalata hai aur jawab nikalta hai | `core/vm.py` |

Is ke ilawa ek **direct evaluator** (`core/evaluator.py`) bhi hai jo tree par seedha chal kar jawab nikalta hai. **Run / Interpret** button isi ko istemal karta hai, aur **Compile & Run** button codegen + VM ko. Dono ka jawab hamesha same aata hai, aur tests ye check karte hain.

Agar kisi phase mein error mile to agla phase nahi chalta. Lexical error ho to parsing nahi hoti. Syntax error ho to code generation aur evaluation nahi hoti. Runtime error (jaise zero se division) ho to us se pehle ka output aur variables mehfooz rehte hain.

**Token kya hota hai?** Text ka chhota hissa jis ka matlab hota hai. Misal: `x = 10;` ke tokens: `x` (IDENTIFIER), `=` (ASSIGN), `10` (NUMBER), `;` (SEMICOLON).

# 3. Folder structure

```
main.py             GUI shuru karne ki file
core/               asal compiler (is mein GUI ka koi code nahi)
gui/                Tkinter ki window
examples/           sample programs (.calc files)
tests/              tamam tests (228)
docs/               design notes, report, user guide, viva questions
tools/              scripts jo docs/diagrams asal code se banati hain
```

# 4. core/ folder: har file kya karti hai

## core/tokens.py
Token ki definitions. `TokenType` mein 13 qisam ke tokens hain (NUMBER, IDENTIFIER, PLUS, MINUS, MULTIPLY, DIVIDE, POWER, ASSIGN, LEFT_PAREN, RIGHT_PAREN, SEMICOLON, PRINT, EOF). `Token` mein 4 cheezein hoti hain: type, lexeme (asal text), line aur column. `print` ek keyword hai.

## core/errors.py
Teen qisam ke errors ki classes:

- **LexicalError**: na-jaiz character (jaise `@`) ya kharab number (jaise `12abc`)
- **SyntaxError_**: grammar ki ghalti (jaise `;` ya `)` bhool jana)
- **RuntimeError_**: chalne ke dauran ghalti (zero se division, aisa variable jo define nahi)

Har error mein message, **line** aur **column** hota hai, taake user ko pata chale ghalti kahan hai.

## core/lexer.py: DFA Scanner
Ye phase 1 hai. Isme ek asli **DFA** (Deterministic Finite Automaton) hai:

- States: START, IN_IDENTIFIER, IN_INTEGER, AFTER_DOT, IN_FRACTION, OPERATOR, ERROR
- Ek `TRANSITIONS` dictionary batati hai ke kis state mein kaunsa character aaye to agli state kaunsi hogi
- Scanner ek ek character parhta hai aur table dekh kar agli state chunta hai
- Identifier mukammal hone ke baad dekhta hai ke wo keyword (`print`) to nahi
- Regex ya `eval()` istemal nahi hua

Ye `(tokens, errors)` wapas karta hai. Error milne par ruk nahi jata, aage scan karta rehta hai taake ek hi baar mein kayi errors dikha sake.

## core/grammar.py
CalcLang ki **final grammar** data ki shakal mein (13 non-terminals, 24 productions). Ye **FIRST** aur **FOLLOW** sets compute karta hai aur check karta hai ke grammar **LL(1)** hai ya nahi. `python -m core.grammar` chala kar sets dekh sakte hain.

## core/parser.py: Recursive-Descent Parser
Ye phase 2 hai. Har non-terminal ke liye ek function hai (`parse_expression`, `parse_term`, `parse_unary`, `parse_power`, `parse_primary` waghera). Parser ek token aage dekhta hai (one-token lookahead) aur kabhi peeche nahi jata.

Zaroori baatein:

- **Left-associative** operators (`+ - * /`) loop se banaye gaye hain: `10 - 3 - 2` ka matlab `(10 - 3) - 2 = 5`
- **Right-associative** `^` recursion se banaya gaya hai: `2 ^ 3 ^ 2` ka matlab `2 ^ (3 ^ 2) = 512`
- Unary minus `^` se neeche hai, is liye `-2 ^ 2 = -4`
- Syntax error milne par parser agle `;` tak tokens chhod deta hai (panic mode) aur aage parse karta rehta hai
- Bahut zyada nesting (100 se zyada) par error deta hai, crash nahi hota
- Parse tree ke nodes (`Number`, `Variable`, `Unary`, `Binary`, `Assign`, `Print`, `Program`) isi file mein hain, aur `format_tree()` tree ko text mein chhapta hai

## core/evaluator.py
Ye direct evaluation hai (interpreter path). Tree ko **post-order** mein chalata hai (pehle bachay, phir operator). Ye `eval()` ke baghair jawab nikalta hai.

- Ek explicit stack istemal karta hai, is liye `1+1+1+...` jaisi bohat lambi expression par bhi Python ki recursion limit nahi aati
- Poora divide ho jaye to jawab integer rehta hai (`10 / 5 = 5`), warna float (`10 / 4 = 2.5`)
- Hifazati checks: zero se division (`0 ^ -1` bhi), negative base par fractional power (Python complex number deta, hum error dete hain), bohat bare numbers (`9 ^ 9 ^ 9` computer ko hang kar deta, isliye pehle size check hota hai)

## core/codegen.py: Code Generator
Ye compiler ka akhri phase hai. Ye tree ko **stack machine** ke instructions mein badalta hai. Machine ke paas ek stack hai aur ye instructions: `PUSH n`, `LOAD x`, `STORE x`, `NEG`, `ADD`, `SUB`, `MUL`, `DIV`, `POW`, `PRINT`.

Misal: `x = 2 + 3 * 4;` ka code:

```
PUSH 2
PUSH 3
PUSH 4
MUL
ADD
STORE x
```

Tree ko **post-order** mein chalaya jata hai (pehle operands, phir operator). Parser ne precedence tree ki shakal mein daal di hoti hai, is liye `3 * 4` pehle generate hota hai. Unary plus koi instruction nahi banata. Har instruction yaad rakhta hai ke wo source ki kaunsi line/column se aaya, taake runtime error sahi jagah batayi ja sake.

## core/vm.py: Virtual Machine
Ye bytecode ko ek ek instruction karke chalata hai. `PUSH` stack par number rakhta hai, `ADD` jaisa operator do values nikaal kar jawab wapas rakhta hai, `STORE` value ko variable mein daalta hai, `PRINT` value output mein likhta hai. Hisab ka code evaluator wala hi istemal hota hai, is liye zero se division, bohat bare numbers waghera ka behaviour bilkul same hai.

## core/symbol_table.py
Variables ka hisab. Har variable ka naam, value, type (`int` ya `float`) aur wo line jahan akhri baar assign hua. Operations: `insert`, `update`, `assign`, `lookup`, `entries`. Jo variable define nahi, us ke lookup par "Variable 'y' is not defined" error aata hai.

## core/pipeline.py
Teeno phases ko sahi tarteeb mein chalane wali file. Ek hi function `analyze(source, stage)` hai (stage: `"scan"`, `"parse"`, `"run"` ya `"compile"`). GUI sirf isi ko bulata hai. Is wajah se compiler window ke baghair bhi test ho sakta hai.

# 5. gui/ folder

## gui/app.py
Main window `CalcLangApp`: header, editor, buttons, 6 tabs, aur neeche status bar. Shortcuts: **F5 / Ctrl+Enter** (Run), **F6** (Scan), **F7** (Parse), **F8** (Compile & Run), **Ctrl+O** (Open), **Ctrl+S** (Save). Agar andar koi ghair-mutawaqqa error aaye to "Internal Error" ki row dikhti hai aur application band nahi hoti.

## gui/editor.py
Code editor: line numbers, aur syntax highlighting jo **asli lexer** se hoti hai (keywords purple, numbers orange, operators cyan, ghalat characters laal underline). Tab dabane par 4 spaces aate hain. Error wali lines laal background mein dikhti hain.

## gui/panels.py
Chhe output tabs: **Tokens**, **Parsing**, **Bytecode** (generate hua code), **Symbol Table**, **Errors** (row par double-click se editor mein wahi line khul jati hai) aur **Output**.

## gui/theme.py
Rang, fonts aur dark IDE style.

# 6. Buttons ka kaam

| Button | Kaam |
|---|---|
| Run / Interpret | Interpreter path: tree par seedha chal kar jawab nikalta hai |
| Compile & Run | Compiler path: bytecode banata hai (Bytecode tab mein dikhta hai) aur VM par chalata hai |
| Scan Tokens | Sirf tokens dikhata hai |
| Parse Program | Sirf parse karke tree dikhata hai |
| Clear Editor | Editor saaf karta hai |
| Open File | `.calc` ya text file kholta hai |
| Save File | Program save karta hai |
| Samples | Tayyar example programs load karta hai |

# 7. examples/ aur tests/

**examples/** mein 5 programs hain: `basic.calc`, `arithmetic.calc`, `variables.calc`, `parentheses.calc` aur `errors.calc` (is mein jaan-boojh kar ghaltiyan hain taake error dikhaye ja saken).

**tests/** mein kul **228 tests** hain:

| File | Tests | Kya check karti hai |
|---|---|---|
| test_grammar.py | 4 | FIRST/FOLLOW aur LL(1) |
| test_lexer.py | 30 | har token, positions, lexical errors |
| test_parser.py | 47 | precedence, associativity, syntax errors |
| test_evaluator.py | 48 | hisab, errors, bare numbers, 1500 random expressions |
| test_symbol_table.py | 11 | insert, update, lookup |
| test_pipeline.py | 14 | phases ka aapas ka rabta |
| test_integration.py | 13 | 63 end-to-end programs |
| test_compiler.py | 25 | bytecode, VM, aur compiler path = interpreter path (63 programs + 800 random) |
| test_gui.py | 36 | buttons, tabs, window ka size |

Chalane ke liye: `python -m unittest discover tests`

# 8. tools/ folder

Ye scripts docs ko **asal code se** banati hain, haath se nahi, taake report mein jo likha hai wo code se match kare:

- `make_test_table.py`: `docs/test_cases.md` banati hai (63 programs asal mein chala kar)
- `make_diagrams.py`: DFA, flowchart, architecture aur parse trees ki tasveerein (Graphviz chahiye)
- `make_screenshots.py`: GUI ke screenshots (display chahiye)
- `build_report_docx.py`: Word report banati hai (pandoc aur python-docx chahiye)

# 9. docs/ folder

| File | Kya hai |
|---|---|
| project_report.md | Poori report ka source |
| CalcLang_Project_Report.docx / .pdf | Tayyar Word aur PDF report |
| test_cases.md | 63 test cases asli natijon ke saath |
| user_guide.md | Application istemal karne ki guide |
| presentation_outline.md | 12 slides ka khaka aur demo script |
| viva_questions.md | 30 viva sawal aur asaan jawab |
| grammar.md, first_follow.md, dfa_design.md, architecture.md | Design ke notes |
| images/ | Report ke diagrams aur screenshots |

# 10. Project report ki wazahat (section by section)

**Title page aur Contents.** Pehle page par aap ka naam, roll number waghera. Isi mein `[your name]` jaisi cheezein aap ne khud bharni hain.

**Abstract.** Poore project ka 1 paragraph ka khulasa: DFA scanner, LL(1) grammar, recursive-descent parser, code generator, virtual machine, evaluator, symbol table, GUI aur 228 tests.

**1. Introduction.** Compiler/interpreter kya hota hai, aur is project mein sirf pehle phases kyun banaye gaye.

**2. Problem Statement.** Masla: ek simple calculator language ka scanner aur parser bana kar errors line/column ke saath batana, aur application crash na ho.

**3. Objectives.** 8 maqsad (O1 se O8), har ek ke saath likha hai ke wo kis file mein poora hua.

**4. Project Scope.** Kya shamil hai (variables, print, operators) aur kya nahi (comments, loops, functions, strings waghera).

**5. Architecture.** Teen phases ka flowchart aur har module ka kaam. Sab se zaroori usool: GUI mein compiler ka code nahi, GUI sirf `analyze()` bulata hai.

**6. Token Specification.** 13 tokens, un ke patterns aur misalein. Regular definitions: `identifier -> letter (letter | digit | _)*`, `number -> digit+ (. digit+)?`.

**7. DFA Design.** States ki list, transition table aur DFA ka diagram (asli `TRANSITIONS` se banaya gaya). Aur ye ke code is table ko kaise istemal karta hai.

**8. Context-Free Grammar.** Asal grammar jo ambiguous aur left-recursive thi, aur precedence/associativity ka jadwal.

**9. Grammar Transformation.** Do kaam: (1) ambiguity hatana, har precedence level ke liye alag non-terminal bana kar, (2) left recursion hatana (`A -> A α | β` ko `A -> β A'` mein badalna). Saath mein ek example derivation aur parse trees.

**10. FIRST aur FOLLOW.** Dono sets ka algorithm, step-by-step hisab, aur LL(1) check ka jadwal. Natija: koi conflict nahi, yani grammar LL(1) hai, is liye parser ko sirf ek token aage dekhna kafi hai.

**11. Recursive-Descent Parsing.** Har grammar rule ka ek function. Left-associativity loop se aur right-associativity recursion se kaise aati hai. Error messages aur panic-mode recovery.

**12. Expression Evaluation.** Post-order evaluation, explicit stack, integer/float ka usool, runtime errors ka jadwal.

**13. Code Generation and the Virtual Machine.** Naya section: instructions ki list, tree se bytecode kaise banta hai, ek worked example (`x = 2 + 3 * 4; print(-x);`) stack ke har qadam ke saath, aur ye ke VM hisab wahi evaluator wala istemal karta hai.

**14. Symbol Table.** Kya store hota hai aur kaun se operations hain.

**15. GUI Design.** Window ka layout, buttons, tabs aur screenshots (Tokens, Parsing, Bytecode, Symbol Table, Errors, Output).

**16. Testing and Results.** 228 tests ka jadwal, 63 end-to-end cases (35 valid, 26 invalid, 2 multi-error), mutation checks (code jaan-boojh kar kharab kar ke dekha ke tests pakadte hain ya nahi), aur sab se aham: **16.4 mein saaf likha hai ke automated tests Linux par hue, Windows par aap ko khud chala kar result likhna hai.**

**17. Limitations.** Imandari se kami batayi gayi: comments/loops/functions nahi, sirf ASCII naam, ek hi global scope, pehle runtime error par execution ruk jati hai, waghera.

**18. Conclusion aur 19. References.** Natija aur kitabon ki list (Dragon Book waghera). Edition aur publisher aap apni library se check kar lein.

**Appendices.** Baqi files ke hawale: user guide, test cases, presentation outline, viva questions, design notes.

# 11. Viva ke liye yaad rakhne wali baatein

1. **DFA kyun?** Tokens ka pattern regular hai, aur DFA aik character ek dafa parhta hai, tez aur asaan.
2. **Grammar mein kya masle the?** Ambiguity aur left recursion. Dono hata diye.
3. **LL(1) ka matlab?** Left se right parhna, leftmost derivation, aur **1** token ki lookahead.
4. **FIRST/FOLLOW kyun?** Ye batate hain ke parser kaun sa rule chune, aur ye ke koi conflict to nahi.
5. **`^` right-associative kyun?** Hisab ka usool: `2^3^2 = 2^9 = 512`. Hamare parser mein recursion se aisa hota hai.
6. **`-2^2` ka jawab `-4` kyun?** Unary minus `^` se neeche hai, yani pehle power, phir minus.
7. **`eval()` kyun nahi?** Wo asal kaam (parsing aur evaluation) chhupa deta hai, aur ghair mehfooz bhi hai.
8. **Parsing tab mein kya hai?** Syntax tree (AST) jis mein operators nodes hain, brackets nahi dikhte kyunke wo sirf shakal badalte hain. Poora parse tree report ke section 9 mein hai.
9. **Application crash kyun nahi hoti?** Har phase errors ko list mein jama karta hai, aur GUI ke andar bhi har action ko safe tareeqe se chalaya gaya hai.

Baqi 25 sawal aur un ke jawab `docs/viva_questions.md` mein hain.

# 12. Aap ke liye aakhri checklist

1. `python main.py` chala kar Windows par dekhein ke sab theek hai.
2. `docs/project_report.md` mein naam, roll number, semester, instructor, date aur section 16.4 ka Windows result bharein.
3. `python tools/build_report_docx.py` se Word report dobara banayein.
4. Report ko ek dafa khud parh lein, aur `viva_questions.md` ke jawab apne alfaz mein yaad karein.
5. Har file ke bare mein itna zaroor samjhein ke kya kaam karti hai, kyunke viva mein code kholne ko kaha ja sakta hai.
