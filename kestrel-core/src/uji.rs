//! Uji minimal krat MK1: membuktikan scaffold `no_std` + `alloc` benar-benar
//! terbentuk (krate terkompilasi, `alloc` dapat dipakai, harness uji jalan).

#[test]
fn alloc_tersedia() {
    let v: alloc::vec::Vec<u32> = alloc::vec![1, 2, 3];
    assert_eq!(v.len(), 3);
}

#[test]
fn konstanta_papan_masuk_akal() {
    // Placeholder rencana 8x8 mailbox copy-make: 64 petak.
    assert_eq!(8 * 8, 64);
}
