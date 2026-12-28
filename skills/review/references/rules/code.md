# Code structure and types

Only report these when they can fail at run time. Style and taste are not findings. If the project
already has a type checker or a tool that finds import cycles, run it: its answer is better than
reading. Do not install anything, and do not run tools that execute the project's code.

### CODE-01 Circular import that is used while loading
- **Severity:** high
- **Find:** Modules that import each other, directly or through an index file, where one uses the other at the top level: `extends`, a decorator, a constant, a call. Also dependency injection cycles hidden with `forwardRef`, lazy injection or a setting that allows them.
- **Breaks:** One module sees the other half loaded, and gets `undefined` or an import error. Whether it happens depends on which file loads first, so a new import in an unrelated file, or a test, can break startup.
- **Skip when:** The import is for types only, or each side uses the other only inside functions that run later. In Go, a cycle does not compile.
- **Fix:** Move the shared part to a third module, or pass the dependency in. A lazy import only hides it.
- **Prove:** Load each module of the cycle on its own as the first import.

### CODE-02 Outside data trusted because of its type
- **Severity:** high
- **Find:** `JSON.parse(…) as Order`, a response, message, webhook, cached object, database JSON field or environment variable used as a typed value with no check at run time. Python type hints and TypeScript types check nothing at run time.
- **Breaks:** The other side leaves out a field or sends a string. The error appears far from its cause, or `"10" + 5` is saved as `"105"`.
- **Skip when:** A validator or a decoder that rejects bad input runs at the boundary.
- **Fix:** Parse with a schema where data enters (zod, Pydantic, Bean Validation, strict decoding), and reject or dead-letter what does not fit.
- **Prove:** Send a missing field, a null and a wrong type. Assert a clear rejection and no write.

### CODE-03 Type errors hidden or never checked
- **Severity:** medium
- **Find:** On code that handles important data: `any`, `as unknown as`, `@ts-ignore`, `# type: ignore`, `!`, raw types. `strict` turned off. A build that only strips types (esbuild, swc, tsx, Babel) with no separate type check in CI.
- **Breaks:** The checker had found the null or the wrong field, and nobody saw it before production.
- **Skip when:** The place is narrow, explained, and covered by a test or a check at run time.
- **Fix:** Give it the right type or validate it. Run the type checker in CI, and turn strict settings on one folder at a time.
- **Prove:** Remove the suppression, run the checker, and follow the error to a real input.

### CODE-04 Missing or new value not handled
- **Severity:** medium
- **Find:** Lookups used without a check for "not found" (`find`, first row, map access, index); a `switch` over a status with no default, or with a default that does nothing; unchecked type assertions.
- **Breaks:** A deleted user or a new status from a provider crashes the handler, or falls through and leaves the record stuck.
- **Skip when:** A constraint guarantees that the value exists, or the compiler checks that all cases are covered.
- **Fix:** Handle the missing case on purpose. Make an unknown value fail loudly and keep it for later. Let the compiler check that all cases are covered.
- **Prove:** Pass an unknown status and an ID that does not exist.

### CODE-05 Numbers that change silently
- **Severity:** high
- **Find:** Money in floating point; 64-bit IDs or `bigint` read into JavaScript numbers; narrowing casts; integer overflow in counters or amounts.
- **Breaks:** Totals are off by a cent and never reconcile. An ID above 2^53 is rounded and points to another record.
- **Skip when:** The values are approximate by nature, or known to stay small.
- **Fix:** Whole cents or a decimal type for money, strings or `BigInt` for large IDs, and checked conversions.
- **Prove:** Use 0.1 + 0.2, and an ID of 9007199254740993, from end to end.
