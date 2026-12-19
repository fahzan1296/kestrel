//! UCI protocol parsing utilities.

#[allow(dead_code)]
/// Parse a UCI move string into from/to squares and promotion flag.
/// This is a helper for tests; the core provides uci_to_move.
pub fn parse_uci_move(move_str: &str) -> Option<(u8, u8, Option<char>)> {
    let bytes = move_str.as_bytes();
    if bytes.len() < 4 || bytes.len() > 5 {
        return None;
    }

    let from_file = bytes[0];
    let from_rank = bytes[1];
    let to_file = bytes[2];
    let to_rank = bytes[3];

    if !(b'a'..=b'h').contains(&from_file)
        || !(b'1'..=b'8').contains(&from_rank)
        || !(b'a'..=b'h').contains(&to_file)
        || !(b'1'..=b'8').contains(&to_rank)
    {
        return None;
    }

    let from_sq = (from_file - b'a') + (from_rank - b'1') * 8;
    let to_sq = (to_file - b'a') + (to_rank - b'1') * 8;

    let promo = if bytes.len() == 5 {
        match bytes[4] {
            b'q' | b'r' | b'b' | b'n' => Some(bytes[4] as char),
            _ => return None,
        }
    } else {
        None
    };

    Some((from_sq, to_sq, promo))
}

#[allow(dead_code)]
/// Format a move as UCI string.
pub fn format_uci_move(from: u8, to: u8, promo: Option<char>) -> String {
    let from_file = (from % 8) + b'a';
    let from_rank = (from / 8) + b'1';
    let to_file = (to % 8) + b'a';
    let to_rank = (to / 8) + b'1';

    let mut result = String::with_capacity(5);
    result.push(from_file as char);
    result.push(from_rank as char);
    result.push(to_file as char);
    result.push(to_rank as char);
    if let Some(p) = promo {
        result.push(p);
    }
    result
}

/// UCI command types for parsing.
#[derive(Debug, PartialEq)]
pub enum UciCommand {
    Uci,
    IsReady,
    UciNewGame,
    Position { fen: Option<String>, moves: Vec<String> },
    Go { depth: Option<u32>, movetime: Option<u64>, wtime: Option<u64>, btime: Option<u64>, infinite: bool, nodes: Option<u64> },
    Stop,
    Quit,
    SetOption { name: String, value: String },
    Unknown(String),
}

/// Parse a UCI command line into a structured command.
pub fn parse_command(line: &str) -> UciCommand {
    let line = line.trim();
    if line.is_empty() {
        return UciCommand::Unknown(line.to_string());
    }

    let tokens: Vec<&str> = line.split_whitespace().collect();
    if tokens.is_empty() {
        return UciCommand::Unknown(line.to_string());
    }

    match tokens[0] {
        "uci" => UciCommand::Uci,
        "isready" => UciCommand::IsReady,
        "ucinewgame" => UciCommand::UciNewGame,
        "position" => parse_position(&tokens[1..]),
        "go" => parse_go(&tokens[1..]),
        "stop" => UciCommand::Stop,
        "quit" => UciCommand::Quit,
        "setoption" => parse_setoption(&tokens[1..]),
        _ => UciCommand::Unknown(line.to_string()),
    }
}

fn parse_position(tokens: &[&str]) -> UciCommand {
    let mut i = 0;
    let mut fen = None;
    let mut moves = Vec::new();

    if i >= tokens.len() {
        return UciCommand::Unknown("position".to_string());
    }

    if tokens[i] == "startpos" {
        i += 1;
    } else if tokens[i] == "fen" {
        i += 1;
        let mut fen_parts = Vec::new();
        while i < tokens.len() && tokens[i] != "moves" {
            fen_parts.push(tokens[i]);
            i += 1;
        }
        fen = Some(fen_parts.join(" "));
    }

    if i < tokens.len() && tokens[i] == "moves" {
        i += 1;
        while i < tokens.len() {
            moves.push(tokens[i].to_string());
            i += 1;
        }
    }

    UciCommand::Position { fen, moves }
}

fn parse_go(tokens: &[&str]) -> UciCommand {
    let mut depth = None;
    let mut movetime = None;
    let mut wtime = None;
    let mut btime = None;
    let mut infinite = false;
    let mut nodes = None;

    let mut i = 0;
    while i < tokens.len() {
        match tokens[i] {
            "depth" => {
                i += 1;
                if i < tokens.len() {
                    depth = tokens[i].parse().ok();
                }
            }
            "movetime" => {
                i += 1;
                if i < tokens.len() {
                    movetime = tokens[i].parse().ok();
                }
            }
            "wtime" => {
                i += 1;
                if i < tokens.len() {
                    wtime = tokens[i].parse().ok();
                }
            }
            "btime" => {
                i += 1;
                if i < tokens.len() {
                    btime = tokens[i].parse().ok();
                }
            }
            "infinite" => {
                infinite = true;
            }
            "nodes" => {
                i += 1;
                if i < tokens.len() {
                    nodes = tokens[i].parse().ok();
                }
            }
            _ => {}
        }
        i += 1;
    }

    UciCommand::Go {
        depth,
        movetime,
        wtime,
        btime,
        infinite,
        nodes,
    }
}

fn parse_setoption(tokens: &[&str]) -> UciCommand {
    let mut name = String::new();
    let mut value = String::new();
    let mut i = 0;

    while i < tokens.len() {
        match tokens[i] {
            "name" => {
                i += 1;
                if i < tokens.len() {
                    name = tokens[i].to_string();
                }
            }
            "value" => {
                i += 1;
                if i < tokens.len() {
                    value = tokens[i].to_string();
                }
            }
            _ => {}
        }
        i += 1;
    }

    UciCommand::SetOption { name, value }
}
