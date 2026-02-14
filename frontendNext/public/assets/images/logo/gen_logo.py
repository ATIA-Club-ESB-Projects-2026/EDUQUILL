"""
Resize the EduQuill logo to 151x44 for header use.
Run from the logo directory where eduquill-logo-source.png exists.
"""
from PIL import Image
import sys, os

src = sys.argv[1] if len(sys.argv) > 1 else "eduquill-logo-source.png"
dst = os.path.join(os.path.dirname(os.path.abspath(__file__)), "logo.png")

img = Image.open(src).convert("RGBA")

# Resize to fit 151x44 while keeping aspect ratio, then paste on transparent canvas
target_w, target_h = 151, 44
img.thumbnail((target_w, target_h), Image.LANCZOS)
canvas = Image.new("RGBA", (target_w, target_h), (0, 0, 0, 0))
x = (target_w - img.width) // 2
y = (target_h - img.height) // 2
canvas.paste(img, (x, y), img)
canvas.save(dst, "PNG")
print(f"Saved {dst}  ({canvas.width}x{canvas.height})")
