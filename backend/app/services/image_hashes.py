"""Hashes perceptuais locais para o ZEUS.

Implementação leve baseada em Pillow, adequada ao modo Windows local-first.
Os valores são fingerprints técnicos e não são identificadores biométricos.
"""
from __future__ import annotations

import io
from PIL import Image, ImageOps


def _hex_from_bits(bits: list[int]) -> str:
    value = 0
    for bit in bits:
        value = (value << 1) | int(bool(bit))
    width = (len(bits) + 3) // 4
    return f"{value:0{width}x}"


def _gray_pixels(raw: bytes, size: tuple[int, int]) -> list[int]:
    with Image.open(io.BytesIO(raw)) as image:
        gray = ImageOps.exif_transpose(image).convert("L").resize(size, Image.Resampling.LANCZOS)
        return list(gray.getdata())


def _average_hash(raw: bytes) -> str:
    pixels = _gray_pixels(raw, (8, 8))
    mean = sum(pixels) / len(pixels)
    return _hex_from_bits([pixel >= mean for pixel in pixels])


def _difference_hash(raw: bytes) -> str:
    pixels = _gray_pixels(raw, (9, 8))
    bits: list[int] = []
    for row in range(8):
        start = row * 9
        bits.extend(pixels[start + col] >= pixels[start + col + 1] for col in range(8))
    return _hex_from_bits(bits)


def _wavelet_hash(raw: bytes) -> str:
    pixels = _gray_pixels(raw, (16, 16))
    low_frequency = []
    for row in range(0, 16, 2):
        for col in range(0, 16, 2):
            block = [pixels[(row + dr) * 16 + col + dc] for dr in range(2) for dc in range(2)]
            low_frequency.append(sum(block) / 4)
    mean = sum(low_frequency) / len(low_frequency)
    return _hex_from_bits([pixel >= mean for pixel in low_frequency])


def _color_hash(raw: bytes) -> str:
    with Image.open(io.BytesIO(raw)) as image:
        rgb = ImageOps.exif_transpose(image).convert("RGB").resize((16, 16), Image.Resampling.BILINEAR)
        pixels = list(rgb.getdata())
    # Quantização compacta de cor: 4 bits por canal, sem guardar a imagem.
    mean = tuple(sum(pixel[channel] for pixel in pixels) // len(pixels) // 16 for channel in range(3))
    return "".join(f"{value:x}" for value in mean)


def calculate_hashes(raw: bytes) -> dict[str, str]:
    return {
        "phash": _average_hash(raw),
        "dhash": _difference_hash(raw),
        "whash": _wavelet_hash(raw),
        "colorhash": _color_hash(raw),
    }


def calculate_region_hashes(raw: bytes) -> dict[str, dict[str, str]]:
    with Image.open(io.BytesIO(raw)) as image:
        image = ImageOps.exif_transpose(image).convert("RGB")
        width, height = image.size
        boxes = {
            "full": (0, 0, width, height),
            "center": (width // 8, height // 8, width * 7 // 8, height * 7 // 8),
            "top_left": (0, 0, width // 2, height // 2),
            "top_right": (width // 2, 0, width, height // 2),
            "bottom_left": (0, height // 2, width // 2, height),
            "bottom_right": (width // 2, height // 2, width, height),
        }
        result: dict[str, dict[str, str]] = {}
        for name, box in boxes.items():
            buffer = io.BytesIO()
            image.crop(box).save(buffer, format="PNG")
            result[name] = calculate_hashes(buffer.getvalue())
        return result


def hamming_distance(left: str | None, right: str | None) -> int | None:
    if not left or not right or len(left) != len(right):
        return None
    try:
        return sum((int(a, 16) ^ int(b, 16)).bit_count() for a, b in zip(left, right))
    except ValueError:
        return None
