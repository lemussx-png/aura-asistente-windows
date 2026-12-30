"""Procesa las imágenes 3D estilo Pixar de Aura para generar sprites PNG transparentes e ícono .ico."""

from __future__ import annotations

from collections import deque
from pathlib import Path
from typing import Tuple

from PIL import Image, ImageDraw, ImageFilter, ImageOps

BRAIN_DIR = Path(
    "/home/antigravity/.gemini/jetski/brain/v1/default/jetski_remote_agents_3p_devbox/29c1373e-2bba-4333-8d98-e99bec0295f6"
)
SOURCES = {
    "idle": BRAIN_DIR / "aura_pixar_idle_1798612492897.jpg",
    "blink": BRAIN_DIR / "aura_pixar_blink_1798612463490.jpg",
    "speaking": BRAIN_DIR / "aura_pixar_speaking_1798612458572.jpg",
    "mail": BRAIN_DIR / "aura_asistente_pixar_3d_1798612366596.jpg",
    "walk_right": BRAIN_DIR / "aura_pixar_walk_1798612492926.jpg",
}


def remove_white_background_floodfill(img: Image.Image) -> Image.Image:
    """Elimina el fondo blanco/gris claro exterior mediante BFS desde los bordes sin perforar la figura."""
    rgba = img.convert("RGBA")
    w, h = rgba.size
    px = rgba.load()

    def is_bg_pixel(r: int, g: int, b: int, y: int) -> bool:
        # Blanco puro o casi blanco de baja saturación
        mx = max(r, g, b)
        mn = min(r, g, b)
        sat = mx - mn
        if r >= 238 and g >= 238 and b >= 238 and sat <= 18:
            return True
        # Sombra gris neutra muy suave bajo los pies (tercio inferior)
        if y > int(h * 0.80) and mn >= 210 and sat <= 14:
            return True
        return False

    visited = bytearray(w * h)
    bg_mask = bytearray(w * h)
    q: deque[Tuple[int, int]] = deque()

    # Sembrar los 4 bordes exteriores
    for x in range(w):
        for y in (0, h - 1):
            idx = y * w + x
            if not visited[idx]:
                r, g, b, _ = px[x, y]
                if is_bg_pixel(r, g, b, y):
                    visited[idx] = 1
                    bg_mask[idx] = 1
                    q.append((x, y))
    for y in range(h):
        for x in (0, w - 1):
            idx = y * w + x
            if not visited[idx]:
                r, g, b, _ = px[x, y]
                if is_bg_pixel(r, g, b, y):
                    visited[idx] = 1
                    bg_mask[idx] = 1
                    q.append((x, y))

    # También sembrar huecos interiores obvios entre piernas o brazos (blanco puro #FCFCFC+)
    # revisando bloques muy claros en la zona baja (piernas) y media (entre brazos y cintura)
    for y in range(int(h * 0.40), int(h * 0.92)):
        for x in range(int(w * 0.25), int(w * 0.75)):
            idx = y * w + x
            if not visited[idx]:
                r, g, b, _ = px[x, y]
                if r >= 251 and g >= 251 and b >= 251:
                    visited[idx] = 1
                    bg_mask[idx] = 1
                    q.append((x, y))

    while q:
        x, y = q.popleft()
        for nx, ny in ((x - 1, y), (x + 1, y), (x, y - 1), (x, y + 1)):
            if 0 <= nx < w and 0 <= ny < h:
                nidx = ny * w + nx
                if not visited[nidx]:
                    r, g, b, _ = px[nx, ny]
                    if is_bg_pixel(r, g, b, ny):
                        visited[nidx] = 1
                        bg_mask[nidx] = 1
                        q.append((nx, ny))

    # Aplicar transparencia y suavizar 1px de borde eliminando halo blanco
    alpha_img = Image.new("L", (w, h), 255)
    apx = alpha_img.load()
    for y in range(h):
        row = y * w
        for x in range(w):
            if bg_mask[row + x]:
                apx[x, y] = 0

    # Ligero difuminado solo en los bordes para anti-aliasing limpio
    soft_alpha = alpha_img.filter(ImageFilter.GaussianBlur(radius=0.8))
    spx = soft_alpha.load()

    for y in range(h):
        row = y * w
        for x in range(w):
            if bg_mask[row + x]:
                px[x, y] = (0, 0, 0, 0)
            else:
                a = spx[x, y]
                r, g, b, _ = px[x, y]
                # Descontaminar pixeles semitransparentes mezclados con blanco de estudio
                if a < 245 and a > 20:
                    af = a / 255.0
                    nr = int(max(0, min(255, (r - 255 * (1.0 - af)) / af)))
                    ng = int(max(0, min(255, (g - 255 * (1.0 - af)) / af)))
                    nb = int(max(0, min(255, (b - 255 * (1.0 - af)) / af)))
                    px[x, y] = (nr, ng, nb, a)
                elif a <= 20:
                    px[x, y] = (0, 0, 0, 0)
                else:
                    px[x, y] = (r, g, b, 255)

    return rgba


def fit_to_canvas(rgba: Image.Image, target_w: int = 216, target_h: int = 276) -> Image.Image:
    """Recorta al personaje y lo centra apoyado en la misma línea base de pies."""
    bbox = rgba.getbbox()
    if not bbox:
        return Image.new("RGBA", (target_w, target_h), (0, 0, 0, 0))
    cropped = rgba.crop(bbox)
    cw, ch = cropped.size
    pad_x, pad_top, pad_bot = 10, 6, 4
    avail_w = target_w - pad_x * 2
    avail_h = target_h - pad_top - pad_bot
    ratio = min(avail_w / cw, avail_h / ch)
    nw = max(1, int(round(cw * ratio)))
    nh = max(1, int(round(ch * ratio)))
    resized = cropped.resize((nw, nh), Image.Resampling.LANCZOS)

    out = Image.new("RGBA", (target_w, target_h), (0, 0, 0, 0))
    ox = (target_w - nw) // 2
    oy = target_h - pad_bot - nh
    out.paste(resized, (ox, oy), resized)
    return out


def make_tk_crisp(rgba: Image.Image, threshold: int = 135) -> Image.Image:
    """Ajusta alfa nítido para Windows tkinter (-transparentcolor) sin halos oscuros."""
    out = rgba.copy()
    px = out.load()
    w, h = out.size
    for y in range(h):
        for x in range(w):
            r, g, b, a = px[x, y]
            if a < threshold:
                px[x, y] = (0, 0, 0, 0)
            else:
                px[x, y] = (r, g, b, 255)
    return out


def build_pixar_portrait_icon(idle_src: Image.Image, out_ico: Path, out_png: Path) -> None:
    """Crea un ícono circular nítido para Windows usando el rostro 3D Pixar de Aura."""
    rgba = remove_white_background_floodfill(idle_src)
    bbox = rgba.getbbox()
    if bbox:
        cropped = rgba.crop(bbox)
    else:
        cropped = rgba
    cw, ch = cropped.size
    # Encuadre de retrato (cabeza y hombros: top 52% de la figura)
    side = int(min(cw, ch * 0.56))
    cx = cw // 2
    crop_box = (max(0, cx - side // 2), 0, min(cw, cx + side // 2), min(ch, side))
    portrait = cropped.crop(crop_box).resize((440, 440), Image.Resampling.LANCZOS)

    icon = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    d = ImageDraw.Draw(icon)
    # Fondo elegante degradado azul noche + borde coral
    d.ellipse([18, 18, 494, 494], fill=(30, 41, 59, 255), outline=(244, 63, 94, 255), width=16)
    d.ellipse([38, 38, 474, 474], fill=(241, 245, 249, 255))

    mask = Image.new("L", (512, 512), 0)
    ImageDraw.Draw(mask).ellipse([38, 38, 474, 474], fill=255)

    layer = Image.new("RGBA", (512, 512), (0, 0, 0, 0))
    layer.paste(portrait, (36, 48), portrait)
    icon.paste(layer, (0, 0), mask)

    # Mini globo azul de correo en esquina inferior derecha
    bx, by = 406, 406
    d.ellipse([bx - 54, by - 54, bx + 54, by + 54], fill=(14, 165, 233, 255), outline=(255, 255, 255, 255), width=10)
    d.rectangle([bx - 26, by - 17, bx + 26, by + 17], fill=(255, 255, 255, 255))
    d.line([(bx - 26, by - 17), (bx, by + 4), (bx + 26, by - 17)], fill=(14, 165, 233, 255), width=7)

    icon.resize((256, 256), Image.Resampling.LANCZOS).save(out_png, format="PNG")
    icon.save(
        out_ico,
        format="ICO",
        sizes=[(16, 16), (24, 24), (32, 32), (48, 48), (64, 64), (128, 128), (256, 256)],
    )


def main() -> None:
    root = Path(__file__).resolve().parent.parent
    sprites_dir = root / "assets" / "sprites"
    tk_dir = root / "assets" / "sprites_tk"
    sprites_dir.mkdir(parents=True, exist_ok=True)
    tk_dir.mkdir(parents=True, exist_ok=True)

    for name, src_path in SOURCES.items():
        img = Image.open(src_path)
        cut = remove_white_background_floodfill(img)
        fitted = fit_to_canvas(cut, 216, 276)
        fitted.save(sprites_dir / f"aura_{name}.png", format="PNG", optimize=True)
        make_tk_crisp(fitted).save(tk_dir / f"aura_{name}.png", format="PNG", optimize=True)

        if name == "walk_right":
            mirrored = ImageOps.mirror(fitted)
            mirrored.save(sprites_dir / "aura_walk_left.png", format="PNG", optimize=True)
            make_tk_crisp(mirrored).save(tk_dir / "aura_walk_left.png", format="PNG", optimize=True)
        print(f"Procesado sprite: aura_{name}.png")

    build_pixar_portrait_icon(
        Image.open(SOURCES["idle"]),
        root / "assets" / "asistente_aura.ico",
        root / "assets" / "asistente_aura.png",
    )
    print("Icono 3D Pixar generado con éxito.")


if __name__ == "__main__":
    main()
