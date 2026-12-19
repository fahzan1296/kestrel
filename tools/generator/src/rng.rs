pub struct SplitMix64 {
    state: u64,
}

impl SplitMix64 {
    pub fn new(seed: u64) -> Self {
        Self { state: seed }
    }

    pub fn next(&mut self) -> u64 {
        self.state = self.state.wrapping_add(0x9e3779b97f4a7c15);
        let mut z = self.state;
        z = (z ^ (z >> 30)).wrapping_mul(0xbf58476d1ce4e5b9);
        z = (z ^ (z >> 27)).wrapping_mul(0x94d049bb133111eb);
        z ^ (z >> 31)
    }

    pub fn next_range(&mut self, range: u32) -> u32 {
        if range == 0 {
            return 0;
        }
        let range = range as u64;
        let threshold = u64::MAX - (u64::MAX % range);
        let mut r = self.next();
        while r >= threshold {
            r = self.next();
        }
        (r % range) as u32
    }
}
