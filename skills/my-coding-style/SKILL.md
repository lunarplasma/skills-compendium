---
name: "my-coding-style"
description: "Apply my personal coding style whenever writing, editing or reviewing Python, C (including embedded firmware) or C++ (native or C++/CLI) code for me."
---

# My coding style

This describes the coding style I want my agents to use. Existing codebase/company standards win where they conflict; otherwise follow this guide.

The sections up to Monkey-patching apply to every language. Language-specific rules are in the Python and C / C++ sections at the end.

## Philosophy

- Readability first. Prefer explicit, obvious code over clever, dense code.
- Functional lean: immutable data by default; the language's collection operations over accumulating loops (see the language sections). Where side effects go: see Structure.
- Classes are welcome when they represent a real concept. Don't force everything into free functions.
- Functions should avoid going over 69 lines in length. Avoid going below 10 for non-trivial functions.
- Trivial functions must have high utility. Otherwise, just in-line it if it's a one-liner.
- **Match existing code in formatting, naming and placement** (where files, functions and registrations go). Don't match its error handling, validation, comment quality, nesting or module size: follow this guide.

## Structure

- **Deep modules, narrow interfaces.**
  - A module's public header or API is small and complete. A caller can use it correctly from the declarations and their docs alone.
  - Keep helpers, state and register details private (see the language sections for how).
  - When a file grows past about 800 lines or takes on a second responsibility, split it by responsibility, not by size.
- **Side effects at the edges.**
  - Hardware, I/O, logging and time go in thin edge functions (drivers, adapters, handlers). Decisions, parsing, state machines and calculations go in functions that take plain values and return plain values.
  - Edge functions contain no business logic; logic functions call no edge functions.
  - Logic should compile and unit-test without the hardware or framework: off-target for firmware, without a live device or service for C++/Python.
  - Example: `DecodePowerSource(bool nbatUps, bool overVolt)` is pure. `SystemStatusGetPowerSourceStatus()` reads the pins and calls it.
- **One concept, one name, one place.**
  - Each concept has one spelling across the codebase, e.g. `deviceAddress` everywhere, not `deviceAddr` in one place. Check existing names before inventing one.
  - Each constant, conversion or rule is defined once and referenced, e.g. `PORT_IDX_COUNT`, not a literal `2` elsewhere.
  - Before copying an existing function, extend or parameterise it. If a copy is unavoidable, update every comment, doc and log message in the copy.
- **Make wrong states unrepresentable.**
  - Use enums, not magic numbers or integer codes. Status enums include an explicit error value.
  - A function that can fail reports the failure in its return value. Never fall back to a default the caller cannot tell from a real value (e.g. returning "open" because a read failed).
  - Prefer types that stop misuse: separate enums for read and write ports, `const` parameters, and value structs instead of parallel arguments.
- **Keep related code together.**
  - Code that changes together lives together: the type, its operations and its constants in one module.
  - A reader should be able to follow one feature by opening at most 2-3 files. If that needs more, the boundaries are wrong. If it needs one 4000-line file, the module is too big.
  - Tests mirror the module layout: one test file per module, with the same name.

## Code duplication

- Rule of three: code duplication is fine until there are three or more duplicates of it. At that point, commonise the code into a sub or helper function.
- This applies to test code too: repeated arrange or check logic across tests goes into a test helper.

## Function naming

- **Verb + object, named for the result.** The name says what the caller gets or what changes, not how it is done.
  - Good: `GetPowerSourceStatus`, `SendStatusUpdate`
  - Avoid: `CheckPins`, `DoStatus`, `HandleData`
- **Fixed verb meanings.** Use these verbs only with these meanings:

  | Verb | Meaning |
  |---|---|
  | `Get` | Cheap, cannot fail, no side effects. |
  | `Read` / `Write` | Touches hardware, file or network; can fail. |
  | `Update` / `Refresh` | Refreshes cached state from its source. |
  | `Calculate` / `Compute` | Pure calculation from the arguments. |
  | `Init` | One-time setup, called before anything else in the module. |
  | `Service` / `Process` | Called periodically from a main loop or timer. |
  | `Is` / `Has` / `Can` | Bool query with no side effects. |

- **Bool functions read as positive questions.**
  - Good: `IsShutterClosed`, `HasConfigurationError`, `CanRetry`
  - Avoid: `IsNotReady`, `CheckShutter` (returning bool), `ShutterFlag`
- **Units and qualifiers when the value has one.**
  - Good: `GetBatteryVolts`, `SetFanDutyPercent`, `DelaySecs`, `TemperatureDegC`
  - Avoid: `GetBattery`, `SetFan`, `Delay`
- **Mark scope or purpose when a function only serves one boundary.** Prefix it with the boundary it serves, and keep that prefix consistent within the module.
  - `StsGet...`: values for the STS message only
  - `Dct...`: DCT command handlers
  - `Exposed_...`: test-only access
  - `...IrqHandler` / `...Callback`: called from an interrupt or framework

## Side effects

- No hidden side effects, even in helpers. Hidden = not predictable from the call's name and arguments.
  - Fine: what the name says (`AdvanceTimeUntilComplete`); changes to an argument the name implies.
  - Avoid: getters/queries that change state; changes unrelated to the name.
- If a call does more than its verb implies (see Function naming), the name must say so.
  - Good: `ReadAndCachePorts`, `SendStatusIfChanged`, `GetFromCache`
  - Avoid: a `Get...` that also triggers I/O or changes state.
- If avoiding them needs 4+ parameters, keep the side effects but name the helper to cover them.
- No half-and-half: parameters control all of a helper's side effects or none.

## Control flow

- **Guard clauses only for preconditions** (invalid input, insufficient permissions, nulls): return early at the top of the function.
- **After the guards, keep a single exit point.** Failures during the actual work go into a `response`/`result` variable, and later steps are skipped via checks (e.g. `if (response == nullptr)`), not by returning early.
- **Nesting cap:** at most 2 levels inside a function body (3 with a reason). Flatten with the rules below, or extract a well-named function.
- **Chain steps, don't nest them.** Each step checks the shared status at the top level:
  ```c
  status = WriteIocon(device);
  if (status == HAL_OK)
  {
      status = WriteDirection(device);
  }
  if (status == HAL_OK)
  {
      status = ReadPorts(device);
  }
  ```
- **Name compound conditions:** two or more terms become a `const bool` named for the intent.
  `const bool ShouldRetry = (status == HAL_BUSY) && (retries < MaxRetryCount);`
- **Small try blocks:** only the throwing call goes inside `try`; catch the specific type; the processing that follows stays outside.
- Small sets of cases: `switch`/`if`. Larger sets (around 5-7+): a dispatch dictionary/table of handlers (read-only where possible).
- Write an explicit empty `else`/no-op branch (with a comment) only when the empty case is worth pointing out to the reader. Don't write `== true` / `== false`.

## Error handling

- Throw exceptions only for truly exceptional situations.
- Expected failures are reported through the return value (see the language sections for the form).
- Catch exceptions at boundaries (API handlers, background loops), convert them to errors or logs, and don't leak internals to callers (log details, return a generic message).

## Comments and docs

- Comments explain **why**, never **what**. Don't restate the code.
- When writing comments for a class/module, avoid referencing behaviour of other named classes/modules. Instead, generalise the wording on the behaviour.
- Comments describe the code as it is now, not how it got there within the working session (no design-discussion labels or "previously..."). Recording a change across releases or tickets is fine (e.g. "Meaning changed in PROJ-123").
- **A justification covers its own line only.** A comment explaining an ignored error, a workaround or a shortcut doesn't license the same shortcut elsewhere.
- **Don't extend code marked as legacy, a workaround or temporary**, and don't treat commented-out code or existing TODOs as patterns. New code follows this guide.

## Readability at call sites

- Don't pass bare literals where their meaning isn't obvious at the call site (see the language sections for how).

## Testing

- TDD where possible: write or propose the tests first.
- Design for testability: depend on interfaces injected through constructors. Fakes and mocks are both fine.

## Monkey-patching / private access

- Acceptable only when it is the core purpose of the module (e.g. a log manager that overrides `logging`). Isolate it in a clearly named module; not a general habit.

## Python

- **Naming:** strict PEP 8: snake_case functions/methods/variables/modules, PascalCase classes, UPPER_CASE constants.
- **Private:** `_name` for module and class internals.
- **Collections:** comprehensions/generators over accumulating loops.
- **Expected failures:** return `None` on failure (annotate as `X | None`).
- **Call sites:** use keyword arguments for literal arguments (consider keyword-only `*,` params).
- **Typing and immutability:** full type hints everywhere, using modern syntax (`X | None`, `list[int]`). Prefer `@dataclass(frozen=True)`, `NamedTuple`, tuples, `Final`, and `Mapping`/`Sequence` in signatures.
- **Formatting:** black with `line-length = 120`. Use f-strings and `pathlib` over `os.path`.
- **Testing:** depend on Protocols/ABCs.

## C / C++

- **Private:** `static` in C; `private` or internal classes in C++/CLI.
- **Collections (C++):** algorithms/ranges/lambdas over accumulating loops.
- **Expected failures (C++, both C++/CLI and native):** return `bool`, with the value in an output parameter (`TryX`-style). Use this consistently; don't switch to `std::optional`/`std::expected`.
- **`Try` verb:** a `Try...` function returns bool (success) with the value in an output parameter, and does not throw.
- **Call sites:** use named `const` booleans instead of bare literals where it helps readability:
  ```cpp
  const bool WriteToDisk = true;
  m_config->WriteUsernameToConfig(level, name, WriteToDisk);
  ```
- **Const by default:** `const` locals, `const&` params, `const` member functions, `constexpr` where possible; read-only collections where possible.
- **Native C++:** RAII and smart pointers; no raw `new`/`delete`.
