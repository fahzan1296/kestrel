//! KMRCDS01 binary dataset format: reader, iteration, and file hashing.

use super::write::{MAGIC, RECORD_SIZE, Record};
use crate::sha256::{hash, to_hex};
use std::fs::File;
use std::io::{Read, Seek};
use std::path::Path;

pub struct DatasetReader {
    file: File,
    record_count: u64,
    current_index: u64,
}

impl DatasetReader {
    pub fn open<P: AsRef<Path>>(path: P) -> std::io::Result<Self> {
        let mut file = File::open(path)?;
        let mut magic = [0u8; 8];
        file.read_exact(&mut magic)?;
        if &magic != MAGIC {
            return Err(std::io::Error::new(
                std::io::ErrorKind::InvalidData,
                "Invalid magic bytes",
            ));
        }
        let mut version_bytes = [0u8; 4];
        file.read_exact(&mut version_bytes)?;
        let _version = u32::from_le_bytes(version_bytes);
        let mut _padding = [0u8; 20];
        file.read_exact(&mut _padding)?;

        let metadata = file.metadata()?;
        let file_size = metadata.len();
        let record_count = (file_size - super::write::HEADER_SIZE as u64) / RECORD_SIZE as u64;

        Ok(Self {
            file,
            record_count,
            current_index: 0,
        })
    }

    pub fn record_count(&self) -> u64 {
        self.record_count
    }

    pub fn read_record(&mut self, index: u64) -> std::io::Result<Record> {
        if index >= self.record_count {
            return Err(std::io::Error::new(
                std::io::ErrorKind::InvalidInput,
                "Record index out of bounds",
            ));
        }
        let offset = super::write::HEADER_SIZE as u64 + index * RECORD_SIZE as u64;
        self.file.seek(std::io::SeekFrom::Start(offset))?;
        let mut record = Record::new();
        let bytes = unsafe {
            std::slice::from_raw_parts_mut(&mut record as *mut Record as *mut u8, RECORD_SIZE)
        };
        self.file.read_exact(bytes)?;
        Ok(record)
    }
}

impl Iterator for DatasetReader {
    type Item = Record;

    fn next(&mut self) -> Option<Self::Item> {
        if self.current_index >= self.record_count {
            return None;
        }
        let record = self.read_record(self.current_index).ok()?;
        self.current_index += 1;
        Some(record)
    }
}

pub fn compute_sha256<P: AsRef<Path>>(path: P) -> std::io::Result<String> {
    let data = std::fs::read(path)?;
    Ok(to_hex(&hash(&data)))
}

#[cfg(test)]
mod tests {
    use super::super::write::{DatasetWriter, Record};
    use super::DatasetReader;
    use std::fs;
    use std::path::PathBuf;

    fn temp_path() -> PathBuf {
        let mut path = std::env::temp_dir();
        path.push(format!("kestrel_test_{}.bin", rand_u64()));
        path
    }

    fn rand_u64() -> u64 {
        use std::sync::atomic::{AtomicU64, Ordering};
        static COUNTER: AtomicU64 = AtomicU64::new(0x9e3779b97f4a7c15);
        let val = COUNTER.fetch_add(1, Ordering::Relaxed);
        val ^ (val >> 12)
    }

    #[test]
    fn test_dataset_roundtrip() {
        let path = temp_path();
        {
            let mut writer = DatasetWriter::new(&path).unwrap();
            let mut record = Record::new();
            record.key = 0x123456789abcdef0;
            let mut fen_bytes = [0u8; 96];
            let src = b"rnbqkbnr/pppppppp/8/8/8/8/PPPPPPPP/RNBQKBNR w KQkq - 0 1";
            fen_bytes[..src.len()].copy_from_slice(src);
            record.fen = fen_bytes;
            record.score_cp = 25;
            record.side_to_move = 0;
            record.game_result = 1;
            record.ply = 10;
            writer.write_record(&record).unwrap();
            writer.finish().unwrap();
        }

        let mut reader = DatasetReader::open(&path).unwrap();
        assert_eq!(reader.record_count(), 1);
        let read_record = reader.read_record(0).unwrap();
        let key = read_record.key;
        let score_cp = read_record.score_cp;
        let side_to_move = read_record.side_to_move;
        let game_result = read_record.game_result;
        let ply = read_record.ply;
        assert_eq!(key, 0x123456789abcdef0);
        assert_eq!(score_cp, 25);
        assert_eq!(side_to_move, 0);
        assert_eq!(game_result, 1);
        assert_eq!(ply, 10);

        let _ = fs::remove_file(&path);
    }
}
