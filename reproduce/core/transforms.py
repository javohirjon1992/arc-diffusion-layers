"""Reference operators and reversible ARK word updates."""
from __future__ import annotations

from dataclasses import dataclass, field

from .gf2 import LinMap, rotl, rotr, words_to_int, int_to_words


def wordwise(f, n, m):
    def F(v):
        return words_to_int([f(w) for w in int_to_words(v, n, m)], n)
    return F


def _xor_rotr(rs, n, shr=None):
    def f(x):
        y = 0
        for r in rs:
            y ^= x if r == 0 else rotr(x, r, n)
        if shr is not None:
            y ^= x >> shr
        return y
    return f


def _xor_rotl(rs, n):
    def f(x):
        y = 0
        for r in rs:
            y ^= x if r == 0 else rotl(x, r, n)
        return y
    return f


def gmul(a, b, poly=0x11B):
    r = 0
    while b:
        if b & 1:
            r ^= a
        a <<= 1
        if a & 0x100:
            a ^= poly
        b >>= 1
    return r


def _mds_bytes(mat):
    k = len(mat)

    def f(v):
        bs = [(v >> (8 * i)) & 0xFF for i in range(k)]
        out = 0
        for i in range(k):
            acc = 0
            for j in range(k):
                acc ^= gmul(mat[i][j], bs[j])
            out |= acc << (8 * i)
        return out
    return f


AES_MC = [[2, 3, 1, 1], [1, 2, 3, 1], [1, 1, 2, 3], [3, 1, 1, 2]]
_GROSTL_ROW = [2, 2, 3, 4, 5, 3, 5, 7]
GROSTL_MB = [[_GROSTL_ROW[(j - i) % 8] for j in range(8)] for i in range(8)]


STREEBOG_A_HEX = """
8e20faa72ba0b470 47107ddd9b505a38 ad08b0e0c3282d1c d8045870ef14980e
6c022c38f90a4c07 3601161cf205268d 1b8e0b0e798c13c8 83478b07b2468764
a011d380818e8f40 5086e740ce47c920 2843fd2067adea10 14aff010bdd87508
0ad97808d06cb404 05e23c0468365a02 8c711e02341b2d01 46b60f011a83988e
90dab52a387ae76f 486dd4151c3dfdb9 24b86a840e90f0d2 125c354207487869
092e94218d243cba 8a174a9ec8121e5d 4585254f64090fa0 accc9ca9328a8950
9d4df05d5f661451 c0a878a0a1330aa6 60543c50de970553 302a1e286fc58ca7
18150f14b9ec46dd 0c84890ad27623e0 0642ca05693b9f70 0321658cba93c138
86275df09ce8aaa8 439da0784e745554 afc0503c273aa42a d960281e9d1d5215
e230140fc0802984 71180a8960409a42 b60c05ca30204d21 5b068c651810a89e
456c34887a3805b9 ac361a443d1c8cd2 561b0d22900e4669 2b838811480723ba
9bcf4486248d9f5d c3e9224312c8c1a0 effa11af0964ee50 f97d86d98a327728
e4fa2054a80b329c 727d102a548b194e 39b008152acb8227 9258048415eb419d
492c024284fbaec0 aa16012142f35760 550b8e9e21f7a530 a48b474f9ef5dc18
70a6a56e2440598e 3853dc371220a247 1ca76e95091051ad 0edd37c48a08a6d8
07e095624504536c 8d70c431ac02a736 c83862965601dd1b 641c314b2b8ee083
"""
STREEBOG_A = [int(h, 16) for h in STREEBOG_A_HEX.split()]


def streebog_l(b):
    c = 0
    for i in range(64):
        if (b >> i) & 1:
            c ^= STREEBOG_A[63 - i]
    return c


def keccak_theta(w):
    def f(v):
        mask = (1 << w) - 1
        a = [(v >> (w * i)) & mask for i in range(25)]
        C = [a[x] ^ a[x + 5] ^ a[x + 10] ^ a[x + 15] ^ a[x + 20] for x in range(5)]
        D = [C[(x - 1) % 5] ^ rotl(C[(x + 1) % 5], 1, w) for x in range(5)]
        out = 0
        for y in range(5):
            for x in range(5):
                out |= (a[5 * y + x] ^ D[x]) << (w * (5 * y + x))
        return out
    return f


def xoodoo_theta(v):
    w = 32
    mask = (1 << w) - 1
    A = [[(v >> (w * (4 * y + x))) & mask for x in range(4)] for y in range(3)]
    P = [A[0][x] ^ A[1][x] ^ A[2][x] for x in range(4)]
    E = [rotl(P[(x - 1) % 4], 5, w) ^ rotl(P[(x - 1) % 4], 14, w) for x in range(4)]
    out = 0
    for y in range(3):
        for x in range(4):
            out |= (A[y][x] ^ E[x]) << (w * (4 * y + x))
    return out


ASCON_ROT = [(19, 28), (61, 39), (1, 6), (10, 17), (7, 41)]


def ascon_linear(v):
    mask = (1 << 64) - 1
    out = 0
    for i, (r1, r2) in enumerate(ASCON_ROT):
        x = (v >> (64 * i)) & mask
        out |= (x ^ rotr(x, r1, 64) ^ rotr(x, r2, 64)) << (64 * i)
    return out


@dataclass
class MRKParams:
    """ARK schedule in the recorded parameter format."""
    n: int
    m: int
    R: list
    D: list
    profile: str = ""

    def __post_init__(self):
        self.R = [int(r) % self.n for r in self.R]
        self.D = [int(d) for d in (self.D or [1] * len(self.R))]
        if not self.profile:
            self.profile = {4: "F", 5: "F5", 6: "L", 7: "L7", 8: "S"}.get(len(self.R), f"P{len(self.R)}")

    @property
    def N(self):
        return self.n * self.m

    @property
    def S(self):
        return len(self.R)

    def valid(self):
        return self.m >= 2 and self.m % 2 == 0 and all(d % 2 == 1 for d in self.D) and len(self.D) == len(self.R)

    def xor_per_bit(self):
        return self.S / 2

    def short(self):
        return f"MRK-{self.profile}-{self.N}"

    def label(self):
        return (f"MRK-{self.profile}-{self.N} (n={self.n}, m={self.m}, S={self.S}; "
                f"R={self.R}; D={self.D})")

    def word_ops(self):
        """Count word operations per block."""
        k = self.S * self.m // 2
        return k, k

    def to_json(self):
        return dict(n=self.n, m=self.m, R=self.R, D=self.D, profile=self.profile)


def mrk_words(x, p: MRKParams):
    """Apply the forward schedule to the input words."""
    n, m = p.n, p.m
    x = list(x)
    for k in range(p.S):
        r, d = p.R[k], p.D[k]
        src = list(x)
        for i in range(k & 1, m, 2):
            x[i] ^= rotl(src[(i + d) % m], r, n)
    return x


def mrk_inverse_words(y, p: MRKParams):
    """Undo the schedule in reverse order."""
    n, m = p.n, p.m
    x = list(y)
    for k in range(p.S - 1, -1, -1):
        r, d = p.R[k], p.D[k]
        src = list(x)
        for i in range(k & 1, m, 2):
            x[i] ^= rotl(src[(i + d) % m], r, n)
    return x


def mrk_forward(p: MRKParams):
    n, m = p.n, p.m

    def f(v):
        return words_to_int(mrk_words(int_to_words(v, n, m), p), n)
    return f


@dataclass
class Transform:
    key: str
    name: str
    source: str
    N: int
    func: object
    kind: str
    word: int = 0
    note: str = ""
    params: object = None
    _lm: LinMap | None = field(default=None, repr=False)

    def linmap(self) -> LinMap:
        if self._lm is None:
            self._lm = LinMap.from_function(self.func, self.N, self.name)
        return self._lm


def existing_transforms():
    T = []
    T.append(Transform("sha256_S0", "SHA-256 Σ0", "FIPS 180-4", 32, _xor_rotr([2, 13, 22], 32), "rotxor", 32,
                       "ROTR²⊕ROTR¹³⊕ROTR²²"))
    T.append(Transform("sha256_S1", "SHA-256 Σ1", "FIPS 180-4", 32, _xor_rotr([6, 11, 25], 32), "rotxor", 32,
                       "ROTR⁶⊕ROTR¹¹⊕ROTR²⁵"))
    T.append(Transform("sha256_s0", "SHA-256 σ0", "FIPS 180-4", 32, _xor_rotr([7, 18], 32, shr=3), "shift", 32,
                       "ROTR⁷⊕ROTR¹⁸⊕SHR³"))
    T.append(Transform("sha256_s1", "SHA-256 σ1", "FIPS 180-4", 32, _xor_rotr([17, 19], 32, shr=10), "shift", 32,
                       "ROTR¹⁷⊕ROTR¹⁹⊕SHR¹⁰"))
    T.append(Transform("sm3_P0", "SM3 P0", "GM/T 0004-2012", 32, _xor_rotl([0, 9, 17], 32), "rotxor", 32,
                       "x⊕ROTL⁹⊕ROTL¹⁷"))
    T.append(Transform("sm3_P1", "SM3 P1", "GM/T 0004-2012", 32, _xor_rotl([0, 15, 23], 32), "rotxor", 32,
                       "x⊕ROTL¹⁵⊕ROTL²³"))
    T.append(Transform("aes_mc", "AES MixColumns", "FIPS 197 (MDS diffusion)", 32,
                       _mds_bytes(AES_MC), "mds", 8, "MDS 4×4, GF(2⁸)"))
    T.append(Transform("sha512_S0", "SHA-512 Σ0", "FIPS 180-4", 64, _xor_rotr([28, 34, 39], 64), "rotxor", 64,
                       "ROTR²⁸⊕ROTR³⁴⊕ROTR³⁹"))
    T.append(Transform("sha512_S1", "SHA-512 Σ1", "FIPS 180-4", 64, _xor_rotr([14, 18, 41], 64), "rotxor", 64,
                       "ROTR¹⁴⊕ROTR¹⁸⊕ROTR⁴¹"))
    T.append(Transform("ascon_S0", "Ascon Σ0", "NIST SP 800-232", 64, _xor_rotr([0, 19, 28], 64), "rotxor", 64,
                       "x⊕ROTR¹⁹⊕ROTR²⁸"))
    T.append(Transform("ascon_S4", "Ascon Σ4", "NIST SP 800-232", 64, _xor_rotr([0, 7, 41], 64), "rotxor", 64,
                       "x⊕ROTR⁷⊕ROTR⁴¹"))
    T.append(Transform("grostl_mb", "Grøstl MixBytes", "Grøstl (SHA-3 finalist)", 64, _mds_bytes(GROSTL_MB), "mds", 8,
                       "MDS 8×8 circulant, GF(2⁸)"))
    T.append(Transform("streebog_L", "Streebog L", "GOST R 34.11-2012 / RFC 6986", 64, streebog_l, "mds", 8,
                       "64×64 binary matrix from an MDS code"))

    T.append(Transform("ascon_L", "Ascon p_L (320)", "NIST SP 800-232", 320, ascon_linear, "rotxor", 64,
                       "5 parallel sigma maps"))
    T.append(Transform("xoodoo_theta", "Xoodoo θ (384)", "Xoodyak / Daemen et al. 2018", 384, xoodoo_theta, "theta", 32,
                       "column parity mixing"))
    T.append(Transform("keccak_theta400", "Keccak θ (400)", "FIPS 202 (w=16)", 400, keccak_theta(16), "theta", 16,
                       "column parity mixing"))
    return T
