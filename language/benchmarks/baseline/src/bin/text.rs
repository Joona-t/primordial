// SPDX-License-Identifier: AGPL-3.0-or-later
//! Unicode text indexing / token counts, exactly like `workloads/text.prm`:
//! tokens are maximal runs between the six ASCII separators (space, tab, LF,
//! CR, VT, FF) with empty tokens dropped; scalar length counts Unicode scalar
//! values; a record matches when one token equals the query exactly. Every
//! counter update is a checked I64 addition (`acc.tokens + count` in the
//! workload is checked), not a wrapping `+=`.
#[path = "../common.rs"]
mod common;
use serde_json::json;

fn separator(c: char) -> bool {
    matches!(c, ' ' | '\t' | '\n' | '\r' | '\u{0b}' | '\u{0c}')
}

fn main() {
    let options = common::options();
    let input = common::read_input(&options);
    let timing = common::timing_start(&options);
    let ids = common::text_list(&input, "ids");
    let texts = common::text_list(&input, "texts");
    let query = common::text(&input, "query");
    if ids.len() != texts.len() {
        common::error("E_BOUNDS", "ids and texts must have equal length");
    }
    let (mut records, mut tokens, mut scalars, mut matches, mut longest) = (0i64, 0i64, 0i64, 0i64, 0i64);
    let mut first_match = String::new();
    for (id, text) in ids.iter().zip(texts.iter()) {
        let words: Vec<&str> = text.split(separator).filter(|t| !t.is_empty()).collect();
        let count = common::count(words.len());
        let matched = words.iter().any(|w| *w == query);
        records = common::checked_add(records, 1);
        tokens = common::checked_add(tokens, count);
        scalars = common::checked_add(scalars, common::count(text.chars().count()));
        if matched {
            matches = common::checked_add(matches, 1);
            if first_match.is_empty() {
                first_match = id.clone();
            }
        }
        if count > longest {
            longest = count;
        }
    }
    let result = json!({
        "records": records, "tokens": tokens, "scalars": scalars,
        "matches": matches, "first_match": first_match, "longest": longest
    });
    common::timing_report(timing);
    common::complete(result)
}
