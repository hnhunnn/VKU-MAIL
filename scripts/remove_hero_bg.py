"""Remove solid black background from hero-scene.png via edge flood-fill."""

from collections import deque
from pathlib import Path

from PIL import Image

SRC = Path(r"d:\NCKH_DATA\vku-auto-email\FE\public\images\intro\hero-scene.png")
OUT = SRC


def is_background_pixel(r: int, g: int, b: int, threshold: int = 24) -> bool:
    return max(r, g, b) <= threshold


def flood_fill_background(image: Image.Image, threshold: int = 24) -> Image.Image:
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

    # Soften anti-aliased fringe against removed background.
    soften = rgba.copy()
    soft_pixels = soften.load()
    for y in range(height):
        for x in range(width):
            r, g, b, a = soft_pixels[x, y]
            if a == 0:
                continue
            darkness = max(r, g, b)
            if darkness <= threshold + 20:
                alpha = int(255 * max(0, darkness - threshold) / 20)
                soft_pixels[x, y] = (r, g, b, min(a, alpha if alpha > 0 else a))

    return soften


def main() -> None:
    image = Image.open(SRC)
    result = flood_fill_background(image)
    result.save(OUT, format="PNG", optimize=True)
    print(f"Saved transparent PNG: {OUT} ({result.size[0]}x{result.size[1]})")


if __name__ == "__main__":
    main()
