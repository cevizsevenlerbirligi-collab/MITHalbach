# Third-party notices

## Newell far-field stability expansion reference

MITHalbach's Newell prism tensor is independently implemented from the published
Newell, Williams & Dunlop (1993) auxiliary functions and finite-difference
identities. The geometry-dependent far-field stability switch and leading
finite-size correction follow the published implementation method in:

- magpylib-material-response, `src/magpylib_material_response/newell.py`
- https://github.com/magpylib/magpylib-material-response
- BSD 3-Clause License
- Copyright (c) 2025, Alexandre Boisselet.

The Newell f/g auxiliary functions and 27-point second-difference equations
are attributed to the original scientific publication:

A. J. Newell, W. Williams, and D. J. Dunlop (1993), “A generalization of the
demagnetizing tensor for nonuniform magnetization,” Journal of Geophysical
Research, 98(B6), 9551–9555. DOI: 10.1029/93JB00694.

The far-field expansion is used to reduce catastrophic cancellation in the
27-point second differences. It is not a replacement for the exact near-field
formula. MITHalbach's switch criterion is independently regression-tested
against arbitrary-precision evaluations for selected cell aspect ratios.

## BSD 3-Clause License text

Copyright (c) 2025, Alexandre Boisselet.
All rights reserved.

Redistribution and use in source and binary forms, with or without
modification, are permitted provided that the following conditions are met:

1. Redistributions of source code must retain the above copyright notice, this
   list of conditions and the following disclaimer.

2. Redistributions in binary form must reproduce the above copyright notice,
   this list of conditions and the following disclaimer in the documentation
   and/or other materials provided with the distribution.

3. Neither the name of the vector package developers nor the names of its
   contributors may be used to endorse or promote products derived from this
   software without specific prior written permission.

THIS SOFTWARE IS PROVIDED BY THE COPYRIGHT HOLDERS AND CONTRIBUTORS “AS IS”
AND ANY EXPRESS OR IMPLIED WARRANTIES, INCLUDING, BUT NOT LIMITED TO, THE
IMPLIED WARRANTIES OF MERCHANTABILITY AND FITNESS FOR A PARTICULAR PURPOSE
ARE DISCLAIMED. IN NO EVENT SHALL THE COPYRIGHT HOLDER OR CONTRIBUTORS BE
LIABLE FOR ANY DIRECT, INDIRECT, INCIDENTAL, SPECIAL, EXEMPLARY, OR
CONSEQUENTIAL DAMAGES (INCLUDING, BUT NOT LIMITED TO, PROCUREMENT OF
SUBSTITUTE GOODS OR SERVICES; LOSS OF USE, DATA, OR PROFITS; OR BUSINESS
INTERRUPTION) HOWEVER CAUSED AND ON ANY THEORY OF LIABILITY, WHETHER IN
CONTRACT, STRICT LIABILITY, OR TORT (INCLUDING NEGLIGENCE OR OTHERWISE)
ARISING IN ANY WAY OUT OF THE USE OF THIS SOFTWARE, EVEN IF ADVISED OF THE
POSSIBILITY OF SUCH DAMAGE.

## MagTense optional validation dependency

MagTense 3.0.1 is an optional external validation dependency declared in the magtense-validation extra. The upstream PyPI project declares GPL-3.0-or-later. MITHalbach does not copy, vendor, bundle or import MagTense from its production analysis-engine modules; only the standalone validation harness imports it. The core solver remains independently implemented.

Repository and users distributing an environment that installs or bundles MagTense must review and comply with the upstream GPL-3.0-or-later terms. Do not bundle MagTense binaries or source into a MITHalbach release without a separate licensing review.

Upstream: https://github.com/cmt-dtu-energy/MagTense
PyPI: https://pypi.org/project/magtense/