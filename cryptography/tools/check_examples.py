#!/usr/bin/env python3
"""Independent arithmetic checks of worked exercises in the guide. Standard library only."""
from math import gcd
from fractions import Fraction


def mul(a, b, modulus):
    degree = modulus.bit_length()-1
    out = 0
    while b:
        if b & 1:
            out ^= a
        a <<= 1
        if a & (1 << degree):
            a ^= modulus
        b >>= 1
    return out


def rot8(x, n):
    return ((x << n) | (x >> (8-n))) & 255


def sbox(x):
    y = next((y for y in range(1, 256) if mul(x, y, 0x11b) == 1), 0)
    return y ^ rot8(y, 1) ^ rot8(y, 2) ^ rot8(y, 3) ^ rot8(y, 4) ^ 0x63


def as_key_example():
    assert mul(0x53, 0xca, 0x11b) == 1 and sbox(0x53) == 0xed
    assert (mul(2, 0xd4, 0x11b) ^ mul(3, 0xbf, 0x11b) ^ 0x5d ^ 0x30) == 4
    sub = int.from_bytes(bytes(map(sbox, bytes.fromhex("cf4f3c09"))), "big")
    assert sub == 0x8a84eb01 and sub ^ 0x01000000 ^ 0x2b7e1516 == 0xa0fafe17


def check():
    assert rot8(0xd2, 3) == 0x96
    l, r = 6, 9
    for k in (3, 5):
        l, r = r, l ^ (r ^ k)
    assert (l, r) == (12, 0)
    for k in (5, 3):
        l, r = r ^ (l ^ k), l
    assert (l, r) == (6, 9)
    assert mul(3, 5, 0b1011) == 4 and mul(3, 6, 0b1011) == 1
    assert mul(6, 5, 0b1011) == 3
    as_key_example()
    toy_s = (0b10, 0b00, 0b11, 0b01)
    assert tuple(toy_s[i] for i in (0b01, 0b10, 0b00)) == (0b00, 0b11, 0b10)
    assert (7 > 6 and 7 != 8) and (8 > 6)  # expanded Rijndael vs AES cases
    assert pow(17, -1, 43) == 38
    assert sum(gcd(i, 72) == 1 for i in range(1, 73)) == 24
    assert pow(7, 13, 23) == 20
    assert [x for x in range(120) if (x%3, x%5, x%8) == (1, 2, 4)] == [52]
    assert [x for x in range(105) if (x%7, x%5, x%3) == (2, 3, 1)] == [58]
    assert pow(2, 14, 15) == 4 and pow(2, 7, 15) == 8
    assert pow(2, 5, 21) == 11 and pow(11, 2, 21) == 16
    assert 2**-10 == 4**-5 < 0.001 < min(2**-9, 4**-4)
    assert (3*27)%40 == 1 and pow(12, 3, 55) == 23
    assert all(pow(pow(m, 3, 55), 27, 55) == m for m in range(55))
    for m in range(55):
        phi=40
        f=m
        for j in range((3*27-1)//phi):
            f=(f*pow(m,phi,55))%55
            assert f==m and f==pow(m,1+(j+1)*phi,55)
    def recursive_pow(a,e,n):
        if e==0: return 1%n
        y=recursive_pow(a,e//2,n)
        return (a**(e%2)*y*y)%n
    assert recursive_pow(7,13,23)==20
    a = Fraction(8)
    for q in (1, 1, 2):
        a = q + 1/a
    assert a == Fraction(43, 17)
    assert [pow(3, i, 17) for i in range(1, 16, 2)] == [3, 10, 5, 11, 14, 7, 12, 6]
    assert sorted(pow(2, i, 11) for i in range(1, 11) if gcd(i, 10) == 1) == [2, 6, 7, 8]
    assert pow(5, 6, 23) == 8 and pow(5, 15, 23) == 19
    assert pow(19, 6, 23) == pow(8, 15, 23) == 2
    assert ((5^3)+1)%16 == 7 and ((2^7)+1)%16 == 6
    assert (5^((3+1)%16), 2^((1+1)%16)) == (1, 0)
    assert (((10-3)%16)^9, ((5-3)%16)^10) == (14, 8)
    # Gauss notebook: exact local square-root counts and the condition from CRT.
    for alpha in range(1, 9):
        n = 2 ** alpha
        roots = {x for x in range(n) if x*x % n == 1 % n}
        if alpha == 1:
            assert roots == {1}
        elif alpha == 2:
            assert roots == {1, 3}
        else:
            assert roots == {1, n-1, n//2+1, n//2-1}
    for prime in (3, 5, 7, 11):
        for k in (1, 2, 3):
            n = prime ** k
            assert {x for x in range(n) if x*x % n == 1} == {1, n-1}
    for n in range(2, 250):
        z, alpha, count = n, 0, 0
        while z % 2 == 0:
            z //= 2
            alpha += 1
        divisor = 3
        while divisor <= z:
            if z % divisor == 0:
                count += 1
                while z % divisor == 0:
                    z //= divisor
            divisor += 2
        c = 1 if alpha < 2 else 2 if alpha == 2 else 4
        assert sum(x*x % n == 1 for x in range(n)) == c*2**count
    assert [(pow(g,2,23),pow(g,11,23)) for g in (2,3,5)] == [(4,1),(9,1),(2,22)]
    j = [i for i in range(1,22) if gcd(i,22)==1]
    assert [pow(5,i,23) for i in j] == [5,10,20,17,11,21,19,15,7,14]
    assert sorted(g for g in range(1,23) if len({pow(g,i,23) for i in range(22)})==22) == [5,7,10,11,14,15,17,19,20,21]
    # Inversion of the affine step: finite-domain exhaustive verification.
    for v in range(256):
        u = v ^ rot8(v,1) ^ rot8(v,2) ^ rot8(v,3) ^ rot8(v,4) ^ 0x63
        assert rot8(u,1) ^ rot8(u,3) ^ rot8(u,6) ^ 0x05 == v
    for p in (3,5,7,11,13,17,19,23,29,31):
        squares = {x*x % p for x in range(1,p)}
        assert len(squares) == (p-1)//2
        for a in range(1,p):
            assert pow(a,(p-1)//2,p) == (1 if a in squares else p-1)
    print("OK: bit operations, Feistel, GF(8), AES, modes, arithmetic, CRT, tests, RSA correctness, continued fractions, primitive roots, DH and both tickets.")


if __name__ == "__main__":
    check()
