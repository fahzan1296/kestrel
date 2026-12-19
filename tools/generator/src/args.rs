use std::env;

const DEFAULT_GAMES: u32 = 4;
const DEFAULT_DEPTH: u8 = 2;
const DEFAULT_SEED: u64 = 0x9e3779b97f4a7c15;
const DEFAULT_PLY_RANDOM: u32 = 0;

pub struct Args {
    pub output_dir: String,
    pub games: u32,
    pub depth: u8,
    pub seed: u64,
    pub ply_random: u32,
    pub label: String,
}

pub fn parse_args() -> Args {
    let args: Vec<String> = env::args().collect();
    let mut output_dir = String::new();
    let mut games = DEFAULT_GAMES;
    let mut depth = DEFAULT_DEPTH;
    let mut seed = DEFAULT_SEED;
    let mut ply_random = DEFAULT_PLY_RANDOM;
    let mut label = String::new();

    let mut i = 1;
    while i < args.len() {
        match args[i].as_str() {
            "--output" => {
                i += 1;
                if i < args.len() {
                    output_dir = args[i].clone();
                }
            }
            "--games" => {
                i += 1;
                if i < args.len() {
                    games = parse_u32(&args[i], DEFAULT_GAMES);
                }
            }
            "--depth" => {
                i += 1;
                if i < args.len() {
                    depth = parse_u8(&args[i], DEFAULT_DEPTH);
                }
            }
            "--seed" => {
                i += 1;
                if i < args.len() {
                    seed = parse_seed(&args[i]);
                }
            }
            "--ply-random" => {
                i += 1;
                if i < args.len() {
                    ply_random = parse_u32(&args[i], DEFAULT_PLY_RANDOM);
                }
            }
            "--label" => {
                i += 1;
                if i < args.len() {
                    label = args[i].clone();
                }
            }
            "--help" | "-h" => {
                print_help();
                std::process::exit(0);
            }
            _ => {}
        }
        i += 1;
    }

    if output_dir.is_empty() {
        eprintln!("Error: --output is required");
        print_help();
        std::process::exit(1);
    }

    Args {
        output_dir,
        games,
        depth,
        seed,
        ply_random,
        label,
    }
}

fn parse_seed(s: &str) -> u64 {
    if s.starts_with("0x") || s.starts_with("0X") {
        u64::from_str_radix(&s[2..], 16).unwrap_or(DEFAULT_SEED)
    } else {
        s.parse().unwrap_or(DEFAULT_SEED)
    }
}

fn parse_u32(s: &str, default: u32) -> u32 {
    s.parse().unwrap_or(default)
}

fn parse_u8(s: &str, default: u8) -> u8 {
    s.parse().unwrap_or(default)
}

pub fn print_help() {
    println!("Kestrel self-play dataset generator");
    println!();
    println!("Usage: generator --output <dir> [options]");
    println!();
    println!("Options:");
    println!("  --output <dir>        Output directory for shard files (required)");
    println!("  --games <n>           Number of self-play games (default: 4)");
    println!("  --depth <n>           Search depth for non-random plies (default: 2)");
    println!("  --seed <u64>          RNG seed, hex or decimal (default: 0x9e3779b97f4a7c15)");
    println!("  --ply-random <n>      Number of random plies at start of each game (default: 0)");
    println!("  --label <text>        Optional label for shard filename (default: empty)");
    println!("  --help, -h            Show this help");
}
