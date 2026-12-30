"""Genera el ícono oficial .ico y .png de Aura (Asistente Animada) para Windows."""

from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw


def draw_aura_icon(size: int = 1024) -> Image.Image:
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    s = size / 512.0

    # Medallón circular moderno de fondo
    d.ellipse([24 * s, 24 * s, 488 * s, 488 * s], fill=(30, 41, 59, 255), outline=(244, 63, 94, 255), width=int(18 * s))
    d.ellipse([48 * s, 48 * s, 464 * s, 464 * s], fill=(248, 250, 252, 255))

    cx, cy = 256 * s, 232 * s
    hair = (43, 30, 35, 255)
    hair_hi = (98, 66, 78, 255)
    skin = (252, 225, 209, 255)
    skin_sh = (234, 191, 167, 255)
    outfit = (30, 41, 59, 255)
    accent = (244, 63, 94, 255)
    eye_col = (42, 111, 151, 255)

    # Cabello trasero largo
    d.ellipse([cx - 122 * s, cy - 118 * s, cx + 122 * s, cy + 168 * s], fill=hair)

    # Hombros y blazer elegante
    d.pieslice([cx - 138 * s, cy + 100 * s, cx + 138 * s, cy + 286 * s], start=180, end=360, fill=outfit)
    d.polygon([(cx - 42 * s, cy + 114 * s), (cx + 42 * s, cy + 114 * s), (cx, cy + 196 * s)], fill=(255, 255, 255, 255))
    d.ellipse([cx - 14 * s, cy + 134 * s, cx + 14 * s, cy + 162 * s], fill=accent)

    # Cuello
    d.rectangle([cx - 24 * s, cy + 72 * s, cx + 24 * s, cy + 124 * s], fill=skin_sh)

    # Rostro
    d.ellipse([cx - 92 * s, cy - 88 * s, cx + 92 * s, cy + 96 * s], fill=skin, outline=skin_sh, width=int(5 * s))

    # Rubor mejillas
    for side in (-1, 1):
        d.ellipse([cx + side * 48 * s - 18 * s, cy + 22 * s, cx + side * 48 * s + 18 * s, cy + 44 * s], fill=(251, 207, 232, 200))

    # Ojos expresivos
    ey = cy + 2 * s
    for side in (-1, 1):
        ex = cx + side * 36 * s
        d.ellipse([ex - 19 * s, ey - 21 * s, ex + 19 * s, ey + 21 * s], fill=(255, 255, 255, 255))
        d.ellipse([ex - 14 * s, ey - 16 * s, ex + 14 * s, ey + 16 * s], fill=eye_col)
        d.ellipse([ex - 7 * s, ey - 8 * s, ex + 7 * s, ey + 8 * s], fill=(15, 23, 42, 255))
        d.ellipse([ex - 10 * s, ey - 12 * s, ex - 2 * s, ey - 4 * s], fill=(255, 255, 255, 255))
        d.arc([ex - 22 * s, ey - 24 * s, ex + 22 * s, ey + 14 * s], start=190, end=350, fill=hair, width=int(9 * s))

    # Sonrisa cálida
    d.arc([cx - 24 * s, cy + 36 * s, cx + 24 * s, cy + 68 * s], start=15, end=165, fill=(190, 18, 60, 255), width=int(8 * s))

    # Flequillo y brillo en cabello
    d.pieslice([cx - 108 * s, cy - 118 * s, cx + 108 * s, cy + 64 * s], start=180, end=360, fill=hair)
    d.polygon(
        [
            (cx - 96 * s, cy - 30 * s),
            (cx - 32 * s, cy - 66 * s),
            (cx + 12 * s, cy - 22 * s),
            (cx + 76 * s, cy - 64 * s),
            (cx + 98 * s, cy - 22 * s),
            (cx + 88 * s, cy - 92 * s),
            (cx - 88 * s, cy - 92 * s),
        ],
        fill=hair,
    )
    d.arc([cx - 66 * s, cy - 92 * s, cx + 66 * s, cy - 26 * s], start=205, end=335, fill=hair_hi, width=int(10 * s))

    # Mini distintivo de correo/notificación en esquina inferior derecha
    bx, by = 398 * s, 398 * s
    d.ellipse([bx - 56 * s, by - 56 * s, bx + 56 * s, by + 56 * s], fill=(14, 165, 233, 255), outline=(255, 255, 255, 255), width=int(10 * s))
    d.rectangle([bx - 28 * s, by - 18 * s, bx + 28 * s, by + 18 * s], fill=(255, 255, 255, 255))
    d.line([(bx - 28 * s, by - 18 * s), (bx, by + 4 * s), (bx + 28 * s, by - 18 * s)], fill=(14, 165, 233, 255), width=int(7 * s))

    return img


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    assets = root / "assets"
    assets.mkdir(parents=True, exist_ok=True)
    hi = draw_aura_icon(1024)
    hi.resize((256, 256), Image.Resampling.LANCZOS).save(assets / "asistente_aura.png", format="PNG")
    hi.save(
        assets / "asistente_aura.ico",
        format="ICO",
        sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
    )
    print("Iconos de Aura generados correctamente.")


if __name__ == "__main__":
    main()
