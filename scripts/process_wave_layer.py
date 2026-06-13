from collections import deque
from pathlib import Path

from PIL import Image

SRC = Path(r"d:\NCKH_DATA\vku-auto-email\FE\public\images\intro\wave-layer.png")
OUT = SRC


def is_background(r: int, g: int, b: int, threshold: int = 248) -> bool:
    return r >= threshold and g >= threshold and b >= threshold


def flood_fill_white(image: Image.Image, threshold: int = 248) -> Image.Image:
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
        if is_background(r, g, b, threshold):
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
        pixels[x, y] = (255, 255, 255, 0)
        if x > 0:
            push(x - 1, y)
        if x < width - 1:
            push(x + 1, y)
        if y > 0:
            push(x, y - 1)
        if y < height - 1:
            push(x, y + 1)

    return rgba


def main() -> None:
    image = Image.open(SRC)
    result = flood_fill_white(image)
    result.save(OUT, format="PNG", optimize=True)
    print(f"Saved: {OUT}")


if __name__ == "__main__":
    main()
