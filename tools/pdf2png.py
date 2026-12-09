import sys

import pymupdf

src = sys.argv[1]
out_prefix = sys.argv[2]
dpi = int(sys.argv[3]) if len(sys.argv) > 3 else 130
doc = pymupdf.open(src)
for i, page in enumerate(doc):
    pix = page.get_pixmap(dpi=dpi)
    path = f"{out_prefix}_{i + 1}.png"
    pix.save(path)
    print(path, pix.width, pix.height)
