"""Exercise the 32-weight adaptive decoder with stalls and aligned rows."""
from pathlib import Path
from tempfile import TemporaryDirectory
from subprocess import run
from ternary_sram import make_layer, encode

HERE = Path(__file__).resolve().parent

def check(path, name, rows):
    words, gold = [], []
    spans = 0
    for row in rows:
        stream = bytearray()
        for k in range(0, 256, 32):
            tile = row[k:k+32]
            block = encode(tile, "adaptive")
            spans += int(len(stream) % 8 + len(block) > 8)
            stream.extend(block)
            # Compare against original ternary values, bypassing the Python decoder.
            value = sum((2 if w == -1 else w) << (2*j) for j,w in enumerate(tile))
            gold.append(f"{value:016x}")
        for i in range(0, len(stream), 8):
            val = int.from_bytes(stream[i:i+8].ljust(8,b'\xa5'), "little")
            words.append(f"{val:016x} {int(i+8>=len(stream))}")
    for f, values in [("words", words), ("gold", gold)]:
        (path / (f + ".txt")).write_text(str(len(values)) + "\n" + "\n".join(values)+"\n")
    print(f"{name}: rows={len(rows)} cross_word_tiles={spans}", flush=True)
    run(["vvp","sim.vvp"], cwd=path, check=True)

if __name__ == "__main__":
    with TemporaryDirectory() as tmp:
        path = Path(tmp)
        run(["iverilog","-g2012","-s","tb_unpack","-o","sim.vvp",
             str(HERE/"unpack32.sv"),str(HERE/"tb_unpack.sv")], cwd=path, check=True)
        for dist in ["sparse","mixed","dense"]:
            check(path, dist, make_layer(128,256,32,dist,2026))
        # Includes empty rows, seven/eight nonzeros, last-byte headers,
        # alternating signs and nonzero poison bytes in the row padding.
        edge = []
        for k in range(32):
            edge.append([(-1 if j%2 else 1) if (j+k)%32 < (k%10) else 0 for j in range(256)])
        check(path, "edge", edge)
