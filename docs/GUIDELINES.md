# profile.d Guidelines

> **Audience**: engineers working on this codebase. Nothing here describes how to use profile.d.
>
> **Purpose**: the conventions particular to profile.d. For how the pieces fit together, see [ARCHITECTURE.md](ARCHITECTURE.md).

The conventions on testing, JavaScript, shell, comments, documentation voice and markdown are under [Shared conventions](#shared-conventions) at the end of this guide, and this guide does not repeat them.

---

## 1. Shell

- **A hook's file name carries its order.** Files load in glob order and every file but `README.md` is sourced; there is no registry and no ordering metadata, so a hook that must run first is numbered first (`01-register-prompt-hooks`).
- **Compare a name in a variable of its own.** Bash `local` is scoped to the function, so a comparison reusing the variable of the loop that collects the names compares the last entry against itself.
- **Test that a cached value exists with `declare -p`,** never by reading its first element: an empty array and an absent cache read alike.
- **Test that `BASH_SOURCE[0]` names a file before trusting it.** Read inside a function it holds the string `main` under a pipe, never the empty string it holds at top level.
- **Refuse to link a path onto itself.** `mklink` removes its target before linking, so a self-targeting install deletes the tree.

The reasons are in [ARCHITECTURE.md](ARCHITECTURE.md), under Loading, Installing and Linking dotfiles.

## 2. Testing

- **`bin/install` is tested by sourcing it with `PROFILE_D_DEFINE_ONLY` set,** which suppresses the call to `main`. The removal cases run against a throwaway `$HOME`.
- **A hook that is a no-op outside an interactive shell is tested by sourcing it in an interactive shell.**
- **`tests/test.sh <image>` runs the real install, an update and a mise exercise in a container,** one distribution image per run; `just test-images` runs it per image and needs docker.

## 3. Documentation

Every page under `docs/` appears in the sidebar of `site/astro.config.mjs`, ordered by what a reader needs first: a task before a contract.

<!-- shared:conventions -->
## Shared conventions

Each rule names what is easy to get wrong, not what a competent engineer already does by reflex. A rule a tool enforces is still written down, so code is right the first time.
<!-- /shared:conventions -->

<!-- shared:testing -->
### Testing

A test pays for itself only by catching a regression that a user or consumer would notice and nothing cheaper catches. Every other test is maintenance cost.

#### Principles

- **Two-sided acid test.** A test fails on a wrong implementation and passes on a correct rewrite that keeps the contract: a rewording, a restyle, a refactor. One that fails the second half is a change detector and is deleted or rewritten to the contract, never updated to the new wording. Deleting or rewriting a test that pins implementation is ordinary work, never weakening the suite.
- **Test stable invariants** (keys, relationships, contracts), not derived or computed values, which break when logic legitimately evolves.
- **Test the public contract.** Input to output through the surface a consumer uses: an API, a command line, a protocol, a user journey. Real dependencies where practical.
- **Assert an observable outcome.** A test never ends at "does not raise"; it names the value, state, status or output that proves the behaviour.
- **Each behaviour once, at the lowest layer that observes it.** A pure function's variants are one table in its unit test. Its wiring into a page or a command is one end-to-end case. A component test replaying an end-to-end journey is a duplicate.
- **One table row per equivalence class of input,** never one test per example, per tool, per status or per flag.
- **A change adds a test only for a new or changed public contract that no test covers.** A rewording, a restyle or a refactor adds none. Removed behaviour removes its test.
- **A fix proves itself once.** The fails-before, passes-after run is a one-off against the unfixed code. A regression test stays only for a silent failure that can plausibly recur (a race, data loss, a leak, a contract between modules), folded into the contract test it extends and named for the behaviour.
- **Keep as load-bearing:** one negative case per conformance rule or error code, real-dependency integration, containment, data loss, races, leaks, and a property test where a pure helper promises something for every input.
- **A property test states the helper's contract, never its implementation.** The expected value comes from the contract or an independent parser, never from the helper's own arithmetic. A counterexample the search finds is pinned beside its fix.
- **Coverage floors and mutation runs locate untested contracts and are never quotas.** A surviving mutant in a string literal or display code is no gap, a line reached only through a private-helper test is not covered, and one test may cover several claims.

#### Expected values and mocks

- **The expected value is independent of the code under test.** A literal written by hand, or the output of an independent reader. Never a field read back from the config it was parsed from, a live object's own attribute, a constant, or a formula recomputed from the source's own rounding or formatting.
- **Ask what source change would make the test fail.** If the only answer is editing the artifact the expectation was derived from, it is not a test.
- **A message or refusal is asserted by its kind and its subject:** the error code, exit status or field, and the thing it names. Not by a sentence copied from the source. A log line is asserted by its level and the object it names, never by its text. Where text is the product, one golden per artifact, regenerated by a command and reviewed in the diff.
- **Do not mock a pure function** to isolate a test. A hand-written stand-in diverges silently from the real one, and the real logic never runs. Mock only what is impure: the network, the clock, non-determinism. Where a mock is unavoidable, its shape is reviewed against the real implementation whenever that changes.
- **A bound is checked against a fixture past it.** `<= CAP` over fewer rows than the cap passes with the cap removed.
- **Two hand-kept copies are never held in step by a test.** Import one copy, or generate one from the other and check the generator once. A hand-written document is checked at release review, never by a suite test that reads it.
- **A test whose failure only warns cannot fail the run.** Make it block or delete it.

#### Not tested

- **Language and framework guarantees:** dataclass defaults, `default_factory` execution, enum or `Literal` membership, `isinstance` on typed constructs, a framework's serialization, render counts. The declaration is the spec.
- **A mocked collaborator echoed back:** mocking the only collaborator and asserting its return reaches the response tests the framework.
- **Presentation:** colours, classes, glyphs, pixel distances. The visual snapshots own the look.
- **Style, naming, ordering, charset, import policy and "every X declares Y" rules.** Those are lint steps, never test cases, and the lint script gets no tests of its own.
- **Private functions and private attributes.** Test through the public surface. A branch only a private-helper test reaches is dead code or a missing public test.
- **The harness:** fakes, shims, stand-in databases, fixtures, sandboxes and test helpers. Delete the test unless the harness ships to users.
- **A past bug's one-off shape:** a test named after an incident or a review ruling, or one per error variant a fix once handled.

#### Tests that fail on no bug

| Shape                 | Example                                                                               | Fix                                        |
| --------------------- | ------------------------------------------------------------------------------------- | ------------------------------------------ |
| Same-source assertion | parse a config, assert a field read from the same file                                | an independently authored literal          |
| Reimplemented mock    | a hand-rolled formatter standing in for the real one                                  | let the real function run                  |
| Change detector       | `assert "whoever maintains" in err.detail`; a button's colour; `mock.call_count == 2` | assert the kind and the subject, or delete |
| Agreement test        | a constant compared with its twin in another file                                     | one copy, imported or generated            |
| Convention test       | an AST walk in pytest flagging `open()` without an encoding                           | a lint rule                                |
| Layer duplicate       | a component test and an end-to-end spec with one title                                | keep the lowest layer plus one wiring case |
| Private surface       | calling `svc._fork_copy()` directly                                                   | go through the public API                  |
| Incident pin          | a test named for one review ruling; one test per error variant a fix once handled     | fold into the contract test or delete      |
| Harness test          | asserting a stand-in database answers like the vendor                                 | delete                                     |

#### Running tests

- **A warning fails the step that prints it.** Test runners escalate warnings to errors, and every other step of the gate passes its output through a filter that fails on a warning line. A warning that cannot be removed at its cause is dropped by name with the reason it cannot be, so any other warning from the same tool still fails.
- **Writes go to temporary paths,** never the working tree.
- **The suite opens no network socket.** A test needing a loopback server opts in for that module alone.
- **Every run is capped** in time and memory by the recipe; a heavier run raises its own cap through the recipe's variables.
<!-- /shared:testing -->

<!-- shared:shell -->
### Shell

#### Style

- **`#!/bin/bash`,** never `#!/bin/sh` unless POSIX portability is genuinely needed. A single-line `# ...` header comment follows the shebang.
- **`set -euo pipefail` right after the header.** A file that omits it says why: a sourced file must not leak strict mode to its caller, and a command pass-through must not impose it on arbitrary commands.
- **A wrapper script invoking a Python project uses `uv run --directory <absolute path>`,** which keeps the invocation independent of the working directory.
- **`[[ ]]` over `[ ]`,** `$(...)` over backticks, `realpath` for robust path resolution.
- **Quote every expansion:** `"$var"`, `"${arr[@]}"`.
- **Functions and locals are lowercase** with underscores, locals declared with `local`; a private helper is underscore-prefixed. Environment exports and constants are UPPERCASE; constants sit at the top of the script. No camelCase.
- **A public function has a single-line `# ...` comment immediately before its definition.** A private helper gets one only where it names something a reader would get wrong. Section markers (`# ----`) appear only in in-container installation scripts.

#### Pitfalls

- **An unquoted expansion word-splits and globs.** `[[ "$config_path" = "foo" ]]`, never `[ $config_path = "foo" ]`.
- **`cd "$dir" && cmd` without strict mode runs in the wrong directory when `cd` fails.** Rely on `set -e`, `cd "$dir" || exit 1`, or `pushd` and `popd`.
- **Never loop over `ls` output.** Use a glob, with `shopt -s nullglob` where no match is possible.
- **A pipeline reports only its last command's status.** `pipefail` is part of strict mode; otherwise check `PIPESTATUS`.
<!-- /shared:shell -->

<!-- shared:js-ts -->
### JS and TS

Biome formats and lints where the project configures it, `tsc` checks types under `strict`, and Vitest runs the unit tests.

#### Naming and files

- **camelCase** for functions, methods, variables and parameters. **PascalCase** for classes, components, type aliases and `@typedef` names. **UPPER_SNAKE_CASE** for module-level constants.
- **File names:** PascalCase for a file holding one component or class; camelCase by domain otherwise (`sessionTree.js`), never a generic `helpers.js`.

#### Types

- **Inference first:** a value the checker already types gets no annotation.
- **A declaration annotation where the code reads a narrower or wider type than the checker infers.**
- **A cast only where it widens.** `as const` and `satisfies` are not casts of this kind.
- **No `any`.** A value of unknown type is `unknown`, checked before it is read.
- **Where semicolons are omitted, a statement never opens with a parenthesis or a cast;** it continues the line before. Bind the value to a `const` first.
- **An expression carrying several casts, or a cast in the middle of one,** is split into statements, each value in a `const`.
- **A value narrowed by a check is copied into a `const` before a closure reads it.** Inside a callback the checker forgets the narrowing of a `let` or a property.

#### Narrowing

- **Never narrow with a cast,** in JSDoc form or TypeScript's `as`, or with a non-null assertion `x!`. It only quiets the checker, and the program still fails on the missing value at a line that names nothing. A value that may be null, undefined, unknown or wider than the code reads (a query selector, a lookup, `find`, a ref's `current`, a caught value) is checked.
- **A required value:** an explicit throw naming what is missing. Product code holds one generic helper, `must(value, what)`, returning the value or throwing `what is missing`. A function serialized into another context, such as a Playwright `page.evaluate` body, carries the check inline, since it imports nothing.
- **A narrower type:** an `instanceof` check. A caught value is `unknown`: `instanceof Error` first, then `'field' in thrown` with a `typeof` check for any field beyond `Error`'s.
- **A legitimate absence is tolerated** where the code's contract says the value may be missing: a poll waiting for something not drawn yet returns false, an optional element is skipped. `?.` and `??` belong there, never in place of a throw to satisfy the checker.
- **Test and spec files keep their casts:** a stub factory casts its partial object to the real type once, and a looked-up element is cast where the test reads it. Shared helpers and stand-ins that tests import follow the rules above and fail on missing data instead of tolerating it.

```javascript
const root = must(document.getElementById('root'), '#root')
```

#### File header and layout

- **Every file opens with a one-line `/** Brief description. */` comment,** after a shebang where there is one, then a blank line before the imports. A file that only re-exports (a barrel) carries none. A test file carries its file header and no other comment unless the comment rules admit one: test names document.
- **A blank line separates a multi-line block** (an `if`, loop, `try`, function, object or call spanning lines) from the statements around it; consecutive one-line statements stay tight.
<!-- /shared:js-ts -->

<!-- shared:js -->
### JS

JavaScript is typed through JSDoc and checked by `tsc` under `strict` with `checkJs`.

#### Types in JSDoc

- **A declaration annotation is a type tag:** `/** @type {?HTMLElement} */` above `const undo = document.querySelector('#undo')` makes the generic lookup return that type.
- **A widening cast is a type tag over a parenthesized expression:** `new Set(/** @type {string[]} */ ([]))`.
- **A cast that narrows is the same form and is never written:** `/** @type {HTMLElement} */ (document.getElementById('root'))` claims the element is present, and a missing one crashes later, naming nothing. Use `must` or an `instanceof` check.

#### JSDoc and layout

- **A blank ` *` line separates a JSDoc description from its first tag.**
- **A one-line block holds a description alone, or one of `@type`, `@import`, `@typedef` or `@satisfies`.** A block carrying any other tag (`@param`, `@returns`, `@template`, `@property`) is multi-line, each tag on its own line.
- **A function bound to a name,** whether a declaration, a `const` arrow or a method, types its parameters, and its return where stated, in its own JSDoc block: one `@param {T} name` line per parameter or prop, a description after the name optional, `@returns {T}` where the return type is stated. Its parameters carry no inline type.
- **A callback passed as an argument** (`useCallback`, `.map`, an options value) is anonymous: its parameters keep an inline `/** @type {T} */`.
- **A description or tag description that restates the name or the type is deleted.**
- **A JSDoc type tag is a type annotation `tsc` reads,** not a comment the comment rules count. A line of prose in a block, a description or a tag's text, is a comment and clears the comment rules on its own terms, so a summary line is written only where it does.
- **A blank line precedes a JSDoc block that follows code;** a block that opens a file or a scope needs none.

```javascript
/**
 * @param {number} seconds
 * @returns {string}
 */
function formatDuration(seconds) {
  return `${Math.floor(seconds / 60)}m ${seconds % 60}s`
}
```
<!-- /shared:js -->

<!-- shared:comments -->
### Comments

#### The default is none

- **A comment is denied by default.** Code is the documentation, and a comment concedes the code failed to carry its own meaning.
- **A comment needs one named thing a senior reader gets wrong without it:** a gotcha, a non-obvious algorithm, a deliberate deviation, or a constraint invisible from the line. If it cannot be named in one sentence, there is no comment. "It clarifies" and "it documents intent" name nothing.
- **On a typical change the right number of new comments is zero.** A change that adds several claims the code is unreadable, and the fix is usually a name, a smaller function or an extracted constant.
- **The default binds every comment form:** inline, trailing, block, banner, commented-out code, TODO bodies and test comments, and a rewrite that introduces prose the old comment did not carry. Compressing, correcting or deleting an existing comment is not adding one.
- **Exceptions that need no named justification:** the file header, and the public-surface docstring a language section above requires. A private member's docstring is not an exception.
- **Deleting a comment requires it to be wrong, stale or one of the shapes below,** never merely uncertain.

#### What a comment is

- **Code shows how; a comment explains why,** and only when it is non-obvious to a senior reader. The audience is engineers who know the language, the libraries and this codebase.
- **Never explain language semantics, library APIs, type-system mechanics or arithmetic clear from the line,** narrate obvious control flow, or restate a name, except in the mandated public-surface docstring above.
- **Never narrate change history:** "was", "previously", "replaced Y", "now does Z instead of W". Describe the current state; version control tracks the rest.
- **Never reference an ephemeral coordination identifier:** a ticket id, sprint number, pull-request number, cutover date or tracker tag. Code is durable and a reader of this repository cannot resolve them. The same holds for test names and docstrings. The one exception is the marker for an inherited claim that cannot be verified, `per <source>, unverified here`, which records epistemic status.
- **Never record deliberation:** hedging, self-address, "not sure if", "tried X first", "revisit later". The reader gets the conclusion. Residual uncertainty about the subject is a fact and stays ("unverified on version 8").
- **Never define a thing by who calls it today.** State the contract: inputs, guarantee, failure mode.
- **Never write a count or roll-call of code artifacts in prose** ("the three adapters", "five stages"). Name the pattern, not the population.
- **A statement that was true when written and cannot announce its own staleness** ("currently", "not yet", "the new parser", a measurement) does not belong in a surface that implies permanence. Put it in a tracker or a report that carries its own date.
- **A TODO is `TODO: category: explanation`,** with enough context to act on without the surrounding code. It is reserved for follow-up work outside the change's scope, never for deferring part of the change itself.

#### Form and width

- **One line is the target, not the floor.** A second line carries a fact the first does not, or it is deleted.
- **Lines stay near 100 to 115 characters,** or the formatter's limit where one is set. A comment that compresses to one line is one line, and a block comment keeps the one-line target instead of wrapping a paragraph; one that does not is split into tight lines, each a complete thought, never word-wrapped mid-thought and never one crammed line.
- **Match the local style.** A multi-line docstring next to one-line siblings is wrong; match the file.
- **Form follows role** in a language with two comment forms. A block comment (`/** */`, a docstring) describes the subject it sits on: a file header, a module-level or class-level declaration. A line comment (`//`, `#`) explains code inside a body, even above a local declaration. A note trailing a declaration moves above it as a block comment.
- **Every file declares its purpose at the top,** in the form the language uses: a docstring, a `/** */` line or a `#` header.

#### Characters

- **Code, comments, docstrings and identifiers are pure ASCII.** Hyphen for dashes, `<=`, `>=`, `!=` and `->` for operators, straight quotes. Prose in a comment stays ASCII even where a string literal does not.
- **A string literal is ASCII unless it is user-facing display text:** a prompt, a label, a human-facing error message. Test, log and internal strings stay ASCII.
- **Markdown prose and plain-text documents are exempt.** A fenced code block inside Markdown is not.

#### The sweep

- **Every code change ends with a comment sweep,** a one-line edit as much as a large one. Re-check each comment and docstring the change touched against these rules, and list each with its verdict. "Comments reviewed" with no list does not clear it.
- **A comment the change added arrives with the thing it needed to name.** Without it, the comment is removed.
- **Ending with fewer comments than the change started with is a normal, good outcome.**
<!-- /shared:comments -->

<!-- shared:documentation -->
### Documentation voice

Every document except `README.md` states what the product does, in a neutral register: site pages, guides, references, guidelines and architecture documents. A README keeps a voice of its own. Prose that is itself the product, such as marketing copy, is outside the rule.

- **Always state what a feature does, what a command prints, what appears on screen, or what a file holds.**
- **Always give a heading the name of what its section contains.**
- **Never describe an audience:** what people, users, newcomers, readers or teams do, want, reach for, configure first or get wrong.
- **Never write a line whose job is to persuade:** a slogan, a closing flourish, a contrast with another tool.
<!-- /shared:documentation -->

<!-- shared:markdown -->
### Markdown

Markdown is end-user prose, which the ASCII rule for code does not reach.

- **One line per paragraph.** A paragraph, list item or quote is never hard-wrapped; the renderer wraps it. Newlines carry structure only: a blank line between paragraphs, one line per list item, table row and heading.
- **The dash is the em dash `—`,** never a spaced hyphen. A spaced hyphen in prose, a heading or a table cell fails `just lint`.
- **Code spans, fenced code, command lines, HTML comments and quoted text keep their hyphens.** A fenced code block follows the code rules, so its content is ASCII.
- **A fence names its language,** so it highlights.
- **Generated Markdown follows the same shape,** so a regenerated page passes the check it is compared against.
<!-- /shared:markdown -->
