# CalcLang Grammar

## 1. Language summary

A CalcLang program is a list of statements. Each statement ends with `;`.

```
x = 10; y = 5; z = x + y * 2; print(z);      → 20
a = (10 + 5) * 2; print(a);                  → 30
x = 2 ^ 3 ^ 2; print(x);                     → 512   (^ is right-associative)
```

Numbers are decimal (`10`, `3.14`). Variables are created by assignment.
Whitespace and newlines are ignored. All values are numbers (data type: `int` or `float`).

## 2. Design decisions

| Decision | Choice | Why |
|---|---|---|
| Unary `+` / `-` | Supported | Spec says "if implemented"; makes `-5` and `x = -y` work |
| Precedence of unary minus | Lower than `^` | Matches mathematics: `-2 ^ 2 = -4` |
| `2 ^ -1` | Allowed (`^` right side is a Unary) | Natural for users: gives 0.5 |
| Empty program | Valid | Zero statements is fine |
| Comments | Not supported | Keeps the DFA small |

## 3. Precedence and associativity (high → low)

| Level | Operators | Associativity |
|---|---|---|
| 1 | `( )` | – |
| 2 | `^` | **Right**: `2^3^2 = 2^(3^2) = 512` |
| 3 | unary `+` `-` | Right (prefix) |
| 4 | `*` `/` | **Left**: `8/4/2 = (8/4)/2 = 1` |
| 5 | `+` `-` | **Left**: `10-3-2 = (10-3)-2 = 5` |

## 4. Grammar BEFORE transformation (ambiguous and left-recursive)

```
Program → StmtList
StmtList → StmtList Stmt | ε
Stmt → Assignment | PrintStmt
Assignment → IDENTIFIER = Expr ;
PrintStmt → print ( Expr ) ;

Expr → Expr + Expr
     | Expr - Expr
     | Expr * Expr
     | Expr / Expr
     | Expr ^ Expr
     | + Expr | - Expr
     | ( Expr )
     | NUMBER | IDENTIFIER
```

### Problem 1: Ambiguity
`2 + 3 * 4` has two parse trees:

```
   Expr                      Expr
  /  |  \                   /  |  \
Expr + Expr              Expr  *  Expr
 2   /  |  \            /  | \     4
   Expr * Expr        Expr + Expr
    3       4          2       3
  (2 + (3*4) = 14)        ((2+3) * 4 = 20)
```

The grammar gives no rule for which operator binds tighter, and none for
`2 ^ 3 ^ 2` (grouping left or right). A parser cannot decide, so the grammar is **ambiguous**.

### Problem 2: Left recursion
`Expr → Expr + Expr` begins with `Expr` itself. A top-down parser calling
`parse_expr()` would call `parse_expr()` again immediately, forever.
`StmtList → StmtList Stmt` has the same problem.

## 5. Step 1: Remove ambiguity (one non-terminal per precedence level)

```
Expr    → Expr + Term | Expr - Term | Term          (left-assoc, lowest)
Term    → Term * Unary | Term / Unary | Unary       (left-assoc)
Unary   → + Unary | - Unary | Power
Power   → Primary ^ Unary | Primary                 (right-assoc)
Primary → NUMBER | IDENTIFIER | ( Expr )
```

- Lower-precedence operators live higher in the grammar, so they bind last.
- Left-assoc: the recursion is on the **left** (`Expr + Term`).
- Right-assoc: the recursion is on the **right** (`Primary ^ Unary`, and Unary leads back to Power).

Still left-recursive in `Expr` and `Term`, so we go on.

## 6. Step 2: Eliminate left recursion

Rule: `A → A α | β` becomes `A → β A'` and `A' → α A' | ε`.

Apply to `Expr` (α = `+ Term` or `- Term`, β = `Term`):

```
Expr  → Term Expr'
Expr' → + Term Expr' | - Term Expr' | ε
```

Apply to `Term`, and to `StmtList` (α = `Stmt`, β = ε → `StmtList → Stmt StmtList | ε`).

`Power → Primary ^ Unary | Primary` is not left-recursive but has a common prefix
`Primary` (left factoring). Factor it:

```
Power      → Primary PowerPrime
PowerPrime → ^ Unary | ε
```

## 7. FINAL grammar (LL(1))

```
 1  Program    → StmtList
 2  StmtList   → Stmt StmtList | ε
 3  Stmt       → Assignment | PrintStmt
 4  Assignment → IDENTIFIER ASSIGN Expr SEMICOLON
 5  PrintStmt  → PRINT LEFT_PAREN Expr RIGHT_PAREN SEMICOLON
 6  Expr       → Term Expr'
 7  Expr'      → PLUS Term Expr' | MINUS Term Expr' | ε
 8  Term       → Unary Term'
 9  Term'      → MULTIPLY Unary Term' | DIVIDE Unary Term' | ε
10  Unary      → PLUS Unary | MINUS Unary | Power
11  Power      → Primary Power'
12  Power'     → POWER Unary | ε
13  Primary    → NUMBER | IDENTIFIER | LEFT_PAREN Expr RIGHT_PAREN
```

Start symbol: `Program`. The scanner's `EOF` token marks the end of input.
This exact grammar is encoded in `core/grammar.py`.

### Why associativity still comes out right
After removing left recursion the grammar *looks* right-leaning, but the parser
builds the **tree** in a loop: `parse_expression` starts with the first Term as
`left`, and each `+ Term` it meets becomes `Binary(left, +, term)`, so
`10 - 3 - 2` becomes `((10 - 3) - 2)`. `^` uses recursion
(`Power' → ^ Unary`), so `2 ^ 3 ^ 2` becomes `2 ^ (3 ^ 2)`.

## 8. Example derivations (leftmost)

**`x = 2 + 3 * 4;`**

```
Program ⇒ StmtList ⇒ Stmt StmtList ⇒ Assignment StmtList
⇒ IDENTIFIER ASSIGN Expr SEMICOLON StmtList
⇒ x = Term Expr' ; ...
⇒ x = Unary Term' Expr' ;
⇒ x = Power Term' Expr' ⇒ x = Primary Power' Term' Expr'
⇒ x = 2 Power' Term' Expr'   ⇒ x = 2 Term' Expr'        (Power' → ε, Term' → ε)
⇒ x = 2 Expr'   ⇒ x = 2 + Term Expr'
⇒ x = 2 + Unary Term' Expr' ⇒ ... ⇒ x = 2 + 3 Term' Expr'
⇒ x = 2 + 3 * Unary Term' Expr' ⇒ ... ⇒ x = 2 + 3 * 4 ;
```

**`2 ^ 3 ^ 2`** (inside an Expr, after reducing to Power):

```
Power ⇒ Primary Power' ⇒ 2 Power' ⇒ 2 ^ Unary ⇒ 2 ^ Power
      ⇒ 2 ^ Primary Power' ⇒ 2 ^ 3 Power' ⇒ 2 ^ 3 ^ Unary ⇒ ... ⇒ 2 ^ 3 ^ 2
```

## 9. Parse trees (as the parser will show them)

Parse tree for `2 + 3 * 4` (multiplication sits deeper, so it is done first):

```
Add (+)
├── Number 2
└── Multiply (*)
    ├── Number 3
    └── Number 4          → 14
```

Parse tree for `2 ^ 3 ^ 2` (right-associative):

```
Power (^)
├── Number 2
└── Power (^)
    ├── Number 3
    └── Number 2          → 2^9 = 512
```

Parse tree for `-2 ^ 2` (unary minus below ^):

```
Unary (-)
└── Power (^)
    ├── Number 2
    └── Number 2          → -(4) = -4
```

Parse tree for `(10 + 5) * 2`:

```
Multiply (*)
├── Add (+)
│   ├── Number 10
│   └── Number 5
└── Number 2              → 30
```

## 10. Parser functions ↔ grammar rules

| Grammar rule | Function in `parser.py` |
|---|---|
| Program, StmtList | `parse_program()` (loop until EOF) |
| Stmt | `parse_statement()` |
| Assignment | `parse_assignment()` |
| PrintStmt | `parse_print()` |
| Expr, Expr' | `parse_expression()` (loop) |
| Term, Term' | `parse_term()` (loop) |
| Unary | `parse_unary()` (recursion) |
| Power, Power' | `parse_power()` |
| Primary | `parse_primary()` |

Tracing the trees above by hand is good viva practice.
