//! Minimal freestanding runtime items.
//!
//! The engine target has no runtime: panics must never unwind into a half
//! updated search state, so they trap instead. No `oom` handler is provided
//! because the core allocates nothing; the `alloc` crate is never linked.
#![allow(non_camel_case_types, non_upper_case_globals, non_snake_case)]

#[panic_handler]
fn on_panic(_info: &core::panic::PanicInfo) -> ! {
    loop {}
}
