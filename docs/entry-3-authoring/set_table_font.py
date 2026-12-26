"""The slide library drops the font on table cells; set Arial on them so every viewer shows the same."""
import re
import shutil
import sys
import zipfile

path = sys.argv[1]
with zipfile.ZipFile(path) as src, zipfile.ZipFile(path + ".tmp", "w", zipfile.ZIP_DEFLATED) as dst:
    for item in src.infolist():
        data = src.read(item)
        if re.fullmatch(r"ppt/slides/slide\d+\.xml", item.filename):
            data = re.sub(r"<a:tc>.*?</a:tc>", lambda m: m.group(0).replace("</a:rPr>", '<a:latin typeface="Arial" /></a:rPr>'), data.decode(), flags=re.S).encode()
        dst.writestr(item, data)
shutil.move(path + ".tmp", path)
