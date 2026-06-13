"""Remove checkerboard transparency mockup background via edge flood-fill."""

from collections import deque
from pathlib import Path

from PIL import Image

SRC = Path(
    r"C:\Users\Quoc Bao\.cursor\projects\d-NCKH-DATA-vku-auto-email\assets"
    r"\c__Users_Quoc_Bao_AppData_Roaming_Cursor_User_workspaceStorage_"
    r"5ea88a5c50962d3a7d070bee7ca51eee_images_image-0a5cc54c-181b-422c-978d-01bbccc9d63d.png"
)
OUT = Path(r"d:\NCKH_DATA\vku-auto-email\FE\public\images\dash-brand-logo.png")


def is_background_pixel(r: int, g: int, b: int, threshold: int = 72) -> bool:
    if max(r, g, b) > threshold:
        return False
    return max(abs(r - g), abs(g - b), abs(r - b)) <= 18


def flood_fill_background(image: Image.Image, threshold: int = 72) -> Image.Image:
    rgba = image.convert("RGBA")
    pixels = rgba.load()
    width, height = rgba.size
    visited = bytearray(width * height)
    queue: deque[tuple[int, int]] = deque()

    def push(x: int, y: int) -> None:
        idx = y * width + x
        if visited[idx]:
            return
        r, g, b, _ = pixels[x, y]
        if is_background_pixel(r, g, b, threshold):
            visited[idx] = 1
            queue.append((x, y))

    for x in range(width):
        push(x, 0)
        push(x, height - 1)
    for y in range(height):
        push(0, y)
        push(width - 1, y)

    while queue:
        x, y = queue.popleft()
        pixels[x, y] = (0, 0, 0, 0)
        if x > 0:
            push(x - 1, y)
        if x < width - 1:
            push(x + 1, y)
        if y > 0:
            push(x, y - 1)
        if y < height - 1:
            push(x, y + 1)

    soften = rgba.copy()
    soft_pixels = soften.load()
    for y in range(height):
        for x in range(width):
            r, g, b, a = soft_pixels[x, y]
            if a == 0:
                continue
            if is_background_pixel(r, g, b, threshold + 24):
                alpha = int(255 * max(0, max(r, g, b) - threshold) / 24)
                soft_pixels[x, y] = (r, g, b, min(a, max(alpha, 0)))

    return soften


def main() -> None:
    OUT.parent.mkdir(parents=True, exist_ok=True)
    image = Image.open(SRC)
    result = flood_fill_background(image)
    result.save(OUT, format="PNG", optimize=True)
    print(f"Saved transparent PNG: {OUT} ({result.size[0]}x{result.size[1]})")


if __name__ == "__main__":
    main()
