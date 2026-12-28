# SupplyMind AI — Frontend audit

Audit date: 2026-12-28  
Branch: `main`  
Verified commit: `d439916e5ea3eded6686bb0e125ae91f51032639`

## Scope reviewed

The codebase contains two frontend implementations and a separately served intelligence workspace:

- Next.js application: `frontend/app/page.tsx`, `frontend/app/components/AppShell.tsx`, `frontend/app/layout.tsx`, `frontend/app/globals.css`, `frontend/app/locales.ts`, `frontend/next.config.ts`, and package scripts.
- Legacy control tower: `app/static/index.html`, `app/static/style.css`, and `app/static/app.js`.
- Legacy intelligence workspace: `app/static/intelligence.html` and `app/static/intelligence.js`.
- Browser coverage: `tests/browser_smoke.py`; frontend CI: `.github/workflows/ci.yml`.

## Defects corrected

1. **Next.js mobile masthead overflow.** The header's right-side controls retained an intrinsic width larger than the available content area on a 320px viewport. The mobile breakpoint now gives the control group a bounded full-width flex row that can wrap.
2. **Legacy intelligence workspace overflow.** Its responsive grid used a fixed 280px minimum card track, which could exceed the available content width on narrow devices. The track minimum now respects the grid's available width.
3. **Implicit button behavior.** Next.js action buttons now explicitly use `type="button"`; form actions explicitly use `type="submit"`. Legacy HTML forms and intelligence action controls also declare their intended button type.
4. **Mobile CSS duplication.** The appended primary-navigation viewport safeguards were consolidated into one responsive rule.

## Verification added

- Browser smoke tests exercise both control-tower implementations at 320, 360, 390, 430, 768 and 1024 CSS pixels and check document/body horizontal overflow and key shell elements.
- The legacy intelligence workspace is now opened in the browser smoke suite and checked at 320, 360, 390 and 768 CSS pixels.
- The Next.js browser test asserts that rendered buttons declare an explicit type.
- CI runs `npm run build` and `npm run typecheck`.
- CI runs `node --check` on both `app/static/app.js` and `app/static/intelligence.js`.

## Latest automated result

GitHub Actions run [52215835944](https://github.com/gurvekartik6/supplymind-ai-hackathon-26-27/actions/runs/52215835944) completed successfully for the verified commit. All six jobs passed:

- Frontend production build and TypeScript typecheck.
- Browser smoke tests, including both control towers and intelligence workspace responsive checks.
- SQLite and PostgreSQL 16 test/migration suites.
- Windows regression suite and local frontend build.
- Dependency security audit.
- JavaScript syntax checks for both legacy frontend bundles.

The browser run reports 41 contextual pages exercised in the legacy control tower and 40 in Next.js, in addition to registration, sign-in, organization setup, warehouse create/edit, inventory and route-planning flows.

## Remaining UX / accessibility work

A passing Chromium smoke test is not a complete visual or accessibility certification. The following still require dedicated review:

- Cross-browser visual QA in Firefox, Safari/WebKit and mobile Safari/Chrome on real devices.
- WCAG 2.2 AA audit with automated tooling plus keyboard-only and screen-reader review.
- Review of contrast, focus order, focus visibility, error association, table semantics and zoom/reflow at 200–400%.
- Native-speaker review of all 23 supported locales; several static dictionaries remain partial and machine-translated labels are draft text.
- Visual review of every page's dense tables, long values, empty states, loading/error states and permission-restricted states.
- Refactor the large Next.js page module and large legacy script/stylesheets into maintainable page/component/style modules. This is maintainability debt, not a claimed runtime defect.

## Conclusion

The concrete responsive overflow and button-semantics issues found in this pass are fixed, and the automated frontend checks are green on the verified commit. Do not interpret this audit as proof that every visual defect has been eliminated or that the frontend has passed an independent accessibility audit.

## Follow-up assessment: accessibility and localization

### Automated accessibility checks

- Added axe-core browser checks using WCAG 2.0 A/AA, WCAG 2.1 A/AA and WCAG 2.2 AA rule tags.
- The browser suite checks the authenticated overview, warehouse directory and route-planning page in both UI implementations, plus the legacy Intelligence Workspace.
- The first axe run found a serious color-contrast issue in the legacy control tower: default blue link text on its dark header and muted text at a 4.32:1 contrast ratio.
- Corrected the header link styling and darkened the muted text token to meet the normal-text 4.5:1 threshold.
- The follow-up CI run is required to confirm the correction and reveal any further violations. A passing automated scan still does not replace manual keyboard, screen-reader and visual testing.

### Localization coverage assessment

- The locale selector exposes 23 language options.
- The shared core-message dictionary currently contains entries for 19 of those languages; Bodo (`brx`), Kashmiri (`ks`), Meitei (`mni`) and Santali (`sat`) have no dedicated core-message dictionary and fall back to English.
- Business-label dictionaries are uneven: Hindi and Marathi contain around 76 entries each; six additional languages contain around 40 entries each; ten languages contain around 20 entries each. The remainder of the UI can still fall back to English.
- This is not complete 23-language localization. All strings, pluralization, date/number formatting, RTL layouts, domain terminology and accessibility labels still need translation completeness checks and native-speaker review.

### Assessment status

The automated contrast check has already identified and driven a concrete CSS correction. Full WCAG conformance and complete multilingual quality remain open until the follow-up scan and human QA are complete.
