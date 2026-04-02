"""Convert any image to a Windows .cur cursor file with the hotspot at the center.
Opens a file picker dialog — no command line needed.
"""

import struct
import sys
import tkinter as tk
from tkinter import filedialog, messagebox
from pathlib import Path

try:
    from PIL import Image
except ImportError:
    root = tk.Tk()
    root.withdraw()
    messagebox.showerror(
        "Missing dependency",
        "Pillow is not installed.\n\nRun:  pip install Pillow",
    )
    sys.exit(1)


def image_to_cur(input_path: Path) -> Path:
    img = Image.open(input_path).convert("RGBA")
    width, height = img.size

    hotspot_x = width // 2
    hotspot_y = height // 2

    # BITMAPINFOHEADER (40 bytes)
    bmp_header = struct.pack(
        "<IIIHHIIIIII",
        40,
        width,
        height * 2,   # doubled: XOR mask + AND mask
        1,
        32,           # 32-bit BGRA
        0, 0, 0, 0, 0, 0,
    )

    pixels = list(img.getdata())

    # XOR mask — BGRA, bottom-up
    xor_mask = bytearray()
    for y in range(height - 1, -1, -1):
        for x in range(width):
            r, g, b, a = pixels[y * width + x]
            xor_mask.extend([b, g, r, a])

    # AND mask — 1-bit alpha, bottom-up, rows padded to 32-bit boundary
    row_bytes = ((width + 31) // 32) * 4
    and_mask = bytearray(row_bytes * height)
    for y in range(height - 1, -1, -1):
        for x in range(width):
            _, _, _, a = pixels[y * width + x]
            if a == 0:
                row = (height - 1 - y) * row_bytes
                and_mask[row + x // 8] |= 0x80 >> (x % 8)

    image_data = bmp_header + bytes(xor_mask) + bytes(and_mask)

    icondir = struct.pack("<HHH", 0, 2, 1)
    entry_offset = 6 + 16
    entry = struct.pack(
        "<BBBBHHII",
        width & 0xFF,
        height & 0xFF,
        0, 0,
        hotspot_x,
        hotspot_y,
        len(image_data),
        entry_offset,
    )

    output_path = input_path.with_suffix(".cur")
    with open(output_path, "wb") as f:
        f.write(icondir)
        f.write(entry)
        f.write(image_data)

    return output_path


def main():
    root = tk.Tk()
    root.withdraw()  # hide the empty root window

    input_file = filedialog.askopenfilename(
        title="Select an image to convert",
        filetypes=[
            ("Image files", "*.png *.jpg *.jpeg *.bmp *.gif *.webp *.tiff *.tif *.ico"),
            ("All files", "*.*"),
        ],
    )

    if not input_file:
        return  # user cancelled

    try:
        output_path = image_to_cur(Path(input_file))
        messagebox.showinfo(
            "Done",
            f"Cursor saved to:\n{output_path}\n\n"
            f"Hotspot set to center of the image.",
        )
    except Exception as e:
        messagebox.showerror("Error", f"Conversion failed:\n{e}")


if __name__ == "__main__":
    main()
