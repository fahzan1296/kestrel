use std::collections::BTreeMap;

#[derive(Debug, Clone)]
pub enum Json {
    Null,
    Bool(bool),
    Int(i64),
    Float(f64),
    Str(String),
    Obj(BTreeMap<String, Json>),
}

impl Json {
    pub fn get(&self, key: &str) -> Option<&Json> {
        match self {
            Json::Obj(map) => map.get(key),
            _ => None,
        }
    }
    pub fn as_str(&self) -> Option<&str> {
        match self {
            Json::Str(s) => Some(s),
            _ => None,
        }
    }
    pub fn as_int(&self) -> Option<i64> {
        match self {
            Json::Int(v) => Some(*v),
            Json::Float(v) => Some(*v as i64),
            _ => None,
        }
    }
    pub fn as_bool(&self) -> Option<bool> {
        match self {
            Json::Bool(v) => Some(*v),
            _ => None,
        }
    }
}

pub fn parse(text: &str) -> Option<Json> {
    let bytes: Vec<char> = text.chars().collect();
    let mut p = Parser { b: &bytes, i: 0 };
    p.skip_ws();
    p.value()
}

struct Parser<'a> {
    b: &'a [char],
    i: usize,
}

impl<'a> Parser<'a> {
    fn skip_ws(&mut self) {
        while self.i < self.b.len() && self.b[self.i].is_whitespace() {
            self.i += 1;
        }
    }
    fn peek(&self) -> Option<char> {
        self.b.get(self.i).copied()
    }
    fn eat(&mut self, c: char) -> bool {
        if self.peek() == Some(c) {
            self.i += 1;
            true
        } else {
            false
        }
    }
    fn value(&mut self) -> Option<Json> {
        self.skip_ws();
        match self.peek() {
            Some('{') => self.object(),
            Some('[') => self.array(),
            Some('"') => self.string().map(Json::Str),
            Some('t') => self.word("true").map(|_| Json::Bool(true)),
            Some('f') => self.word("false").map(|_| Json::Bool(false)),
            Some('n') => self.word("null").map(|_| Json::Null),
            Some(c) if c == '-' || c.is_ascii_digit() => self.number(),
            _ => None,
        }
    }
    fn word(&mut self, w: &str) -> Option<()> {
        for c in w.chars() {
            if self.peek() != Some(c) {
                return None;
            }
            self.i += 1;
        }
        Some(())
    }
    fn string(&mut self) -> Option<String> {
        if !self.eat('"') {
            return None;
        }
        let mut out = String::new();
        loop {
            match self.peek() {
                None => return None,
                Some('"') => {
                    self.i += 1;
                    return Some(out);
                }
                Some('\\') => {
                    self.i += 1;
                    match self.peek() {
                        Some('n') => {
                            out.push('\n');
                            self.i += 1;
                        }
                        Some('t') => {
                            out.push('\t');
                            self.i += 1;
                        }
                        Some('r') => {
                            out.push('\r');
                            self.i += 1;
                        }
                        Some('"') => {
                            out.push('"');
                            self.i += 1;
                        }
                        Some('\\') => {
                            out.push('\\');
                            self.i += 1;
                        }
                        Some('u') => {
                            self.i += 1;
                            let code = self.hex4()?;
                            out.push(char::from_u32(code)?);
                        }
                        Some(_) => return None,
                        None => return None,
                    }
                }
                Some(c) => {
                    out.push(c);
                    self.i += 1;
                }
            }
        }
    }
    fn hex4(&mut self) -> Option<u32> {
        let mut v = 0u32;
        for _ in 0..4 {
            let c = self.peek()?;
            let d = c.to_digit(16)?;
            v = v * 16 + d;
            self.i += 1;
        }
        Some(v)
    }
    fn number(&mut self) -> Option<Json> {
        let start = self.i;
        if self.peek() == Some('-') {
            self.i += 1;
        }
        while matches!(self.peek(), Some(c) if c.is_ascii_digit()) {
            self.i += 1;
        }
        let mut is_float = false;
        if self.peek() == Some('.') {
            is_float = true;
            self.i += 1;
            while matches!(self.peek(), Some(c) if c.is_ascii_digit()) {
                self.i += 1;
            }
        }
        if matches!(self.peek(), Some('e') | Some('E')) {
            is_float = true;
            self.i += 1;
            if matches!(self.peek(), Some('+') | Some('-')) {
                self.i += 1;
            }
            while matches!(self.peek(), Some(c) if c.is_ascii_digit()) {
                self.i += 1;
            }
        }
        let text: String = self.b[start..self.i].iter().collect();
        if is_float {
            text.parse::<f64>().ok().map(Json::Float)
        } else {
            text.parse::<i64>().ok().map(Json::Int)
        }
    }
    fn array(&mut self) -> Option<Json> {
        if !self.eat('[') {
            return None;
        }
        loop {
            self.skip_ws();
            if self.eat(']') {
                return Some(Json::Null);
            }
            self.value()?;
            self.skip_ws();
            if !self.eat(',') {
                if !self.eat(']') {
                    return None;
                }
                return Some(Json::Null);
            }
        }
    }
    fn object(&mut self) -> Option<Json> {
        if !self.eat('{') {
            return None;
        }
        let mut map = BTreeMap::new();
        loop {
            self.skip_ws();
            if self.eat('}') {
                return Some(Json::Obj(map));
            }
            let key = self.string()?;
            self.skip_ws();
            if !self.eat(':') {
                return None;
            }
            let v = self.value()?;
            map.insert(key, v);
            self.skip_ws();
            if !self.eat(',') {
                if !self.eat('}') {
                    return None;
                }
                return Some(Json::Obj(map));
            }
        }
    }
}
