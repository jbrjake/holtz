# Merge Protocol — Worked Examples

> One example of each class defined in [merge-protocol.md](merge-protocol.md), and
> two of telling the same bug from two bugs at the same place.

All examples assume a Python web application codebase.

### Example 1: Agreement (same bug, same severity)

**Holtz finding:**
```markdown
### BH-011: Missing input validation in user registration
**Severity:** HIGH
**Category:** bug/security
**Location:** `app/routes/auth.py:47`
**Problem:** The `register_user` endpoint accepts email input without validation,
allowing malformed or malicious email strings to reach the database layer.
```

**Justine finding:**
```markdown
### BJ-004: No email validation on registration endpoint
**Severity:** HIGH
**Category:** bug/security
**Location:** `app/routes/auth.py:49`
**Problem:** The registration handler does not validate the email field before
passing it to `create_user()`. Invalid emails are stored without error.
```

**Same place:** same file, lines 47 and 49 are within 5.
**Same bug:** validating the email in `register_user` fixes both.
**Name it:** `--same BH-011:BJ-004`. **Agreement.** Nothing is recorded; BH-011 stands.

### Example 2: Holtz-only

**Holtz finding:**
```markdown
### BH-015: Race condition in session token refresh
**Severity:** CRITICAL
**Category:** bug/state
**Location:** `app/auth/tokens.py:112`
**Problem:** Concurrent requests can trigger simultaneous token refreshes. The second
refresh invalidates the first's new token, causing an authenticated user to be logged
out.
```

**Justine finding:** none at this place. **Holtz-only.** Nothing is recorded; BH-015 stands.

### Example 3: Justine-only

**Justine finding:**
```markdown
### BJ-019: README install instructions reference removed dependency
**Severity:** LOW
**Category:** doc/drift
**Location:** `README.md:34`
**Problem:** The install instructions include `pip install redis` but redis was removed
as a dependency in requirements.txt three months ago.
```

**Holtz finding:** none at this place. **Justine-only.** The script records BJ-019 under that id.

### Example 4: Severity disagreement

**Holtz finding:**
```markdown
### BH-022: Unchecked return value from database write
**Severity:** HIGH
**Category:** bug/error-handling
**Location:** `app/models/order.py:88` (function `save_order`)
**Problem:** The `save_order` function calls `db.execute(insert_query)` without checking
the return value. If the insert fails silently, the order is reported as saved but is
not persisted.
```

**Justine finding:**
```markdown
### BJ-008: No test covers a failed order insert
**Severity:** CRITICAL
**Category:** test/missing
**Location:** `tests/test_order.py:12-40`; guarded code `app/models/order.py:88-91`
**Problem:** Every test stubs `db.execute` to succeed. Making it return a failure leaves
the suite green and `save_order` reports success.
```

**Same place:** both name `app/models/order.py`, and 88 is inside 88-91.
**Same bug:** BH-022 is the defect and BJ-008 the missing test that lets it through. The categories differ, and that does not matter.
**Name it:** `--same BH-022:BJ-008`. **Severity disagreement.** The script re-files BH-022 at CRITICAL.

### Example 5: Contradictory

**Holtz finding:**
```markdown
### BH-009: Default timeout of 0 disables request timeouts
**Severity:** HIGH
**Category:** bug/logic
**Location:** `app/client/http.py:23`
**Problem:** The HTTP client sets `timeout=0` as the default. In the `requests` library,
timeout=0 means "no timeout," allowing requests to hang indefinitely.
```

**Justine finding:**
```markdown
(In BJ-015's Evidence:)
"Verified: `app/client/http.py:23` sets `timeout=0`. Confirmed this is intentional —
the project uses `httpx`, not `requests`. This is correct behavior."
```

Holtz says `timeout=0` is a bug. Justine explicitly verified it as correct. **Contradictory.** The script prints BJ-015 as a candidate. Both findings stay as recorded and OPEN. Write it in the report:

```markdown
- **BH-009:** Holtz says timeout=0 disables timeouts (requests semantics). Justine says
  timeout=0 is correct (httpx semantics).
```

### Example 6: Two bugs at the same place

**Holtz finding:**
```markdown
### BH-031: Progress widget crashes when the total is unknown
**Severity:** HIGH
**Category:** bug/logic
**Location:** `app/ui/progress.py:28-44`
**Problem:** `render` calls `int(task.total)`. For an iterator with no length the total
is None and the constructor raises TypeError.
```

**Justine finding:**
```markdown
### BJ-022: Progress widget ignores a numeric scale
**Severity:** HIGH
**Category:** bug/logic
**Location:** `app/ui/progress.py:32`
**Problem:** `scale` may be a number that multiplies the count. `render` treats any
truthy value as a flag and never multiplies, so the count shown is wrong.
```

**Same place:** line 32 is inside 28-44, in the same function and category.
**Not the same bug:** handling a None total does not make `scale` multiply. Leave the pair unnamed. BH-031 is **Holtz-only** and BJ-022 is **Justine-only**; both are worked.

### Example 7: One finding inside a broader one

**Holtz finding:**
```markdown
### BH-040: Update and close output is unguarded
**Severity:** MEDIUM
**Category:** test/shallow
**Location:** `tests/test_bar.py:441-576,887-948`
**Problem:** Three breaks leave the suite green: (a) `update()` no longer returns True,
(b) a negative `update()` does not lower the last count, (c) `close()` skips the final
newline.
```

**Justine findings:**
```markdown
### BJ-031: A negative update is never checked
**Location:** `tests/test_bar.py:887`
**Problem:** Removing the line that lowers the last count leaves `test_update` green.

### BJ-032: The delay option is never checked
**Location:** `tests/test_bar.py:441`
**Problem:** Making `update()` ignore `delay` leaves the suite green.
```

**BH-040 and BJ-031:** BJ-031 is item (b). Fixing BH-040 as written fixes it. **Same bug.**
**BH-040 and BJ-032:** BH-040 does not list `delay`. **Not the same bug.** Leave it unnamed.

### Example 8: Reachability disagreement

**Holtz finding:**
```markdown
### BH-052: Export leaves a half-written file when the disk fills
**Severity:** MEDIUM
**Reachability:** fault_injected
**Category:** bug/error-handling
**Location:** `app/export.py:61`
**Problem:** `write_csv` writes straight to the final path. Making `write` raise leaves a
truncated file that the next import reads as complete.
```

**Justine finding:**
```markdown
### BJ-040: Cancelling an export leaves a truncated file
**Severity:** MEDIUM
**Reachability:** user_reachable
**Category:** bug/state
**Location:** `app/export.py:58-66`
**Problem:** Pressing Cancel during an export stops `write_csv` part way. The partial CSV
stays at the final path.
```

**Same place:** 61 is inside 58-66.
**Same bug:** writing to a temporary file and renaming it fixes both.
**Name it:** `--same BH-052:BJ-040`. **Reachability disagreement.** The script re-files BH-052 as `user_reachable`. Had BH-052 been `theoretical` and already deferred, the script would record BJ-040 under that id and leave BH-052 deferred.
