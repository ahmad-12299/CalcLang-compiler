# FIRST and FOLLOW Sets

Grammar: see `grammar.md` §7. The values below were computed **twice**: by hand
(this document) and by program (`python -m core.grammar`). They agree.

## 1. Definitions

- **FIRST(A)**: the set of terminals that can start a string derived from A.
  It contains ε if A can derive the empty string (A is *nullable*).
- **FOLLOW(A)**: the set of terminals that can appear immediately after A in some
  valid program. `EOF` plays the role of the end marker `$`.

## 2. FIRST algorithm

1. For a terminal `t`: FIRST(t) = {t}.
2. For `A → X1 X2 … Xn`: add FIRST(X1) minus ε. If X1 is nullable, also add
   FIRST(X2) minus ε, and so on. If **all** Xi are nullable, add ε.
3. For `A → ε`: add ε.
4. Repeat until no set changes.

### Step-by-step (bottom-up, from the simplest rules)

| Non-terminal | Reasoning | FIRST |
|---|---|---|
| Primary | alternatives start with NUMBER, IDENTIFIER, LEFT_PAREN | {NUMBER, IDENTIFIER, LEFT_PAREN} |
| Power' | `^ Unary` starts with POWER; other alternative is ε | {POWER, ε} |
| Power | `Primary Power'`; Primary not nullable, so FIRST(Primary) | {NUMBER, IDENTIFIER, LEFT_PAREN} |
| Unary | PLUS, MINUS, or FIRST(Power) | {PLUS, MINUS, NUMBER, IDENTIFIER, LEFT_PAREN} |
| Term' | MULTIPLY, DIVIDE, or ε | {MULTIPLY, DIVIDE, ε} |
| Term | `Unary Term'`; Unary not nullable | = FIRST(Unary) |
| Expr' | PLUS, MINUS, or ε | {PLUS, MINUS, ε} |
| Expr | `Term Expr'`; Term not nullable | = FIRST(Unary) |
| Assignment | starts with IDENTIFIER | {IDENTIFIER} |
| PrintStmt | starts with PRINT | {PRINT} |
| Stmt | Assignment or PrintStmt | {IDENTIFIER, PRINT} |
| StmtList | `Stmt StmtList` or ε | {IDENTIFIER, PRINT, ε} |
| Program | = FIRST(StmtList) | {IDENTIFIER, PRINT, ε} |

## 3. FOLLOW algorithm

1. Put `EOF` in FOLLOW(start symbol).
2. For `B → α A β`: add FIRST(β) minus ε to FOLLOW(A).
3. For `B → α A` or `B → α A β` where β is nullable: add FOLLOW(B) to FOLLOW(A).
4. Repeat until no set changes.

### Step-by-step

| Non-terminal | Reasoning | FOLLOW |
|---|---|---|
| Program | start symbol | {EOF} |
| StmtList | ends Program; ends itself (rule 2) | {EOF} |
| Stmt | followed by StmtList: FIRST(StmtList)−ε = {IDENTIFIER, PRINT}; StmtList nullable, add FOLLOW(StmtList) | {IDENTIFIER, PRINT, EOF} |
| Assignment, PrintStmt | each ends Stmt, so inherit FOLLOW(Stmt) | {IDENTIFIER, PRINT, EOF} |
| Expr | appears before SEMICOLON (rules 4, 5) and RIGHT_PAREN (rule 5, Primary) | {SEMICOLON, RIGHT_PAREN} |
| Expr' | ends Expr, inherits FOLLOW(Expr) | {SEMICOLON, RIGHT_PAREN} |
| Term | followed by Expr': {PLUS, MINUS}; Expr' nullable, add FOLLOW(Expr') | {PLUS, MINUS, SEMICOLON, RIGHT_PAREN} |
| Term' | ends Term, inherits FOLLOW(Term) | {PLUS, MINUS, SEMICOLON, RIGHT_PAREN} |
| Unary | followed by Term': {MULTIPLY, DIVIDE}; Term' nullable, add FOLLOW(Term). (`Unary → + Unary` and `Power' → ^ Unary` only inherit.) | {MULTIPLY, DIVIDE, PLUS, MINUS, SEMICOLON, RIGHT_PAREN} |
| Power | ends Unary, inherits FOLLOW(Unary) | same as Unary |
| Power' | ends Power, inherits FOLLOW(Power) | same as Unary |
| Primary | followed by Power': {POWER}; Power' nullable, add FOLLOW(Power) | {POWER, MULTIPLY, DIVIDE, PLUS, MINUS, SEMICOLON, RIGHT_PAREN} |

## 4. Summary table

| Non-terminal | FIRST | FOLLOW |
|---|---|---|
| Program | IDENTIFIER, PRINT, ε | EOF |
| StmtList | IDENTIFIER, PRINT, ε | EOF |
| Stmt | IDENTIFIER, PRINT | IDENTIFIER, PRINT, EOF |
| Assignment | IDENTIFIER | IDENTIFIER, PRINT, EOF |
| PrintStmt | PRINT | IDENTIFIER, PRINT, EOF |
| Expr | PLUS, MINUS, NUMBER, IDENTIFIER, LEFT_PAREN | SEMICOLON, RIGHT_PAREN |
| Expr' | PLUS, MINUS, ε | SEMICOLON, RIGHT_PAREN |
| Term | PLUS, MINUS, NUMBER, IDENTIFIER, LEFT_PAREN | PLUS, MINUS, SEMICOLON, RIGHT_PAREN |
| Term' | MULTIPLY, DIVIDE, ε | PLUS, MINUS, SEMICOLON, RIGHT_PAREN |
| Unary | PLUS, MINUS, NUMBER, IDENTIFIER, LEFT_PAREN | MULTIPLY, DIVIDE, PLUS, MINUS, SEMICOLON, RIGHT_PAREN |
| Power | NUMBER, IDENTIFIER, LEFT_PAREN | MULTIPLY, DIVIDE, PLUS, MINUS, SEMICOLON, RIGHT_PAREN |
| Power' | POWER, ε | MULTIPLY, DIVIDE, PLUS, MINUS, SEMICOLON, RIGHT_PAREN |
| Primary | NUMBER, IDENTIFIER, LEFT_PAREN | POWER, MULTIPLY, DIVIDE, PLUS, MINUS, SEMICOLON, RIGHT_PAREN |

## 5. LL(1) check

A grammar is LL(1) if, for every non-terminal with several alternatives, the
**predict sets** of the alternatives do not overlap. Predict(A → α) is
FIRST(α)−ε, plus FOLLOW(A) if α is nullable.

| Non-terminal | Alternatives → predict sets | Overlap? |
|---|---|---|
| StmtList | `Stmt StmtList` → {IDENTIFIER, PRINT}; `ε` → {EOF} | No |
| Stmt | Assignment → {IDENTIFIER}; PrintStmt → {PRINT} | No |
| Expr' | PLUS…; MINUS…; ε → {SEMICOLON, RIGHT_PAREN} | No |
| Term' | MULTIPLY…; DIVIDE…; ε → {PLUS, MINUS, SEMICOLON, RIGHT_PAREN} | No |
| Unary | PLUS; MINUS; Power → {NUMBER, IDENTIFIER, LEFT_PAREN} | No |
| Power' | POWER…; ε → {MULTIPLY, DIVIDE, PLUS, MINUS, SEMICOLON, RIGHT_PAREN} | No |
| Primary | NUMBER; IDENTIFIER; LEFT_PAREN | No |

**Result: no conflicts. The final grammar is LL(1)**, so a recursive-descent parser
with **one token of lookahead** and **no backtracking** is sufficient.

### Conflicts in the original grammar (not hidden)
The original grammar fails LL(1) in two ways:
1. `Expr → Expr + Expr | …` is left-recursive. FIRST(Expr) appears in the predict set of
   every alternative, so every pair of alternatives conflicts.
2. It is ambiguous (see `grammar.md` §4), so it cannot be LL(k) for any k.

The transformations in `grammar.md` §5–6 remove both problems.

### A note on `Unary → PLUS Unary` vs `Expr' → PLUS Term Expr'`
`PLUS` appears in FIRST(Unary) and FIRST(Expr'), but these two sets are used in
different places. After `Term` the parser asks "is there an Expr'?", and a leading
`+` there is a binary operator. At the **start** of a term, `+` is unary. The
predict sets of each non-terminal are separately disjoint, so there is no conflict.

## 6. How the parser uses these sets

- `parse_statement()`: look at one token. IDENTIFIER → assignment, PRINT → print,
  else error "Expected: IDENTIFIER or PRINT".
- `parse_expression()` loop: continue while token ∈ {PLUS, MINUS}; otherwise
  the ε-rule applies, and FOLLOW(Expr) is used to report errors.
- Error messages use these sets: after `x = 10 + ;` the parser needs a
  Term and sees SEMICOLON ∉ FIRST(Unary), so it reports
  `Expected: NUMBER, IDENTIFIER or LEFT_PAREN`.
