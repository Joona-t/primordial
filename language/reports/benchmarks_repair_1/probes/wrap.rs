fn main() {
    let mut x: i64 = std::hint::black_box(i64::MAX);
    x += std::hint::black_box(1i64);
    println!("{x}");
}
