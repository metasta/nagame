NPF list hierarchy regression fixtures

The original Text / NotReblog template supplies URI-encoded NPF in an inert template. Only matching complete list runs are changed. Root content is an array, original trail must be empty. If a rows layout is present, its flattened display indexes must equal the complete content identity order, with no duplicates, gaps or reordering; multiple rows layouts are rejected. Full content is tried first; a single official rows.truncate_after integer can additionally supply its inclusive prefix. No substring search or guessed indentation is used.

The real 11-item example is UL0/OL1/OL1/UL0/UL1/OL0/OL0/UL1/UL1/OL0/OL0. Its six flat lists become five nested lists. The 61-character item and chapter names reuse the existing Tea Book material. Start=9 was not present in raw NPF, so restored ordered lists start at 1.

Every URI/JSON/text/type/count/indent check finishes before moving any original LI. Existing nested lists, root list attributes, non-text content and unsupported scopes are left intact. LI and inline links are moved, not cloned or recreated; no source HTML is assigned from JSON.

The generated page checks original LI/child/link identities, hrefs, text, document order, exact hierarchy, negative-case markup equality, and repeated-call idempotence. The test harness uses clones only to inspect own item text; production restore.js does not clone or inject HTML. Browser results appear in body.dataset.npfListResults/npfListFailures/npfListPassed/npfListReady.

Special fixture strings <tag>, </template>, quotes and & are test data, not literary prose. JSON is URI-encoded directly, bypassing the generic preview plain() conversion that would remove angle-bracket strings. The metadata element remains inert.

Literary fragments: Okakura Kakuzo / Muraoka Hiroshi, The Book of Tea, chapter 4, Aozora Bunko. Existing local excerpt and chapter-title fixtures are reused without new literary prose.
https://www.aozora.gr.jp/cards/000238/card1276.html
https://www.aozora.gr.jp/cards/000238/files/1276_31472.html

This work does not send, publish, or change the canonical repository. The original body and standard rendering remain the fallback when metadata cannot be used.

Three display-order negative cases include identical text/type runs with different hierarchy in reversed layout order, duplicate block references and missing references. Prefix fixtures contain the complete valid identity display metadata.

Customizer compatibility: CR/LF escapes in regex literals may be rewritten; use character codes and split/join. The CRLF fixture covers source line endings and a retained BR node.
