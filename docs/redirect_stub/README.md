# Redirect stub for the old Pages path

Not deployed from this repo. After the repo rename, the owner copies `courtconnect-ca/` (both files) to the root of the user-site repo `abov/abov.github.io`, so `https://abov.github.io/courtconnect-ca/` forwards to `https://abov.github.io/racketconnect/`.
`index.html` forwards the root; `404.html` forwards any deeper old path (keeps path, query and #hash). Keep it forever. Rename steps: ADR 0052 (`docs/decisions/0052-rename-to-racketconnect.md`).
Note: GitHub serves `404.html` only from the site root, so for deep paths the user-site repo also needs a root `404.html` with the same script (use `courtconnect-ca/404.html`; it already matches only the old prefix).
