// SPDX-License-Identifier: AGPL-3.0-or-later
//! List filter / map / reduce: keep `v % 3 != 0`, map to `2v - 1` with checked
//! arithmetic, materialize the mapped list, then checked left-to-right sum and
//! count, exactly like `workloads/lists.prm`.
#[path = "../common.rs"]
mod common;
use serde_json::json;

fn main() {
    let options = common::options();
    let input = common::read_input(&options);
    let timing = common::timing_start(&options);
    let values = common::i64_list(&input, "values");
    let mut mapped: Vec<i64> = Vec::new();
    for value in &values {
        if value % 3 != 0 {
            let doubled = match value.checked_mul(2) {
                Some(d) => d,
                None => common::error("E_OVERFLOW", "Checked I64 arithmetic overflow"),
            };
            match doubled.checked_sub(1) {
                Some(m) => mapped.push(m),
                None => common::error("E_OVERFLOW", "Checked I64 arithmetic overflow"),
            }
        }
    }
    let mut total: i64 = 0;
    for value in &mapped {
        total = match total.checked_add(*value) {
            Some(next) => next,
            None => common::error("E_OVERFLOW", "Checked I64 arithmetic overflow"),
        };
    }
    let result = json!({"kept": common::count(mapped.len()), "total": total});
    common::timing_report(timing);
    common::complete(result)
}
