# SPDX-License-Identifier: GPL-3.0-or-later
"""Stop the build if the z80fpga checkout is older than the gateware needs.

    python check_z80fpga.py <z80fpga directory> <lowest version>

z80fpga keeps the version of its last release in the file VERSION.  Any
version at or above the lowest one passes; nothing here names a commit.
"""
import os
import re
import sys


def parse(v):
    # The leading numbers only: "0.2.0-dev" and "0.2.0rc1" compare as 0.2.0.
    m = re.match(r"\d+(\.\d+)*", v.strip())
    if not m:
        raise ValueError(v)
    return tuple(int(x) for x in m.group(0).split("."))


def main():
    if len(sys.argv) != 3:
        sys.exit(__doc__)
    root, need = sys.argv[1], sys.argv[2]
    path = os.path.join(root, "VERSION")
    if not os.path.isfile(path):
        sys.exit("%s not found: z80fpga is missing, or older than %s" % (path, need))
    with open(path, encoding="utf-8") as f:
        have = f.read().strip()
    try:
        ok = parse(have) >= parse(need)
    except ValueError:
        sys.exit("%s holds '%s', which is not a version like %s" % (path, have, need))
    if not ok:
        sys.exit("z80fpga is %s; this build needs %s or later. Update %s." % (have, need, root))


if __name__ == "__main__":
    main()
