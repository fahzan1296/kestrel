//! KMRCDS01 binary dataset format: magic, header, record, and writer.

use std::fs::File;
use std::io::{BufWriter, Write};
use std::path::Path;

pub const MAGIC: &[u8; 8] = b"KMRCDS01";
pub const VERSION: u32 = 1;
pub const HEADER_SIZE: usize = 32;
pub const RECORD_SIZE: usize = 112;

#[derive(Debug, Clone, Copy, PartialEq, Eq)]
#[repr(u8)]
pub enum GameResult {
    Unfinished = 0,
    WhiteWin = 1,
    BlackWin = 2,
    Draw = 3,
}

impl GameResult {
    pub fn from_byte(b: u8) -> Self {
        match b {
            1 => GameResult::WhiteWin,
            2 => GameResult::BlackWin,
            3 => GameResult::Draw,
            _ => GameResult::Unfinished,
        }
    }
}

#[derive(Debug, Clone, Copy)]
#[repr(C, packed)]
pub struct Record {
    pub key: u64,
    pub fen: [u8; 96],
    pub score_cp: i32,
    pub side_to_move: u8,
    pub game_result: u8,
    pub ply: u8,
    pub _pad: [u8; 5],
}

impl Default for Record { fn default() -> Self { Self::new() } }

impl Record {
    pub fn new() -> Self {
        Self {
            key: 0,
            fen: [0; 96],
            score_cp: 0,
            side_to_move: 0,
            game_result: 0,
            ply: 0,
            _pad: [0; 5],
        }
    }
}

pub struct DatasetWriter {
    writer: BufWriter<File>,
    record_count: u64,
}

impl DatasetWriter {
    pub fn new<P: AsRef<Path>>(path: P) -> std::io::Result<Self> {
        let file = File::create(path)?;
        let mut writer = BufWriter::new(file);
        writer.write_all(MAGIC)?;
        writer.write_all(&VERSION.to_le_bytes())?;
        writer.write_all(&[0u8; 20])?;
        writer.flush()?;
        Ok(Self {
            writer,
            record_count: 0,
        })
    }

    pub fn write_record(&mut self, record: &Record) -> std::io::Result<()> {
        let bytes = unsafe {
            std::slice::from_raw_parts(record as *const Record as *const u8, RECORD_SIZE)
        };
        self.writer.write_all(bytes)?;
        self.record_count += 1;
        Ok(())
    }

    pub fn finish(mut self) -> std::io::Result<u64> {
        self.writer.flush()?;
        Ok(self.record_count)
    }
}
