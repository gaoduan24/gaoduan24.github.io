"""Exhaust all 3^8 classified input windows at a fixed IRQ threshold of four.
Each case starts with CMD.CLEAR, with CTRL=3 and THRESH=4 already set.
Use --export to write readback data for the interactive waveform viewer.
"""
from pathlib import Path
from tempfile import TemporaryDirectory
from itertools import product
import subprocess
import argparse
import json

HERE = Path(__file__).resolve().parent
EVENTS = [(0,0), (1,1), (1,0)]  # idle, handshake, stall
def simulate(path):
    # The eight symbols represent independent samples of a passive probe.
    # They are not constrained to be the traffic of a compliant bus master.
    offset = 0
    with (path / "stimulus.txt").open("w") as out:
        def tick(sel=0, access=0, wr=0, addr=0, data=0, event=0, rst=1):
            nonlocal offset
            v,r = EVENTS[event]
            print(rst,sel,access,wr,f"{addr:x}",f"{data:x}",v,r,file=out)
            offset += 1
        def transfer(wr,addr,data=0):
            tick(1,0,wr,addr,data)
            tick(1,1,wr,addr,data)
        tick(rst=0)
        transfer(1,4,4)
        transfer(1,0,3)
        starts = []
        for events in product(range(3), repeat=8):
            transfer(1,8,2)
            for event in events[:-1]:
                tick(event=event)
            tick(1,0,1,8,1,events[-1])  # final event shares the setup phase
            tick(1,1,1,8,1)            # snapshot captures pre-edge counters
            starts.append((offset,events))
            for addr in (16,20,24,28,32,12):
                transfer(0,addr)
    subprocess.run(["iverilog","-g2012","-s","tb","-o","sim.vvp",
                    str(HERE/"stream_monitor.sv"),str(HERE/"tb.sv")],cwd=path,check=True)
    subprocess.run(["vvp","sim.vvp"],cwd=path,check=True)
    obs = (path / "observations.txt").read_text().splitlines()
    if len(obs) != offset:
        raise ValueError("Short RTL trace")
    records = []
    for start, events in starts:
        # Closed-form expected values, independent of the RTL state machine.
        mask = "".join("s" if s==2 else "." for s in events)
        longest = max(map(len,mask.split(".")))
        alarm = int("ssss" in mask)
        want = [8,events.count(1),events.count(2),events.count(0),longest,alarm]
        actual = []
        for i in range(6):
            data,ready,err,irq = [int(v,16) for v in obs[start+2*i+1].split()]
            if (ready,err,irq)!=(1,0,alarm) or data!=want[i]:
                raise AssertionError((events,i,want,obs[start+2*i+1]))
            actual.append(data)
        records.append("".join(str(x) for x in actual[1:]))
    print("PASS windows",len(records),"register reads",len(records)*6,
          "IRQ windows",sum(row[-1]=="1" for row in records))
    return records

if __name__ == "__main__":
    parser=argparse.ArgumentParser()
    parser.add_argument("--export",type=Path)
    args=parser.parse_args()
    with TemporaryDirectory() as tmp:
        values = simulate(Path(tmp))
    if args.export:
        args.export.write_text("window.apbSamples=" + json.dumps("".join(values))+";\n",encoding="utf-8")
