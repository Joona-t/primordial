// SPDX-License-Identifier: Apache-2.0
//! Host-owned named scopes. Language values cannot construct authority.
use crate::diagnostic::{fail, Diagnostic, NResult};
use serde_json::Value;
use std::{
    collections::{BTreeMap, BTreeSet},
    ffi::CString,
    fs::File,
    io::Read,
    os::fd::{AsRawFd, FromRawFd, OwnedFd},
    path::{Component, Path, PathBuf},
};

pub const ALL_EFFECTS: [&str; 14] = [
    "store.read",
    "store.write",
    "outbox.write",
    "model.call",
    "file.read",
    "state.read",
    "state.write",
    "task.spawn",
    "task.join",
    "task.cancel",
    "mailbox.send",
    "mailbox.receive",
    "mailbox.read",
    "foreign.call",
];
#[derive(Clone, Debug, Default)]
pub struct Capabilities {
    pub grants: BTreeMap<String, BTreeSet<String>>,
    pub files: BTreeMap<String, String>,
    pub root: Option<PathBuf>,
    pub mailboxes: BTreeMap<String, i64>,
}
impl Capabilities {
    pub fn from_config(value: &Value) -> NResult<Self> {
        let object = value.as_object().ok_or_else(|| {
            Diagnostic::new("E_CONFIG", "Capability configuration must be an object")
        })?;
        if object
            .keys()
            .any(|k| !["grants", "files", "root", "mailboxes"].contains(&k.as_str()))
        {
            return fail("E_CONFIG", "Unknown capability configuration fields");
        }
        let mut result = Self::default();
        if let Some(grants) = object.get("grants") {
            let grants = grants
                .as_object()
                .ok_or_else(|| Diagnostic::new("E_CONFIG", "grants must be a JSON object"))?;
            for (effect, resources) in grants {
                if !ALL_EFFECTS.contains(&effect.as_str()) {
                    return fail("E_GRANT_UNKNOWN", format!("Unknown effect: {effect}"));
                }
                let names = resources.as_array().ok_or_else(|| {
                    Diagnostic::new("E_SCOPE", "Grant scopes must be nonempty names")
                })?;
                let mut scopes = BTreeSet::new();
                for resource in names {
                    let resource =
                        resource.as_str().filter(|s| !s.is_empty()).ok_or_else(|| {
                            Diagnostic::new("E_SCOPE", "Grant scopes must be nonempty names")
                        })?;
                    scopes.insert(resource.to_string());
                }
                result.grants.insert(effect.clone(), scopes);
            }
        }
        if let Some(files) = object.get("files") {
            for (name, path) in files
                .as_object()
                .ok_or_else(|| Diagnostic::new("E_CONFIG", "files must be a JSON object"))?
            {
                result.files.insert(
                    name.clone(),
                    path.as_str()
                        .ok_or_else(|| {
                            Diagnostic::new("E_CONFIG", "File resource path must be text")
                        })?
                        .into(),
                );
            }
        }
        if let Some(root) = object.get("root").filter(|v| !v.is_null()) {
            let path = PathBuf::from(
                root.as_str()
                    .ok_or_else(|| Diagnostic::new("E_CONFIG", "File root must be text"))?,
            );
            let absolute = if path.is_absolute() {
                path
            } else {
                std::env::current_dir()
                    .map_err(|e| Diagnostic::new("E_HOST_IO", e.to_string()))?
                    .join(path)
            };
            result.root = Some(absolute.canonicalize().unwrap_or(absolute));
        }
        if let Some(boxes) = object.get("mailboxes") {
            for (name, capacity) in boxes
                .as_object()
                .ok_or_else(|| Diagnostic::new("E_CONFIG", "mailboxes must be a JSON object"))?
            {
                let capacity = capacity.as_i64().filter(|n| *n > 0).ok_or_else(|| {
                    Diagnostic::new("E_SCOPE", "Mailbox capacities must be positive integers")
                })?;
                if name.is_empty() {
                    return fail("E_SCOPE", "Mailbox capacities must be positive integers");
                }
                result.mailboxes.insert(name.clone(), capacity);
            }
        }
        Ok(result)
    }
    pub fn admit(&self, effect: &str, resource: &str, declared: Option<&[String]>) -> NResult<()> {
        if declared.is_some_and(|names| !names.iter().any(|name| name == effect)) {
            return fail("E_EFFECT", format!("Task did not declare {effect}"));
        }
        if !self
            .grants
            .get(effect)
            .is_some_and(|allowed| allowed.contains(resource) || allowed.contains("*"))
        {
            return fail(
                "E_PERMISSION",
                format!("Host did not grant {effect} on {resource}"),
            );
        }
        Ok(())
    }
    pub fn delegate(&self, grants: &Value) -> NResult<Self> {
        let mut child = Self::from_config(&serde_json::json!({"grants":grants}))?;
        child.files = self.files.clone();
        child.root = self.root.clone();
        child.mailboxes = self.mailboxes.clone();
        for (effect, resources) in &child.grants {
            let parent = self.grants.get(effect);
            if !parent.is_some_and(|set| set.contains("*"))
                && (resources.contains("*")
                    || !parent
                        .map(|set| resources.is_subset(set))
                        .unwrap_or(resources.is_empty()))
            {
                return fail("E_DELEGATION", "Child cannot widen host authority");
            }
        }
        Ok(child)
    }
    pub fn mailbox_capacity(&self, name: &str, effect: &str, declared: &[String]) -> NResult<i64> {
        self.admit(effect, name, Some(declared))?;
        self.mailboxes
            .get(name)
            .copied()
            .ok_or_else(|| Diagnostic::new("E_SCOPE", "Unknown host mailbox").into())
    }
    pub fn read_file(&self, name: &str, declared: &[String], limit: usize) -> NResult<Vec<u8>> {
        self.admit("file.read", name, Some(declared))?;
        let configured = self
            .files
            .get(name)
            .ok_or_else(|| Diagnostic::new("E_SCOPE", "Unknown host file resource"))?;
        let root = self
            .root
            .as_ref()
            .ok_or_else(|| Diagnostic::new("E_SCOPE", "Unknown host file resource"))?;
        let path = Path::new(configured);
        if path.components().any(|c| c == Component::ParentDir) {
            return fail(
                "E_SCOPE",
                "Parent traversal is not an admitted file resource",
            );
        }
        let path = if path.is_absolute() {
            path.to_path_buf()
        } else {
            root.join(path)
        };
        let resolved = path.canonicalize().map_err(file_error)?;
        if !resolved.starts_with(root) || !resolved.is_file() {
            return fail("E_SCOPE", "File resource escapes host root");
        }
        let relative = resolved
            .strip_prefix(root)
            .map_err(|_| Diagnostic::new("E_SCOPE", "File resource escapes host root"))?;
        let components = relative.components().collect::<Vec<_>>();
        if components.is_empty() {
            return fail("E_SCOPE", "File resource escapes host root");
        }
        let mut directory = open_path(
            root,
            libc::O_RDONLY | libc::O_DIRECTORY | libc::O_NOFOLLOW,
            None,
        )?;
        for component in &components[..components.len() - 1] {
            directory = open_path(
                Path::new(component.as_os_str()),
                libc::O_RDONLY | libc::O_DIRECTORY | libc::O_NOFOLLOW,
                Some(directory.as_raw_fd()),
            )?;
        }
        let descriptor = open_path(
            Path::new(components.last().unwrap().as_os_str()),
            libc::O_RDONLY | libc::O_NOFOLLOW,
            Some(directory.as_raw_fd()),
        )?;
        let mut bytes = Vec::new();
        File::from(descriptor)
            .take((limit + 1) as u64)
            .read_to_end(&mut bytes)
            .map_err(file_error)?;
        Ok(bytes)
    }
}
fn file_error(error: std::io::Error) -> Diagnostic {
    Diagnostic::new("E_FILE_READ", error.to_string())
}
fn open_path(path: &Path, flags: i32, parent: Option<i32>) -> NResult<OwnedFd> {
    use std::os::unix::ffi::OsStrExt;
    let name = CString::new(path.as_os_str().as_bytes())
        .map_err(|_| Diagnostic::new("E_FILE_READ", "NUL in path"))?;
    // The only raw descriptor boundary: ownership transfers immediately, every
    // descriptor is closed by OwnedFd even on intermediate failure.
    let fd = unsafe {
        match parent {
            Some(parent) => libc::openat(parent, name.as_ptr(), flags | libc::O_CLOEXEC),
            None => libc::open(name.as_ptr(), flags | libc::O_CLOEXEC),
        }
    };
    if fd < 0 {
        return Err(file_error(std::io::Error::last_os_error()).into());
    }
    Ok(unsafe { OwnedFd::from_raw_fd(fd) })
}
