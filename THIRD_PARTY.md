# What comes from others

The code in this repo is of Incubaid NV, Belgium, under the Apache License 2.0 (`LICENSE`). No file of others is in it.

The program that is built from it, `hsal`, also holds parts of Blood 0.0.29 (<https://github.com/anomalyco/blood>): its standard library and the packages `sql`, `sql.sqlite`, `bsqlite`, `brotli`, `git.config`, `regex`, `tar`, `toml`, `walk` and `watch`, with the versions in `package.lock`. `bsqlite` reads and writes the file format of SQLite and is written in Blood; the C code of SQLite is not in it.

Programs of the system that are called and not included: `git`, `curl`, `ip`, `ssh`, the package manager and the tools for accounts and btrfs. The C library of the system is linked when the program starts.

The texts below are taken unchanged from the files `LICENSE`, `THIRD-PARTY-NOTICES.md` and `UNICODE-LICENSE.txt` of Blood 0.0.29: only the entries for its standard library and for the packages above. An entry may also name files that are not in `hsal`.

## Blood

```text
MIT License

Copyright (c) 2026 Anomaly

Permission is hereby granted, free of charge, to any person obtaining a copy
of this software and associated documentation files (the "Software"), to deal
in the Software without restriction, including without limitation the rights
to use, copy, modify, merge, publish, distribute, sublicense, and/or sell
copies of the Software, and to permit persons to whom the Software is
furnished to do so, subject to the following conditions:

The above copyright notice and this permission notice shall be included in all
copies or substantial portions of the Software.

THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR
IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY,
FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT. IN NO EVENT SHALL THE
AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM, DAMAGES OR OTHER
LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE
SOFTWARE.
```

## Unicode License V3

Unicode character data and property tables used by `std/unicode.blood`, `std/unicode_tests.blood`,
`std/url/idna/data.blood`, and `pkg/regex/` are Copyright © 1991-2026 Unicode, Inc.
Licensed under the Unicode License V3; the full text is in `UNICODE-LICENSE.txt`
(copied into each packaged tool release archive).
This notice also covers the normalization tables in `std/text/norm_data.blood`.

## Zstandard — BSD License

The 4 KiB backward-DP match planner in `std/compress/deflate/encode/dp.blood` (`plan_longest`) and
`std/compress/deflate/encode/dispatch.blood` (`deflate_planned`) is re-implemented in Blood from
Meta's Zstandard optimal parser.

- Copyright (c) Meta Platforms, Inc. and affiliates. All rights reserved.
- Licensed under the BSD License (text below), selected from upstream's dual license.
- Source: <https://github.com/facebook/zstd>

## libdeflate — MIT License

The dual-link lazy match search in `std/compress/deflate/encode/mid.blood` (`lazy_probe` and its surrounding
probe, scoring, and two-byte skip logic) is re-implemented in Blood from libdeflate's
`deflate_compress.c`.

- Copyright 2016 Eric Biggers
- Copyright 2024 Google LLC
- Licensed under the MIT License (text below)
- Source: <https://github.com/ebiggers/libdeflate>

## FDLIBM — LicenseRef-FDLIBM

Portions of the following standard-library math files derive from Sun Microsystems' FDLIBM:

- `std/math/special.blood`: `erf` and `erfc` piecewise rational approximation coefficients
  (`s_erf.c`).
- `std/math/exp.blood`: `expm1` range-reduction and kernel constants (`s_expm1.c`), plus `log2` and
  `log10` split constants carried through `musl`.
- `std/math/trig.blood`: `kernel_tan64` degree-27 minimax polynomial coefficients, `pi/4`
  reflection, and reciprocal split (`k_tan.c`), plus the `2/pi` reduction-table bits matching
  `e_rem_pio2.c` in `two_over_pi_times32` and `TWO_OVER_PI64`.
- `std/math/atan.blood`: 4-interval reduction, `(hi, lo)` anchor splits, and polynomial
  coefficients shared by `atan` and `atan2` (`s_atan.c`), plus the `asin_rational64` rational
  approximation coefficients shared by `asin` and `acos` (`e_asin.c`, `e_acos.c`).

License and source:

- Licensed under `LicenseRef-FDLIBM` (Sun Microsystems permissive notices below)
- Source: <https://www.netlib.org/fdlibm/>

1993 notice (SunPro):

```text
Copyright (C) 1993 by Sun Microsystems, Inc. All rights reserved.

Developed at SunPro, a Sun Microsystems, Inc. business.
Permission to use, copy, modify, and distribute this software
is freely granted, provided that this notice is preserved.
```

1993 notice (SunSoft, carried by FDLIBM 5.3 `s_atan.c`, `e_asin.c`, `e_acos.c`, `e_rem_pio2.c`):

```text
Copyright (C) 1993 by Sun Microsystems, Inc. All rights reserved.

Developed at SunSoft, a Sun Microsystems, Inc. business.
Permission to use, copy, modify, and distribute this
software is freely granted, provided that this notice
is preserved.
```

Notice carried by `k_tan.c` (2004 revision):

```text
Copyright 2004 Sun Microsystems, Inc.  All Rights Reserved.

Permission to use, copy, modify, and distribute this
software is freely granted, provided that this notice
is preserved.
```

## Brotli - MIT License

The RFC 7932 static dictionary in `pkg/brotli/brotli/tables.blood` and the ten raw/compressed
test-vector pairs in `pkg/brotli/google_testdata_tests.blood` are taken from `google/brotli`.
The vectors are `10x10y`, `64x`, `cp1251-utf16le`, `cp852-utf8`, `empty`, `monkey`, `quickfox`,
`ukkonooa`, `x`, and `xyzzy` under `tests/testdata/`, along with their `*.compressed` files.

- Copyright (c) 2009, 2010, 2013-2016 by the Brotli Authors.
- Licensed under the MIT License (text below)
- Source: <https://github.com/google/brotli>

## Żmij — MIT License

The shortest round-trip IEEE-754 decimal formatting algorithm and power-of-ten table layout in
`std/text/f32.blood` and `std/text/f64.blood` follow Victor Zverovich's Żmij.

- Copyright (c) 2025 Victor Zverovich
- Licensed under the MIT License (text below)
- Source: <https://github.com/vitaut/zmij>

## Dragonbox — Apache License 2.0 with LLVM Exceptions or Boost Software License 1.0

The shorter-interval check for exact powers of two and register layout conventions in
`std/text/f32.blood` and `std/text/f64.blood` follow Dragonbox.

- Copyright 2020-2025 Junekey Jeon
- Dual-licensed under the Apache License, Version 2.0 with LLVM Exceptions or the Boost Software
  License, Version 1.0. Blood uses it under the Apache License, Version 2.0 with LLVM Exceptions
  (both texts below).
- Source: <https://github.com/jk-jeon/dragonbox>

# The licence texts

## MIT License

The MIT License below applies to each component above marked "MIT License", with the copyright
holder and year named in that component's entry:

> Permission is hereby granted, free of charge, to any person obtaining a copy of this software
> and associated documentation files (the "Software"), to deal in the Software without
> restriction, including without limitation the rights to use, copy, modify, merge, publish,
> distribute, sublicense, and/or sell copies of the Software, and to permit persons to whom the
> Software is furnished to do so, subject to the following conditions:
>
> The above copyright notice and this permission notice shall be included in all copies or
> substantial portions of the Software.
>
> THE SOFTWARE IS PROVIDED "AS IS", WITHOUT WARRANTY OF ANY KIND, EXPRESS OR IMPLIED, INCLUDING
> BUT NOT LIMITED TO THE WARRANTIES OF MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND
> NONINFRINGEMENT. IN NO EVENT SHALL THE AUTHORS OR COPYRIGHT HOLDERS BE LIABLE FOR ANY CLAIM,
> DAMAGES OR OTHER LIABILITY, WHETHER IN AN ACTION OF CONTRACT, TORT OR OTHERWISE, ARISING FROM,
> OUT OF OR IN CONNECTION WITH THE SOFTWARE OR THE USE OR OTHER DEALINGS IN THE SOFTWARE.

## BSD License (Zstandard)

The BSD License below applies to the Zstandard component listed above:

```text
BSD License

For Zstandard software

Copyright (c) Meta Platforms, Inc. and affiliates. All rights reserved.

Redistribution and use in source and binary forms, with or without modification,
are permitted provided that the following conditions are met:

 * Redistributions of source code must retain the above copyright notice, this
   list of conditions and the following disclaimer.

 * Redistributions in binary form must reproduce the above copyright notice,
   this list of conditions and the following disclaimer in the documentation
   and/or other materials provided with the distribution.

 * Neither the name Facebook, nor Meta, nor the names of its contributors may
   be used to endorse or promote products derived from this software without
   specific prior written permission.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS "AS IS" AND
ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE IMPLIED
WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE ARE
DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE LIABLE FOR
ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR CONSEQUENTIAL DAMAGES
(INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF SUBSTITUTE GOODS OR SERVICES;
LOSS OF USE, DATA, OR PROFITS; OR BUSINESS INTERRUPTION) HOWEVER CAUSED AND ON
ANY THEORY OF LIABILITY, WHETHER IN CONTRACT, STRICT LIABILITY, OR TORT
(INCLUDING NEGLIGENCE OR OTHERWISE) ARISING IN ANY WAY OUT OF THE USE OF THIS
SOFTWARE, EVEN IF ADVISED OF THE POSSIBILITY OF SUCH DAMAGE.
```

## LLVM Exceptions to the Apache 2.0 License

> As an exception, if, as a result of your compiling your source code, portions
> of this Software are embedded into an Object form of such source code, you
> may redistribute such embedded portions in such Object form without complying
> with the conditions of Sections 4(a), 4(b) and 4(d) of the License.
>
> In addition, if you combine or link compiled forms of this Software with
> software that is licensed under the GPLv2 ("Combined Software") and if a
> court of competent jurisdiction determines that the patent provision (Section
> 3), the indemnity provision (Section 9) or other Section of the License
> conflicts with the conditions of the GPLv2, you may retroactively and
> prospectively choose to deem waived or otherwise exclude such Section(s) of
> the License, but only in their entirety and only with respect to the Combined
> Software.

## Unicode License V3, the text

```text
UNICODE LICENSE V3

COPYRIGHT AND PERMISSION NOTICE

Copyright © 1991-2026 Unicode, Inc.

NOTICE TO USER: Carefully read the following legal agreement. BY
DOWNLOADING, INSTALLING, COPYING OR OTHERWISE USING DATA FILES, AND/OR
SOFTWARE, YOU UNEQUIVOCALLY ACCEPT, AND AGREE TO BE BOUND BY, ALL OF THE
TERMS AND CONDITIONS OF THIS AGREEMENT. IF YOU DO NOT AGREE, DO NOT
DOWNLOAD, INSTALL, COPY, DISTRIBUTE OR USE THE DATA FILES OR SOFTWARE.

Permission is hereby granted, free of charge, to any person obtaining a
copy of data files and any associated documentation (the "Data Files") or
software and any associated documentation (the "Software") to deal in the
Data Files or Software without restriction, including without limitation
the rights to use, copy, modify, merge, publish, distribute, and/or sell
copies of the Data Files or Software, and to permit persons to whom the
Data Files or Software are furnished to do so, provided that either (a)
this copyright and permission notice appear with all copies of the Data
Files or Software, or (b) this copyright and permission notice appear in
associated Documentation.

THE DATA FILES AND SOFTWARE ARE PROVIDED "AS IS", WITHOUT WARRANTY OF ANY
KIND, EXPRESS OR IMPLIED, INCLUDING BUT NOT LIMITED TO THE WARRANTIES OF
MERCHANTABILITY, FITNESS FOR A PARTICULAR PURPOSE AND NONINFRINGEMENT OF
THIRD PARTY RIGHTS.

IN NO EVENT SHALL THE COPYRIGHT HOLDER OR HOLDERS INCLUDED IN THIS NOTICE
BE LIABLE FOR ANY CLAIM, OR ANY SPECIAL INDIRECT OR CONSEQUENTIAL DAMAGES,
OR ANY DAMAGES WHATSOEVER RESULTING FROM LOSS OF USE, DATA OR PROFITS,
WHETHER IN AN ACTION OF CONTRACT, NEGLIGENCE OR OTHER TORTIOUS ACTION,
ARISING OUT OF OR IN CONNECTION WITH THE USE OR PERFORMANCE OF THE DATA
FILES OR SOFTWARE.

Except as contained in this notice, the name of a copyright holder shall
not be used in advertising or otherwise to promote the sale, use or other
dealings in these Data Files or Software without prior written
authorization of the copyright holder.
```

## Apache License 2.0

The text is in `LICENSE`.
