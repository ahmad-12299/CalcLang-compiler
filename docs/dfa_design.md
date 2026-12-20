# CalcLang Scanner: Token Specification and DFA Design

## 1. Token specification

| Token | Lexeme / pattern | Example |
|---|---|---|
| IDENTIFIER | letter or `_`, then letters, digits, `_` | `x`, `total_2` |
| NUMBER | digits, optionally `.` and digits | `10`, `3.14` |
| PLUS | `+` | |
| MINUS | `-` | |
| MULTIPLY | `*` | |
| DIVIDE | `/` | |
| POWER | `^` | |
| ASSIGN | `=` | |
| LEFT_PAREN | `(` | |
| RIGHT_PAREN | `)` | |
| SEMICOLON | `;` | |
| PRINT | keyword `print` (an identifier found in the keyword table) | |
| EOF | end of input | |

Ignored: space, tab, carriage return, newline (newline also increments the line counter).
Case-sensitive: `Print` is an identifier, `print` is the keyword.

## 2. Regular definitions

```
letter     → [A-Za-z_]
digit      → [0-9]
identifier → letter ( letter | digit )*
number     → digit+ ( . digit+ )?
```

`print` matches `identifier`; after the DFA accepts, the scanner looks the lexeme up in
the keyword table and changes the type to PRINT. This is the standard approach, and
it keeps the DFA small.

## 3. Lexical errors

| Situation | Example | Message |
|---|---|---|
| Invalid character | `@`, `#`, `$`, `.5` (starts with `.`) | `Invalid character: @` |
| Dot with no digit after it | `3.` | `Malformed numeric literal: 3.` |
| Second decimal point | `1.2.3` | `Malformed numeric literal: 1.2.3` |
| Number glued to letters | `12abc` | `Malformed numeric literal: 12abc` |

**Error recovery rule:** when a number goes wrong, the scanner swallows the rest of the
"word" (letters, digits, dots) so one bad literal gives one message. It never swallows a
following `;`, `)`, space or end of file, so `3.;` reports `3.` and still scans the `;`.

All messages carry the line and column where the lexeme **started**. The scanner records the
error, skips the bad lexeme, and continues, so one run can report several errors.

## 4. DFA states

| State | Name | Accepting? | Meaning |
|---|---|---|---|
| S0 | START | no | Between tokens. Skips whitespace, decides where to go. |
| S1 | IN_IDENTIFIER | **yes** → IDENTIFIER (or PRINT) | Read a letter/`_`, then letters/digits/`_`. |
| S2 | IN_INTEGER | **yes** → NUMBER | Read one or more digits. |
| S3 | AFTER_DOT | no | Read `digits .`; needs at least one digit. |
| S4 | IN_FRACTION | **yes** → NUMBER | Read `digits . digits`. |
| S5 | OPERATOR | **yes** → the operator token | One of `+ - * / ^ = ( ) ;`. Accepted immediately. |
| ERR | ERROR | – | Dead state: invalid char or malformed number. |

(S5 stands for the nine single-character accepting states. They are drawn as one to keep the diagram readable.)

## 5. Transition table

Columns are character classes. `-` means "no transition" (see notes below).

| State | letter / `_` | digit | `.` | operator or delimiter | whitespace | other | end of input |
|---|---|---|---|---|---|---|---|
| S0 START | S1 | S2 | ERR (invalid char) | S5 (accept) | S0 (skip) | ERR (invalid char) | EOF token |
| S1 IN_IDENTIFIER | S1 | S1 | accept (back up) | accept (back up) | accept (back up) | accept (back up) | accept |
| S2 IN_INTEGER | ERR (`12abc`) | S2 | S3 | accept (back up) | accept (back up) | accept (back up) | accept |
| S3 AFTER_DOT | ERR (`3.x`) | S4 | ERR (`3..`) | ERR (`3.`) | ERR (`3.`) | ERR | ERR (`3.`) |
| S4 IN_FRACTION | ERR (`1.2x`) | S4 | ERR (`1.2.`) | accept (back up) | accept (back up) | accept (back up) | accept |

**"Accept (back up)"** means the character that ended the lexeme is *not* part of it.
The scanner does not consume it; it is read again from S0 as the start of the next token
(this is the "retract / lookahead" step of a real scanner).

## 6. Transition diagram

```mermaid
stateDiagram-v2
    [*] --> S0_START
    S0_START --> S0_START: whitespace
    S0_START --> S1_IDENT: letter or _
    S0_START --> S2_INT: digit
    S0_START --> S5_OP: + - * / ^ = ( ) ;
    S0_START --> ERR: any other char
    S1_IDENT --> S1_IDENT: letter, digit, _
    S2_INT --> S2_INT: digit
    S2_INT --> S3_DOT: .
    S2_INT --> ERR: letter or _
    S3_DOT --> S4_FRAC: digit
    S3_DOT --> ERR: anything else
    S4_FRAC --> S4_FRAC: digit
    S4_FRAC --> ERR: . or letter or _
```

Accepting states: **S1** (IDENTIFIER / PRINT), **S2** and **S4** (NUMBER), **S5** (operators).
Any character not shown on an arrow from an accepting state ends the token ("accept, back up").

ASCII version (for the report):

```
                 letter/_             letter/digit/_
        ┌──────────────────► (S1) ◄───────┐
        │                      └───────────┘
        │   digit              digit                .            digit
 ──► [S0] ───────────────► (S2) ◄──┐ ───────────► [S3] ───────────► (S4) ◄──┐
   ↺ │ ws                     └─────┘                                 └─────┘
     │ + - * / ^ = ( ) ;                                             digit
     └──────────────────► (S5)
     │ anything else
     └──────────────────► [ERR]        ( (X) = accepting, [X] = non-accepting )
```

## 7. Scanner algorithm (pseudo-code)

```
tokens = []; i = 0; line = 1; col = 1
while True:
    state = START
    skip whitespace (newline: line += 1, col = 1)
    if at end: emit EOF; stop
    start_line, start_col = line, col; lexeme = ""
    c = current char
    if c is letter/_ :   state = IN_IDENTIFIER
    elif c is digit :    state = IN_INTEGER
    elif c in "+-*/^=();": emit that token; advance; continue
    else: record "Invalid character"; advance; continue

    loop:  # follow transitions
        add c to lexeme, advance
        look at next char → apply the transition table
        if no transition and state is accepting: emit token (check keywords); break
        if transition leads to ERR: consume rest of the bad lexeme, record error; break
```

## 8. Line and column tracking

Both start at 1. Each character read increments `column`. A newline sets `column = 1`
and increments `line`. A token's position is the position of its **first** character.
