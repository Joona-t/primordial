// SPDX-License-Identifier: Apache-2.0
//! Structured local children. Persistent state and authority remain DurableHost's job.
use crate::diagnostic::{fail, Diagnostic, NResult};
use crate::process::{Budget, Cancellation};
use serde_json::Value;
use std::collections::BTreeMap;
use std::thread::{self, JoinHandle};
use std::time::Duration;

pub struct Child {
    handle: Option<JoinHandle<NResult<Value>>>,
    pub cancellation: Cancellation,
    pub consumed: bool,
}
pub struct TaskGroup {
    pub children: BTreeMap<String, Child>,
    pub budget: Budget,
    pub cancellation: Cancellation,
    max_children: usize,
    closed: bool,
}
impl TaskGroup {
    pub fn new(budget: Budget, cancellation: Cancellation, max_children: usize) -> NResult<Self> {
        if !(1..=64).contains(&max_children) {
            return fail("E_BUDGET", "Child concurrency must be 1..64");
        }
        Ok(Self {
            children: BTreeMap::new(),
            budget,
            cancellation,
            max_children,
            closed: false,
        })
    }
    pub fn spawn<F>(&mut self, identifier: String, operation: F) -> NResult<String>
    where
        F: FnOnce(Cancellation) -> NResult<Value> + Send + 'static,
    {
        self.budget.check(&self.cancellation)?;
        if self.closed || self.children.contains_key(&identifier) {
            return fail("E_CHILD", "Duplicate or closed child handle");
        }
        let active = self
            .children
            .values()
            .filter(|c| c.handle.as_ref().is_some_and(|h| !h.is_finished()))
            .count();
        if active >= self.max_children {
            return fail("E_BACKPRESSURE", "Structured child limit reached");
        }
        let cancellation = self.cancellation.child();
        let token = cancellation.clone();
        let handle = thread::Builder::new()
            .name("primordial-child".into())
            .spawn(move || operation(token))
            .map_err(|_| Diagnostic::new("E_CHILD", "Cannot start structured child"))?;
        self.children.insert(
            identifier.clone(),
            Child {
                handle: Some(handle),
                cancellation,
                consumed: false,
            },
        );
        Ok(identifier)
    }
    pub fn contains(&self, id: &str) -> bool {
        self.children.contains_key(id)
    }
    pub fn unconsumed(&self) -> bool {
        self.children.values().any(|c| !c.consumed)
    }
    pub fn is_consumed(&self, id: &str) -> NResult<bool> {
        self.children
            .get(id)
            .map(|c| c.consumed)
            .ok_or_else(|| Diagnostic::new("E_CHILD", "Unknown child handle").into())
    }
    pub fn consume(&mut self, id: &str) -> NResult<()> {
        let child = self
            .children
            .get_mut(id)
            .ok_or_else(|| Diagnostic::new("E_CHILD", "Unknown child handle"))?;
        if child.consumed {
            return fail("E_CHILD_CONSUMED", "Child handle already consumed");
        }
        child.consumed = true;
        Ok(())
    }
    pub fn await_child(&mut self, id: &str) -> NResult<Value> {
        self.consume(id)?;
        loop {
            let child = self.children.get(id).unwrap();
            if child.handle.as_ref().is_none_or(|h| h.is_finished()) {
                break;
            }
            if let Err(error) = self.budget.check(&self.cancellation) {
                child.cancellation.cancel();
                return Err(error);
            }
            thread::sleep(Duration::from_millis(10));
        }
        let child = self.children.get_mut(id).unwrap();
        let handle = child
            .handle
            .take()
            .ok_or_else(|| Diagnostic::new("E_CHILD_CONSUMED", "Child result already taken"))?;
        handle
            .join()
            .map_err(|_| Diagnostic::new("E_CHILD", "Structured child panicked"))?
    }
    pub fn cancel_child(&mut self, id: &str) -> NResult<()> {
        self.consume(id)?;
        let child = self.children.get_mut(id).unwrap();
        child.cancellation.cancel();
        if let Some(handle) = child.handle.take() {
            let _ = handle
                .join()
                .map_err(|_| Diagnostic::new("E_CHILD", "Structured child panicked"))?;
        }
        Ok(())
    }
    pub fn close(&mut self) -> NResult<()> {
        if self.closed {
            return Ok(());
        }
        self.closed = true;
        for child in self.children.values() {
            if child.handle.as_ref().is_some_and(|h| !h.is_finished()) {
                child.cancellation.cancel();
            }
        }
        let mut panic = false;
        for child in self.children.values_mut() {
            if let Some(handle) = child.handle.take() {
                if handle.join().is_err() {
                    panic = true;
                }
            }
        }
        if panic {
            return fail("E_CHILD", "Structured child panicked");
        }
        Ok(())
    }
}
impl Drop for TaskGroup {
    fn drop(&mut self) {
        let _ = self.close();
    }
}
