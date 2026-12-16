# Vendored three.js for the talk deck

`three.min.js`, `three_entry.js` and `THREE_LICENSE` are byte-for-byte copies of `src/ridesim/vendor/` on
branch `feat/alparslan-T5.5-review-fixes` (PR #29): three.js 0.187.0 (npm package `three`, MIT license),
bundled with esbuild from `three_entry.js`. `tools/make_deck.py` inlines the bundle and its license into
`slides/SENG331_RideSharing.html`. When PR #29 is merged, the deck can read `src/ridesim/vendor/` instead
and this folder can go.
