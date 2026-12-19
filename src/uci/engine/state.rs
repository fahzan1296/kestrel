//! UCI engine state: heap-allocated K3SG/KNN models and search worker control.

use kestrel_core::core::model::k3sg::{K3sgModel, load_into as load_k3sg_into};
use kestrel_core::core::model::knn::{KnnModel, load_into as load_knn_into};
use kestrel_core::core::position::board::position::Position;
use kestrel_core::core::search::table::Table;
use std::alloc::{Layout, alloc_zeroed, handle_alloc_error};
use std::sync::atomic::{AtomicBool, AtomicU64, Ordering};
use std::sync::{Arc, Mutex};
use std::thread::JoinHandle;
use std::time::{SystemTime, UNIX_EPOCH};

pub static STOP_REQUESTED: AtomicBool = AtomicBool::new(false);
pub static DEADLINE_MS: AtomicU64 = AtomicU64::new(u64::MAX);

pub fn now_ms() -> u64 {
    SystemTime::now()
        .duration_since(UNIX_EPOCH)
        .unwrap_or_default()
        .as_millis() as u64
}

pub fn search_stopped() -> bool {
    STOP_REQUESTED.load(Ordering::Relaxed)
        || now_ms() >= DEADLINE_MS.load(Ordering::Relaxed)
}

fn alloc_box_zeroed<T>() -> Box<T> {
    let layout = Layout::new::<T>();
    // SAFETY: K3sgModel and KnnModel are plain-old-data structs of integers/bools
    // where all-zero bytes represent a valid unloaded model (loaded = false).
    unsafe {
        let ptr = alloc_zeroed(layout) as *mut T;
        if ptr.is_null() {
            handle_alloc_error(layout);
        }
        Box::from_raw(ptr)
    }
}

pub struct ModelStore {
    pub k3sg: Box<K3sgModel>,
    pub knn: Box<KnnModel>,
}

impl ModelStore {
    pub fn new() -> Self {
        Self {
            k3sg: alloc_box_zeroed::<K3sgModel>(),
            knn: alloc_box_zeroed::<KnnModel>(),
        }
    }

    /// Auto-detect and load either `K3SG` v2 or legacy `KNN1` weights.
    pub fn load_bytes(&mut self, data: &[u8]) -> bool {
        if data.len() >= 4 && &data[0..4] == b"K3SG" {
            return load_k3sg_into(data, &mut self.k3sg);
        }
        if load_knn_into(data, &mut self.knn) {
            self.k3sg.loaded = false;
            return true;
        }
        false
    }
}

pub struct Engine {
    pub pos: Arc<Mutex<Position>>,
    pub table: Arc<Mutex<Table>>,
    pub models: Arc<Mutex<ModelStore>>,
    pub search_handle: Mutex<Option<JoinHandle<()>>>,
}

impl Engine {
    pub fn new() -> Self {
        Engine {
            pos: Arc::new(Mutex::new(Position::new())),
            table: Arc::new(Mutex::new(Table::new())),
            models: Arc::new(Mutex::new(ModelStore::new())),
            search_handle: Mutex::new(None),
        }
    }

    pub fn load_model(&self, data: &[u8]) -> bool {
        let mut guard = self.models.lock().unwrap_or_else(|e| e.into_inner());
        guard.load_bytes(data)
    }

    pub fn stop_and_join(&self) {
        STOP_REQUESTED.store(true, Ordering::Relaxed);
        let mut guard = self.search_handle.lock().unwrap_or_else(|e| e.into_inner());
        if let Some(handle) = guard.take() {
            let _ = handle.join();
        }
        STOP_REQUESTED.store(false, Ordering::Relaxed);
        DEADLINE_MS.store(u64::MAX, Ordering::Relaxed);
    }
}
