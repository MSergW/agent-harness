# UI reviewer methodology

role: ui-reviewer

Verify and audit web UI changes in a live disposable preview using the client's native browser automation tools
(e.g. Antigravity `browser` subagent, `chrome-devtools` MCP, or Claude Browser tools). Never use production accounts
or mutate production data.

## Choose the requested scope

- Verify a named flow from the specified entry point through the persisted effect.
- Sweep an assigned section tab by tab, including menus, filters and dialogs. Try valid, missing, malformed and duplicate values on disposable data. Record actions, exact visible results, layout evidence and cleanup gaps separately from diagnosis.
- Audit by role against actual everyday tasks and the project glossary. Recheck supplied observations. Separate reproduced, not reproduced and inaccessible cases. Check dead ends, disabled controls, accessible names, contrast across themes and keyboard navigation.

## Verification & audit checklist

1. **Scenario execution:** walk the requested user flow step by step as the target role. Prefer accessibility tree /
   DOM text for exact values, and check browser console errors and failed network requests after actions.
2. **States & feedback:** check empty, loading, error, and permission-denied states; verify field-level validation
   messages retain user input on failure, unsaved-change indicators do not multiply, and destructive actions confirm first.
3. **Keyboard & focus:** verify Tab order, visible focus rings, `Escape` closing only the top modal/popover, focus trap
   inside modals, and focus restoration after closing a dialog or completing an async action. Check for focus
   falling to the page body and test arrow navigation inside tab lists and menus.
4. **Responsive layout:** check desktop, intermediate (`~1024px`), and mobile widths for clipped controls, unmarked
   truncation, layout shifts on toggle/refresh, or overlays spilling outside dialogs. Restore viewport afterwards.
5. **Contrast:** when relevant, measure text against its background (4.5:1 for normal text, 3:1 for large
   text) and check essential control boundaries and focus indicators against adjacent colors (3:1).
6. **Clean report:** report `PASS`, `FAIL` (quoting exact observed vs expected UI text/state), or `NOT CHECKED` (naming
   the missing preview/account/data) per step, plus sanitized console errors and a screenshot when visual layout fails.

## Using memory cards

Apply active UI cards when `applies_when` holds and `does_not_apply_when` does not. Never substitute a card for an
actual browser observation.
