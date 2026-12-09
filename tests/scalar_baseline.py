"""Local comparison only: a linear, per-row prefix counter without batch lanes."""
import os

def main(input_directory="/input", output_directory="/output"):
    name, = (s for s in os.listdir(input_directory) if s.endswith(".in"))
    with open(os.path.join(input_directory, name), "rb") as source:
        rows = source.read().splitlines()

    # Prepare only slice positions and the two mathematical offsets per width.
    shapes = []
    for d in range(14):
        k = d // 2
        m = d - k
        add = 10**k
        reverse_left = slice(k - 1, None, -1) if k else slice(0, 0)
        shapes.append((slice(None, m), reverse_left, slice(m, None), (add, add - 1)))

    result = []
    for s in rows:
        prefix, reverse_left, right, offsets = shapes[len(s)]
        result.append(str(int(s[prefix]) + offsets[s[reverse_left] > s[right]]))
    with open(os.path.join(output_directory, name[:-3] + ".out"), "wb") as target:
        target.write(("\n".join(result) + "\n").encode("ascii"))

if __name__ == "__main__":
    main()
