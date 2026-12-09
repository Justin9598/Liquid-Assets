# Plan 23: Security hardening

Status: **Approved by the owner (2026-12-08): "Approve as written".** The plan came from a security review that found nothing serious and four low-risk items; the owner then said "Yes, write the plan". Don't push without the owner's word.

## Background

The 2026-12-08 review checked:
- escaping, and a live attempt to inject code through the address bar and the search box;
- photo metadata;
- private fields in the published data;
- secrets anywhere in git history;
- outside links and outside code.

All of those passed. This plan covers only the four small items the review found. It changes no design, content or data.

## 1. Maker website links are checked at build time

Today the build checks the scheme of event, shop and map links (`news.py`, `places.py`) and of maker Sources (W24), but not maker **Website** (`producers.py`).

- Add an error, **E16**, to the build. It applies to any approved maker whose Website isn't a full `http://` or `https://` address with a host. The build stops, as it does for other errors.
- Use the same check for every published link the page script turns into an `href` from data. Today that means maker Website and Sources, news and horizon links, and shop and place links. Put the check in one shared helper in `common.py`, and have `news.py` and `places.py` use it too.
- The page script adds a second guard. Before writing an outside `href` from data, `util.js` gets a `safeUrl()` that allows only `http:` and `https:`. Anything else is left out, so the link is not shown. `producer.js`, `news.js`, `places.js` and `shop.js` use it.
- **Tests:** a unit test for E16 with `javascript:alert(1)`, `data:text/html,x`, `ftp://x` and a bare `example.com`, plus a test that `safeUrl()` drops each of them.

## 2. Maker websites on plain http

About 10 approved makers have a Website starting `http://`. Examples are aramasa.jp, azumatsuru.com, densyu.co.jp, ei-sake.jp, isibo.co.kr, kubun.jp, kurouzaemon.com, matsuzakisyuzo.com, miyakanbai.com, obusewinery.com and takachiyo.co.jp.

- This item is for the **researcher**, not the shipper, because Website lives in the ledger's Producers sheet.
- For each maker, try the same address with `https://`. Count it as working only if it loads the same official site with a valid certificate and no warning.
- Write the results to `Research/pending/` as a proposal. It lists each maker, its current address, the https address that was tried and whether it works.
- On the owner's approval, the researcher changes only the rows that work. It backs up the ledger first and checks it cell by cell afterwards, as usual. The sites that don't support https stay on `http://`. That's allowed, and there is no warning for it.

## 3. A Content-Security-Policy in the page

GitHub Pages can't send headers, so the policy goes in a `<meta http-equiv="Content-Security-Policy">` tag in `docs/index.html` and `docs/404.html`. It is a second layer behind the escaping, not a replacement for it.

Starting point. **The shipper measures the real needs in the browser and adjusts.** Don't guess.

```
default-src 'self';
script-src 'self' 'sha256-<hash of the import map>';
style-src 'self' 'unsafe-inline';
img-src 'self' data: blob:;
font-src 'self';
connect-src 'self' https://tiles.openfreemap.org;
worker-src 'self' blob:;
child-src blob:;
object-src 'none';
base-uri 'self';
form-action 'none';
```

Why each part is there:
- **script-src:** the import map in `index.html` is an inline script, so it is allowed by its hash. The build writes the import map, so the build must also compute the hash and write it into the tag each time. Add a check that fails if the two don't match. `404.html` has its own small inline script: give it its own hash in its own tag, or move it to a file.
- **style-src 'unsafe-inline':** many components write `style="…"` attributes, such as map pins, rays, specs and shelves, so inline styles have to be allowed. This is low risk, because scripts stay locked down. Don't rewrite the components to remove it.
- **connect-src and worker-src:** cover the OpenFreeMap tiles and fonts and the MapLibre worker. Confirm with the browser whether the worker loads from `maplibre-gl-worker.mjs` (`'self'`) or from a `blob:` address. If it doesn't need `blob:`, remove `blob:`.
- `frame-ancestors` doesn't work in a meta tag, so leave it out.

**Checks:**
- a new smoke check loads every page type in light and dark and fails on any CSP violation in the console;
- that includes the map pages, with both the live map and the fallback map, and the quiz;
- the full smoke_brutal and pytest suites still pass.

## 4. Protecting the `main` branch on GitHub

This is a GitHub setting, not code. The shipper doesn't do it.

- Turn on branch protection for `main`. It should block force-pushes and stop the branch being deleted.
- Don't require pull requests or status checks. Pushes go straight to `main` today, and that stays the same.
- **Who does it:** the owner, either in GitHub under Settings → Branches, or by telling the main session to apply it with `gh api`. It's an account setting, so it needs the owner's explicit word at the time.
- The owner also checks that two-factor sign-in is turned on for the GitHub account. Claude can't check this.

A later history rewrite would need the protection turned off for a moment. That still needs the owner's explicit approval, as before.

## Out of scope

- The Tab still publishes visit dates and venues. This is the owner's choice.
- Map tiles still come from OpenFreeMap. That service sees visitors' IP addresses.
- The old tasting notes stay in git history. The owner said "12 leave it".

## Order and commits

1. **Shipper:** items 1 and 3, as two commits:
   - "Plan 23: link checks (E16, safeUrl)"
   - "Plan 23: Content-Security-Policy"
   
   Report the check results and any CSP rule that had to be added.
2. **Researcher:** item 2. It writes the proposal, then waits for the owner.
3. **Owner, or the main session on the owner's word:** item 4.

No push without the owner's word.
