// POST tools, version 0: witness parser, evaluator, checker and store.
// A scaffold. See MILESTONES.md: these are to be rewritten in POST itself.

use num_bigint::BigUint;
use num_traits::{One, ToPrimitive, Zero};
use sha2::{Digest, Sha256};
use std::collections::HashMap;
use std::path::PathBuf;
use std::rc::Rc;
use std::{env, fs, process::exit};

const STEP_CAP: u64 = 50_000_000;

// ---------- values ----------

#[derive(Clone, Debug, PartialEq)]
enum Value {
    Nat(BigUint),
    Pair(Rc<Value>, Rc<Value>),
}

impl Value {
    fn show(&self) -> String {
        match self {
            Value::Nat(n) => n.to_string(),
            Value::Pair(a, b) => format!(", {} {}", a.show(), b.show()),
        }
    }
}

// ---------- terms ----------

#[derive(Debug)]
enum Target {
    Me,
    Hash(String),
}

#[derive(Debug)]
enum Term {
    Lit(BigUint),
    Var(usize),
    Add(Box<Term>, Box<Term>),
    Sub(Box<Term>, Box<Term>),
    Div(Box<Term>, Box<Term>),
    Rem(Box<Term>, Box<Term>),
    Lt(Box<Term>, Box<Term>),
    IsPair(Box<Term>),
    Bits(Box<Term>),
    Mul(Box<Term>, Box<Term>),
    Eq(Box<Term>, Box<Term>),
    If(Box<Term>, Box<Term>, Box<Term>),
    Pair(Box<Term>, Box<Term>),
    Fst(Box<Term>),
    Snd(Box<Term>),
    Rep(Box<Term>, Box<Term>, Box<Term>),
    Call(Target, Box<Term>),
}

struct Parser<'a> {
    toks: Vec<&'a str>,
    pos: usize,
    allow_me: bool,
}

impl<'a> Parser<'a> {
    fn term(&mut self, depth: usize) -> Result<Term, String> {
        let at = self.pos;
        let tok = *self
            .toks
            .get(at)
            .ok_or_else(|| format!("token {}: expression ends early, an argument is missing", at))?;
        self.pos += 1;
        let arg = |p: &mut Self, d: usize| p.term(d).map(Box::new);
        Ok(match tok {
            "+" => Term::Add(arg(self, depth)?, arg(self, depth)?),
            "=" => Term::Eq(arg(self, depth)?, arg(self, depth)?),
            "-" => Term::Sub(arg(self, depth)?, arg(self, depth)?),
            "/" => Term::Div(arg(self, depth)?, arg(self, depth)?),
            "%" => Term::Rem(arg(self, depth)?, arg(self, depth)?),
            "^" => Term::Lt(arg(self, depth)?, arg(self, depth)?),
            "#" => Term::IsPair(arg(self, depth)?),
            "&" => Term::Bits(arg(self, depth)?),
            "." => Term::Mul(arg(self, depth)?, arg(self, depth)?),
            "?" => Term::If(arg(self, depth)?, arg(self, depth)?, arg(self, depth)?),
            "," => Term::Pair(arg(self, depth)?, arg(self, depth)?),
            "<" => Term::Fst(arg(self, depth)?),
            ">" => Term::Snd(arg(self, depth)?),
            "*" => Term::Rep(arg(self, depth)?, arg(self, depth)?, arg(self, depth + 1)?),
            _ if tok.starts_with('$') => {
                let i: usize = tok[1..]
                    .parse()
                    .map_err(|_| format!("token {}: bad reference {}", at, tok))?;
                if i >= depth {
                    return Err(format!("token {}: {} is not bound here, {} value(s) in scope", at, tok, depth));
                }
                Term::Var(i)
            }
            "@." => {
                if !self.allow_me {
                    return Err(format!("token {}: a witness may not call itself", at));
                }
                Term::Call(Target::Me, arg(self, depth)?)
            }
            _ if tok.starts_with('@') => {
                let h = &tok[1..];
                if h.len() != 64 || !h.bytes().all(|b| b.is_ascii_hexdigit()) {
                    return Err(format!("token {}: {} is not a full contract hash", at, tok));
                }
                Term::Call(Target::Hash(h.to_string()), arg(self, depth)?)
            }
            _ if !tok.is_empty() && tok.bytes().all(|b| b.is_ascii_digit()) => {
                if tok.len() > 1 && tok.starts_with('0') {
                    return Err(format!("token {}: number {} has a leading zero", at, tok));
                }
                Term::Lit(tok.parse().unwrap())
            }
            _ => return Err(format!("token {}: unknown token {}", at, tok)),
        })
    }
}

fn parse(text: &str, allow_me: bool) -> Result<Term, String> {
    parse_at(text, allow_me, 1)
}

fn parse_at(text: &str, allow_me: bool, depth: usize) -> Result<Term, String> {
    let toks: Vec<&str> = text.split_whitespace().collect();
    let n = toks.len();
    let mut p = Parser { toks, pos: 0, allow_me };
    let t = p.term(depth)?;
    if p.pos != n {
        return Err(format!("token {}: expression is complete, but {} more token(s) follow", p.pos, n - p.pos));
    }
    Ok(t)
}

fn canon(text: &str) -> String {
    text.split_whitespace().collect::<Vec<_>>().join(" ")
}

fn sha(bytes: &[u8]) -> String {
    Sha256::digest(bytes).iter().map(|b| format!("{:02x}", b)).collect()
}

// ---------- store ----------

#[derive(Clone)]
struct Store {
    root: PathBuf,
}

impl Store {
    fn put(&self, kind: &str, text: &str) -> String {
        let h = sha(text.as_bytes());
        let dir = self.root.join(kind);
        fs::create_dir_all(&dir).expect("cannot create store folder");
        fs::write(dir.join(&h), text).expect("cannot write to store");
        h
    }
    fn binding_path(&self, contract: &str, witness: &str) -> PathBuf {
        self.root.join("bindings").join(contract).join(witness)
    }
    fn bound_witness(&self, contract: &str) -> Option<String> {
        // Of the admitted witnesses for this contract, use the one whose evidence shows the fewest steps.
        let dir = self.root.join("bindings").join(contract);
        let mut names: Vec<(u64, String)> = fs::read_dir(&dir)
            .ok()?
            .filter_map(|e| e.ok().map(|e| e.file_name().to_string_lossy().to_string()))
            .filter_map(|name| {
                // Only admitted witnesses can be called.
                let evidence = fs::read_to_string(dir.join(&name)).unwrap_or_default();
                if !evidence.contains("\ndepth deep\n") {
                    return None;
                }
                let most: u64 = evidence
                    .lines()
                    .filter(|l| l.starts_with("steps "))
                    .filter_map(|l| l.split_whitespace().last()?.parse::<u64>().ok())
                    .sum();
                Some((most, name))
            })
            .collect();
        names.sort();
        let w = &names.first()?.1;
        fs::read_to_string(self.root.join("witnesses").join(w)).ok()
    }
}

// ---------- evaluator ----------

#[derive(Debug)]
enum Fault {
    Type(String),
    Cap,
    Missing(String),
}

impl Fault {
    fn show(&self) -> String {
        match self {
            Fault::Type(m) => format!("fault type: {}", m),
            Fault::Cap => format!("fault step cap of {} reached", STEP_CAP),
            Fault::Missing(h) => format!("fault no witness is bound to @{}", h),
        }
    }
}

struct Machine {
    steps: u64,
    me: Option<Rc<Term>>,
    store: Store,
    cache: HashMap<String, Rc<Term>>,
}

impl Machine {
    fn new(store: &Store, me: Option<Rc<Term>>) -> Machine {
        Machine { steps: 0, me, store: store.clone(), cache: HashMap::new() }
    }

    fn nat(&mut self, t: &Term, env: &mut Vec<Value>, what: &str) -> Result<BigUint, Fault> {
        match self.eval(t, env)? {
            Value::Nat(n) => Ok(n),
            v => Err(Fault::Type(format!("{} needs a number, got {}", what, v.show()))),
        }
    }

    fn pair(&mut self, t: &Term, env: &mut Vec<Value>, what: &str) -> Result<(Rc<Value>, Rc<Value>), Fault> {
        match self.eval(t, env)? {
            Value::Pair(a, b) => Ok((a, b)),
            v => Err(Fault::Type(format!("{} needs a pair, got {}", what, v.show()))),
        }
    }

    fn eval(&mut self, t: &Term, env: &mut Vec<Value>) -> Result<Value, Fault> {
        self.steps += 1;
        if self.steps > STEP_CAP {
            return Err(Fault::Cap);
        }
        Ok(match t {
            Term::Lit(n) => Value::Nat(n.clone()),
            Term::Var(i) => env[env.len() - 1 - i].clone(),
            Term::Add(a, b) => Value::Nat(self.nat(a, env, "+")? + self.nat(b, env, "+")?),
            Term::Sub(a, b) => {
                let (x, y) = (self.nat(a, env, "-")?, self.nat(b, env, "-")?);
                Value::Nat(if x > y { x - y } else { BigUint::zero() })
            }
            Term::Div(a, b) => {
                let (x, y) = (self.nat(a, env, "/")?, self.nat(b, env, "/")?);
                Value::Nat(if y.is_zero() { BigUint::zero() } else { x / y })
            }
            Term::Rem(a, b) => {
                let (x, y) = (self.nat(a, env, "%")?, self.nat(b, env, "%")?);
                Value::Nat(if y.is_zero() { x } else { x % y })
            }
            Term::Lt(a, b) => {
                let (x, y) = (self.nat(a, env, "^")?, self.nat(b, env, "^")?);
                Value::Nat(if x < y { BigUint::one() } else { BigUint::zero() })
            }
            Term::Bits(a) => Value::Nat(BigUint::from(self.nat(a, env, "&")?.bits())),
            Term::Mul(a, b) => Value::Nat(self.nat(a, env, ".")? * self.nat(b, env, ".")?),
            Term::IsPair(a) => {
                let x = self.eval(a, env)?;
                Value::Nat(if matches!(x, Value::Pair(..)) { BigUint::one() } else { BigUint::zero() })
            }
            Term::Eq(a, b) => {
                let (x, y) = (self.eval(a, env)?, self.eval(b, env)?);
                Value::Nat(if x == y { BigUint::one() } else { BigUint::zero() })
            }
            Term::If(c, z, s) => {
                if self.nat(c, env, "?")?.is_zero() {
                    self.eval(z, env)?
                } else {
                    self.eval(s, env)?
                }
            }
            Term::Pair(a, b) => Value::Pair(Rc::new(self.eval(a, env)?), Rc::new(self.eval(b, env)?)),
            Term::Fst(p) => (*self.pair(p, env, "<")?.0).clone(),
            Term::Snd(p) => (*self.pair(p, env, ">")?.1).clone(),
            Term::Rep(count, init, step) => {
                let n = self.nat(count, env, "*")?.to_u64().ok_or(Fault::Cap)?;
                let mut state = self.eval(init, env)?;
                for _ in 0..n {
                    env.push(state);
                    let next = self.eval(step, env);
                    env.pop();
                    state = next?;
                }
                state
            }
            Term::Call(target, arg) => {
                let v = self.eval(arg, env)?;
                let unit = match target {
                    Target::Me => self.me.clone().ok_or_else(|| Fault::Missing(".".into()))?,
                    Target::Hash(h) => self.resolve(h)?,
                };
                self.eval(&unit, &mut vec![v])?
            }
        })
    }

    fn resolve(&mut self, h: &str) -> Result<Rc<Term>, Fault> {
        if let Some(t) = self.cache.get(h) {
            return Ok(t.clone());
        }
        let text = self.store.bound_witness(h).ok_or_else(|| Fault::Missing(h.to_string()))?;
        let t = Rc::new(parse(&text, false).map_err(|_| Fault::Missing(h.to_string()))?);
        self.cache.insert(h.to_string(), t.clone());
        Ok(t)
    }
}

// ---------- contracts ----------

// A claim holds for every input from 0 to `max`. That domain is public and part of the contract.
// Which inputs inside the domain get run is the checker's choice, and is not in the contract.

struct Claim {
    arity: usize,
    grade: String,
    max: u64,
    term: Term,
}

struct StepClaim {
    grade: String,
    max: u64,
    a: u64,
    b: u64,
    input: Option<Term>,
    limit: Option<Term>,
}

struct Contract {
    text: String,
    claims: Vec<Claim>,
    steps: Vec<StepClaim>,
}

fn parse_contract(raw: &str) -> Result<Contract, String> {
    let mut lines = Vec::new();
    let mut claims = Vec::new();
    let mut steps = Vec::new();
    for (ln, line) in raw.lines().enumerate() {
        let toks: Vec<&str> = line.split_whitespace().collect();
        if toks.is_empty() {
            continue;
        }
        let num = |i: usize| -> Result<u64, String> {
            toks.get(i)
                .and_then(|t| t.parse().ok())
                .ok_or_else(|| format!("line {}: field {} must be a number", ln + 1, i))
        };
        match toks[0] {
            "takes" | "gives" | "touches" => {}
            "claim" | "claim2" => {
                let arity = if toks[0] == "claim" { 1 } else { 2 };
                let grade = toks.get(1).ok_or(format!("line {}: claim needs a grade", ln + 1))?.to_string();
                let term = parse_at(&toks[3.min(toks.len())..].join(" "), true, arity)
                    .map_err(|e| format!("line {}: {}", ln + 1, e))?;
                claims.push(Claim { arity, grade, max: num(2)?, term });
            }
            "steps" => {
                let grade = toks.get(1).ok_or(format!("line {}: steps needs a grade", ln + 1))?.to_string();
                let input = if toks.len() > 5 {
                    Some(parse_at(&toks[5..].join(" "), false, 1).map_err(|e| format!("line {}: {}", ln + 1, e))?)
                } else {
                    None
                };
                steps.push(StepClaim { grade, max: num(2)?, a: num(3)?, b: num(4)?, input, limit: None });
            }
            "cost" => {
                let grade = toks.get(1).ok_or(format!("line {}: cost needs a grade", ln + 1))?.to_string();
                let limit = parse_at(&toks[3.min(toks.len())..].join(" "), false, 1).map_err(|e| format!("line {}: {}", ln + 1, e))?;
                steps.push(StepClaim { grade, max: num(2)?, a: 0, b: 0, input: None, limit: Some(limit) });
            }
            other => return Err(format!("line {}: unknown line kind {}", ln + 1, other)),
        }
        lines.push(toks.join(" "));
    }
    Ok(Contract { text: lines.join("\n") + "\n", claims, steps })
}

// ---------- choosing inputs ----------

struct Rng(u64);

impl Rng {
    fn new(seed: &str) -> Rng {
        let d = Sha256::digest(seed.as_bytes());
        let mut x = u64::from_le_bytes(d[..8].try_into().unwrap());
        if x == 0 {
            x = 0x9E3779B97F4A7C15;
        }
        Rng(x)
    }
    fn below(&mut self, n: u64) -> u64 {
        self.0 ^= self.0 << 13;
        self.0 ^= self.0 >> 7;
        self.0 ^= self.0 << 17;
        self.0 % n
    }
}

// Every input when the domain is small enough. Otherwise every small input, then inputs
// drawn across the whole domain. The draw depends on the contract and the witness, so an
// author cannot know it before the witness exists.
fn cases(arity: usize, max: u64, budget: u64, seed: &str) -> (Vec<Vec<u64>>, bool) {
    let side = max.saturating_add(1);
    let total = if arity == 1 { side } else { side.saturating_mul(side) };
    let mut out = Vec::new();
    if total <= budget {
        for x in 0..side {
            if arity == 1 {
                out.push(vec![x]);
            } else {
                for y in 0..side {
                    out.push(vec![x, y]);
                }
            }
        }
        return (out, true);
    }
    let mut rng = Rng::new(seed);
    if arity == 1 {
        for x in 0..budget / 3 {
            out.push(vec![x]);
        }
        while (out.len() as u64) < budget {
            out.push(vec![rng.below(side)]);
        }
    } else {
        let p = ((budget / 3) as f64).sqrt() as u64;
        for x in 0..p {
            for y in 0..p {
                out.push(vec![x, y]);
            }
        }
        while (out.len() as u64) < budget {
            out.push(vec![rng.below(side), rng.below(side)]);
        }
    }
    (out, false)
}

// ---------- checker ----------

fn shown(r: Result<Value, Fault>) -> String {
    match r {
        Ok(v) => v.show(),
        Err(f) => f.show(),
    }
}

fn check(store: &Store, c: &Contract, wit: &Rc<Term>, seed: &str, budget: u64) -> Result<Vec<String>, Vec<String>> {
    let mut ev = Vec::new();
    let run = |t: &Term, inputs: &[u64]| {
        let mut m = Machine::new(store, Some(wit.clone()));
        let mut env: Vec<Value> = inputs.iter().map(|&n| Value::Nat(BigUint::from(n))).collect();
        let r = m.eval(t, &mut env);
        (r, m.steps)
    };
    let how = |all: bool| if all { "all" } else { "sampled" };
    for (i, cl) in c.claims.iter().enumerate() {
        if cl.grade != "measured" {
            return Err(vec![
                "fail".into(),
                format!("claim {}", i),
                format!("reason this checker cannot establish the grade {}", cl.grade),
            ]);
        }
        let (list, all) = cases(cl.arity, cl.max, budget, &format!("{} claim {}", seed, i));
        for case in &list {
            if let (Ok(Value::Nat(v)), _) = run(&cl.term, case) {
                if v.is_one() {
                    continue;
                }
            }
            let input = if cl.arity == 1 {
                format!("input {}", case[0])
            } else {
                format!("input $1={} $0={}", case[0], case[1])
            };
            let mut out = vec!["fail".to_string(), format!("claim {}", i), input];
            match &cl.term {
                Term::Eq(l, r) => {
                    out.push(format!("left {}", shown(run(l, case).0)));
                    out.push(format!("right {}", shown(run(r, case).0)));
                }
                t => out.push(format!("got {}", shown(run(t, case).0))),
            }
            return Err(out);
        }
        ev.push(format!("claim {} measured domain 0..{} cases {} {}", i, cl.max, list.len(), how(all)));
    }
    for (i, sc) in c.steps.iter().enumerate() {
        if sc.grade != "measured" {
            return Err(vec![
                "fail".into(),
                format!("steps {}", i),
                format!("reason this checker cannot establish the grade {}", sc.grade),
            ]);
        }
        let (list, all) = cases(1, sc.max, budget, &format!("{} steps {}", seed, i));
        let mut worst = 0;
        for case in &list {
            let n = case[0];
            let (r, used) = match &sc.input {
                None => run(wit, &[n]),
                Some(t) => {
                    let mut m0 = Machine::new(store, Some(wit.clone()));
                    match m0.eval(t, &mut vec![Value::Nat(BigUint::from(n))]) {
                        Err(f) => (Err(f), 0),
                        Ok(v) => {
                            let mut m = Machine::new(store, Some(wit.clone()));
                            let r = m.eval(wit, &mut vec![v]);
                            (r, m.steps)
                        }
                    }
                }
            };
            let limit = match &sc.limit {
                None => sc.a.saturating_mul(n).saturating_add(sc.b),
                Some(t) => {
                    let mut m0 = Machine::new(store, Some(wit.clone()));
                    match m0.eval(t, &mut vec![Value::Nat(BigUint::from(n))]) {
                        Ok(Value::Nat(v)) => v.to_u64().unwrap_or(u64::MAX),
                        _ => 0,
                    }
                }
            };
            let fail = |why: String| Err(vec!["fail".to_string(), format!("steps {}", i), format!("input {}", n), why]);
            match r {
                Err(f) => return fail(f.show()),
                Ok(_) if used > limit => return fail(format!("used {} limit {}", used, limit)),
                Ok(_) => worst = worst.max(used),
            }
        }
        ev.push(format!(
            "steps {} measured domain 0..{} cases {} {} most {}",
            i, sc.max, list.len(), how(all), worst
        ));
    }
    ev.push("finishes proved by-construction".into());
    ev.push("touches nothing proved by-construction".into());
    Ok(ev)
}

// ---------- command line ----------

const QUICK: u64 = 120;
const DEEP: u64 = 1000;

fn die(msg: &str) -> ! {
    eprintln!("{}", msg);
    exit(2)
}

fn read(path: &str) -> String {
    fs::read_to_string(path).unwrap_or_else(|_| die(&format!("cannot read {}", path)))
}

// `check` is the quick check for the inner loop. `admit` is the deep check that lets other
// units call this witness.
fn check_command(store: &Store, cfile: &str, wfile: &str, deep: bool) {
    let c = parse_contract(&read(cfile)).unwrap_or_else(|e| die(&e));
    let ch = store.put("contracts", &c.text);
    let wtext = canon(&read(wfile));
    let wit = match parse(&wtext, false) {
        Ok(t) => Rc::new(t),
        Err(e) => {
            println!("fail\nform\n{}", e);
            exit(1)
        }
    };
    let wh = store.put("witnesses", &wtext);
    let bpath = store.binding_path(&ch, &wh);
    if let Ok(old) = fs::read_to_string(&bpath) {
        if !deep || old.contains("\ndepth deep\n") {
            print!("pass cached\n{}", old);
            return;
        }
    }
    let depth = if deep { "deep" } else { "quick" };
    match check(store, &c, &wit, &format!("{} {} {}", ch, wh, depth), if deep { DEEP } else { QUICK }) {
        Ok(ev) => {
            let body = format!("contract {}\nwitness {}\ndepth {}\n{}\n", ch, wh, depth, ev.join("\n"));
            fs::create_dir_all(bpath.parent().unwrap()).expect("cannot create binding folder");
            fs::write(&bpath, &body).expect("cannot write binding");
            print!("pass\n{}", body);
        }
        Err(cx) => {
            println!("{}", cx.join("\n"));
            exit(1)
        }
    }
}

fn main() {
    let args: Vec<String> = env::args().skip(1).collect();
    let store = Store { root: PathBuf::from(env::var("POST_STORE").unwrap_or_else(|_| "store".into())) };
    let a: Vec<&str> = args.iter().map(|s| s.as_str()).collect();
    match a.as_slice() {
        ["hash", cfile] => {
            let c = parse_contract(&read(cfile)).unwrap_or_else(|e| die(&e));
            println!("{}", store.put("contracts", &c.text));
        }
        ["run", wfile, n] => {
            let wit = parse(&read(wfile), false).unwrap_or_else(|e| die(&e));
            let input: BigUint = n.parse().unwrap_or_else(|_| die("input must be a number"));
            let mut m = Machine::new(&store, None);
            let r = m.eval(&wit, &mut vec![Value::Nat(input)]);
            println!("value {}\nsteps {}", shown(r), m.steps);
        }
        ["find", cfile] => {
            // The contract is the query: which admitted witnesses already satisfy it?
            let c = parse_contract(&read(cfile)).unwrap_or_else(|e| die(&e));
            let ch = store.put("contracts", &c.text);
            let mut seen = std::collections::BTreeSet::new();
            if let Ok(dirs) = fs::read_dir(store.root.join("bindings")) {
                for d in dirs.flatten() {
                    if let Ok(files) = fs::read_dir(d.path()) {
                        for f in files.flatten() {
                            if fs::read_to_string(f.path()).unwrap_or_default().contains("\ndepth deep\n") {
                                seen.insert(f.file_name().to_string_lossy().to_string());
                            }
                        }
                    }
                }
            }
            let mut found = 0;
            for wh in &seen {
                let Ok(wtext) = fs::read_to_string(store.root.join("witnesses").join(wh)) else { continue };
                let Ok(t) = parse(&wtext, false) else { continue };
                if check(&store, &c, &Rc::new(t), &format!("{} {} quick", ch, wh), QUICK).is_ok() {
                    println!("found {}", wh);
                    found += 1;
                }
            }
            if found == 0 {
                println!("none");
            }
        }
        ["adopt", cfile, wh] => {
            let path = store.root.join("witnesses").join(wh);
            check_command(&store, cfile, &path.to_string_lossy(), true)
        }
        ["check", cfile, wfile] => check_command(&store, cfile, wfile, false),
        ["admit", cfile, wfile] => check_command(&store, cfile, wfile, true),
        _ => die("usage:\n  post check <contract-file> <witness-file>\n  post admit <contract-file> <witness-file>\n  post hash <contract-file>\n  post run <witness-file> <number>\n  post find <contract-file>\n  post adopt <contract-file> <witness-hash>"),
    }
}
