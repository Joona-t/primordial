// SPDX-License-Identifier: AGPL-3.0-or-later
//! Checked integer accumulation: sequential left-to-right fold with
//! `checked_add`; overflow is reported as E_OVERFLOW, exactly like the
//! Primordial workload `workloads/ints.prm`.
#[path = "../common.rs"]
mod common;
use serde_json::json;

fn main() {
    let options = common::options();
    let input = common::read_input(&options);
    let timing = common::timing_start(&options);
    let values = common::i64_list(&input, "values");
    let mut total: i64 = 0;
    for value in &values {
        total = match total.checked_add(*value) {
            Some(next) => next,
            None => common::error("E_OVERFLOW", "Checked I64 arithmetic overflow"),
        };
    }
    let result = json!(total);
    common::timing_report(timing);
    common::complete(result)
}
