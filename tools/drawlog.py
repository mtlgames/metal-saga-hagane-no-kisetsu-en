"""drawlog.py: print a run's tools/probes/drawlog.lua log as text. `drawlog.py work/qa/RUN/log.txt`"""
import re
import sys


def main():
    for line in open(sys.argv[1], encoding="utf-8"):
        m = re.match(r"TEXT (\w+) f(\d+) (\w+) (\w+) (\S+) (\w+)", line)
        if m:
            text = bytes.fromhex(m[6]).decode("cp932", "backslashreplace").replace("\n", "|")
            print(f"{m[1]} f{m[2]:>6} {m[3]:6} from {m[4]} at {m[5]:>8}  {text}")
        else:
            print(line.rstrip())


if __name__ == "__main__":
    main()
