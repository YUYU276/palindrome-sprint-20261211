"""Count inclusive decimal palindromes. No third-party modules or data files."""

import os


def _one_row(s):
    """Small-batch path; s is the canonical ASCII decimal representation."""
    k = len(s) // 2
    m = len(s) - k
    return int(s[:m]) + 10**k - (s[:k][::-1] > s[m:])


def _uniform(raw):
    """Identify equal-width records; reject apparent strides with extra newlines."""
    width = raw.index(b"\n")
    stride = width + 1
    count, remainder = divmod(len(raw), stride)
    if (not remainder and raw[width::stride] == b"\n" * count
            and raw.count(b"\n") == count):
        return count, width, stride
    return None


def _same_width(raw, count, width, stride):
    """Column-wise counting. Each Python integer holds one byte per input row."""
    ones = int.from_bytes(b"\x01" * count, "little")
    guard = 15 * ones
    col = [int.from_bytes(raw[i::stride], "little") for i in range(width)]
    k = width // 2
    m = width - k
    odd = width & 1

    # The comparison nearer the centre has priority. In a lane, 15+x-y+b
    # is in [6,25]; its bit 4 means x>y or (x==y and b). No lane spills.
    borrow = 0
    for i in range(k):
        borrow = ((guard + col[i] - col[width - 1 - i] + borrow) >> 4) & ones

    # Result = prefix + 10**k - borrow. Materialize decimal columns directly.
    out_stride = m + 2  # additional leading digit, prefix digits, LF
    output = bytearray(count * out_stride)
    for i in reversed(range(odd, m)):
        digit = col[i] - borrow
        # ASCII '0'-1 is 47, the only possible result with bit 4 clear.
        borrow = ~(digit >> 4) & ones
        output[i + 1::out_stride] = (digit + 10 * borrow).to_bytes(count, "little")

    if odd:
        # On an odd width 10**k adds one to the first digit of the prefix.
        digit = col[0] + ones - borrow
        # Only ASCII 58 (the digit "ten") crosses 64 after adding six.
        leading_one = ((digit + 6 * ones) >> 6) & ones
        output[::out_stride] = (49 * leading_one).to_bytes(count, "little")
        output[1::out_stride] = (digit - 10 * leading_one).to_bytes(count, "little")
    else:
        # On an even width 10**k attaches a leading one to the prefix.
        output[::out_stride] = b"1" * count
    output[out_stride - 1::out_stride] = b"\n" * count
    if odd:
        # Remove unused leading slots without deleting any ASCII zero digit.
        return output.replace(b"\0", b"")
    return output


def _mixed(raw):
    rows = raw.splitlines()
    buckets = [[] for _ in range(14)]  # permitted widths are 1 through 13
    for row in rows:
        buckets[len(row)].append(row)
    answers = [
        iter(_same_width(b"".join(group), len(group), d, d).splitlines())
        if group else None for d, group in enumerate(buckets)
    ]
    # Each bucket is consumed in the same order in which its rows arrived.
    return b"\n".join([next(answers[len(row)]) for row in rows]) + b"\n"


def solve(raw):
    if len(raw) < 1024:
        return b"".join(str(_one_row(s)).encode("ascii") + b"\n"
                        for s in raw.splitlines())
    shape = _uniform(raw)
    if shape is not None:
        return _same_width(raw, *shape)

    # Blocks bound the reordering cost on mixed files and avoid scattering
    # an entire file when just a few rows have a different width.
    parts = []
    start = 0
    while start < len(raw):
        stop = min(start + 65536, len(raw))
        if stop < len(raw):
            stop = raw.index(b"\n", stop) + 1
        block = raw[start:stop]
        shape = _uniform(block)
        parts.append(_same_width(block, *shape) if shape else _mixed(block))
        start = stop
    return b"".join(parts)


def main(input_directory="/input", output_directory="/output"):
    name, = (n for n in os.listdir(input_directory) if n.endswith(".in"))
    with open(os.path.join(input_directory, name), "rb") as source:
        answer = solve(source.read())
    with open(os.path.join(output_directory, name[:-3] + ".out"), "wb") as target:
        target.write(answer)


if __name__ == "__main__":
    main()
