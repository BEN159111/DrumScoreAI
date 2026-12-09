import re
import time
import urllib.request

url = "https://download.pytorch.org/whl/cu128/torch/"
html = urllib.request.urlopen(url, timeout=30).read().decode("utf8", "ignore")
cands = [x for x in re.findall(r'href="([^"]+)"', html) if "cp314" in x and "win_amd64" in x]
print("cp314 win wheels:", len(cands))
for c in cands[-6:]:
    print("  ", c)

# speed test on the largest one
if cands:
    u = "https://download.pytorch.org/whl/cu128/" + cands[-1].split("/")[-1]
    try:
        t = time.time()
        r = urllib.request.urlopen(u, timeout=30)
        d = b""
        while len(d) < 8_000_000:
            chunk = r.read(1_000_000)
            if not chunk:
                break
            d += chunk
        dt = time.time() - t
        print(f"speed {len(d)/1e6:.1f} MB in {dt:.1f}s = {len(d)/1e6/dt:.2f} MB/s")
    except Exception as e:
        print("ERR", e)
