//! Uji minimal krat pencarian MK1: scaffold `no_std` + wilayah scratch
//! pencarian berbasis `alloc` (dibuat sekali, bukan per simpul).

#[test]
fn wilayah_scratch_satukali() {
    // Buffer per-masing (mis. stack eksplisit + history) dialokasikan sekali.
    let wilayah: alloc::vec::Vec<i32> = alloc::vec::Vec::with_capacity(1024);
    assert_eq!(wilayah.capacity(), 1024);
}
