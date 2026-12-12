//! Uji minimal krat jaringan MK1: scaffold `no_std` + akses `alloc` untuk
//! buffer akumulator/bobot ukuran tetap.

#[test]
fn alloc_tersedia() {
    // Akumulator direncanakan memakai `alloc::vec::Vec` ukuran tetap
    // (dibuat sekali, dipakai berkali-kali).
    let akumulator: alloc::vec::Vec<i16> = alloc::vec![0i16; 32];
    assert_eq!(akumulator.len(), 32);
}
