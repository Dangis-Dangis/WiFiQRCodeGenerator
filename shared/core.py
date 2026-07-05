"""
Shared WiFi QR logic: Windows netsh helpers, QR generation, print PDF (ReportLab).
Used by the Streamlit web app and the desktop Tk build.
"""
from __future__ import annotations

import io
import os
import subprocess
import sys
import tempfile
from typing import Any

import qrcode
from PIL import Image, ImageDraw

try:
    from reportlab.lib.pagesizes import letter, landscape as landscape_page
    from reportlab.lib.units import inch
    from reportlab.pdfgen import canvas as pdf_canvas
    from reportlab.lib.utils import ImageReader
    from reportlab.pdfbase.pdfmetrics import stringWidth

    HAS_REPORTLAB = True
except ImportError:
    HAS_REPORTLAB = False

GRID_LAYOUTS: dict[int, tuple[int, int]] = {
    1: (1, 1),
    2: (1, 2),
    4: (2, 2),
    6: (2, 3),
    9: (3, 3),
}


def output_dir(base: str | None = None) -> str:
    """Default output folder: repo root when developing; folder of the .exe when frozen."""
    if base is not None:
        d = base
    elif getattr(sys, "frozen", False):
        d = os.path.dirname(sys.executable)
    else:
        shared_pkg = os.path.dirname(os.path.abspath(__file__))
        d = os.path.dirname(shared_pkg)
    out = os.path.join(d, "output")
    os.makedirs(out, exist_ok=True)
    return out


def get_wifi_profiles() -> list[str]:
    if sys.platform != "win32":
        return []
    try:
        result = subprocess.run(
            ["netsh", "wlan", "show", "profiles"],
            capture_output=True,
            text=True,
            timeout=5,
            creationflags=0x08000000,
        )
        profiles: list[str] = []
        for line in result.stdout.splitlines():
            if "All User Profile" in line:
                parts = line.split(":", 1)
                if len(parts) == 2:
                    name = parts[1].strip()
                    if name:
                        profiles.append(name)
        return sorted(set(profiles), key=str.lower)
    except Exception:
        return []


def get_current_ssid() -> str | None:
    if sys.platform != "win32":
        return None
    try:
        result = subprocess.run(
            ["netsh", "wlan", "show", "interfaces"],
            capture_output=True,
            text=True,
            timeout=5,
            creationflags=0x08000000,
        )
        for line in result.stdout.splitlines():
            parts = line.split(":", 1)
            if len(parts) == 2 and parts[0].strip() == "SSID":
                ssid = parts[1].strip()
                if ssid:
                    return ssid
        return None
    except Exception:
        return None


def get_profile_details(profile_name: str) -> dict[str, Any]:
    if sys.platform != "win32":
        return {"password": None, "security": "WPA", "hidden": False}
    try:
        result = subprocess.run(
            ["netsh", "wlan", "show", "profile", f"name={profile_name}", "key=clear"],
            capture_output=True,
            text=True,
            timeout=5,
            creationflags=0x08000000,
        )
        password = None
        security = "WPA"
        hidden = False
        for line in result.stdout.splitlines():
            parts = line.split(":", 1)
            if len(parts) != 2:
                continue
            key = parts[0].strip()
            val = parts[1].strip()
            if key == "Key Content":
                password = val
            elif key == "Authentication":
                auth = val.lower()
                if "wpa" in auth:
                    security = "WPA"
                elif "wep" in auth:
                    security = "WEP"
                elif "open" in auth:
                    security = "nopass"
            elif key == "Connection mode":
                if "manual" in val.lower():
                    hidden = True
        return {"password": password, "security": security, "hidden": hidden}
    except Exception:
        return {"password": None, "security": "WPA", "hidden": False}


def generate_wifi_string(
    ssid: str,
    password: str,
    security: str,
    hidden: bool,
) -> str:
    ssid = ssid.strip()
    if not ssid:
        raise ValueError("SSID cannot be empty")
    wifi_string = f"WIFI:T:{security};S:{ssid};P:{password};;"
    if hidden:
        wifi_string = wifi_string.replace(";;", ";H:true;;")
    return wifi_string


def create_qr_image(wifi_string: str) -> Image.Image:
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=10,
        border=4,
    )
    qr.add_data(wifi_string)
    qr.make(fit=True)
    return qr.make_image(fill_color="black", back_color="white").convert("RGB")


def generate_print_pdf(
    *,
    ssid: str,
    password: str,
    security: str,
    qr_image: Image.Image,
    settings: dict[str, Any],
    out_dir: str | None = None,
) -> str:
    if not HAS_REPORTLAB:
        raise RuntimeError("reportlab is required for PDF generation")

    copies = settings["copies"]
    is_landscape = settings["orientation"] == "landscape"
    cols, rows = GRID_LAYOUTS[copies]

    page_size = landscape_page(letter) if is_landscape else letter
    page_w, page_h = page_size
    margin = 0.5 * inch
    printable_w = page_w - 2 * margin
    printable_h = page_h - 2 * margin
    cell_w = printable_w / cols
    cell_h = printable_h / rows

    ssid_safe = "".join(ch if ch.isalnum() or ch in "-_ " else "_" for ch in ssid.strip()) or "wifi"
    od = out_dir or output_dir()
    tmp = tempfile.NamedTemporaryFile(
        suffix=".pdf",
        delete=False,
        dir=od,
        prefix=f"wifi_qr_print_{ssid_safe}_",
    )
    tmp_path = tmp.name
    tmp.close()

    c = pdf_canvas.Canvas(tmp_path, pagesize=page_size)

    img_buffer = io.BytesIO()
    qr_image.save(img_buffer, format="PNG")
    img_buffer.seek(0)
    qr_reader = ImageReader(img_buffer)

    cell_pad = 0.15 * inch
    avail_text_w = cell_w - 2 * cell_pad

    text_entries: list[tuple[str, str]] = []
    if settings["include_ssid"]:
        text_entries.append(("Network (SSID)", ssid.strip()))
    if settings["include_password"]:
        text_entries.append(("Password", password))
    if settings["include_security"]:
        sec = security
        sec_label = {"WPA": "WPA/WPA2", "WEP": "WEP", "nopass": "Open"}.get(sec, sec)
        text_entries.append(("Security", sec_label))

    label_font_size = 12
    value_max_size = 28
    if text_entries:
        for _, value in text_entries:
            w_at_1 = stringWidth(value, "Helvetica-Bold", 1)
            if w_at_1 > 0:
                value_max_size = min(value_max_size, avail_text_w / w_at_1)
        value_font_size = max(round(value_max_size), 12)
        label_font_size = max(round(value_font_size * 0.55), 9)
    else:
        value_font_size = 28

    line_spacing = 4
    text_block_height = (
        len(text_entries) * (label_font_size + value_font_size + line_spacing * 2) if text_entries else 0
    )

    instruction_text = settings.get("instruction_text", "")
    has_instruction = settings.get("include_instruction", False) and instruction_text
    instruction_max_size = 24
    if has_instruction:
        w_at_1 = stringWidth(instruction_text, "Helvetica-Bold", 1)
        if w_at_1 > 0:
            instruction_max_size = min(instruction_max_size, avail_text_w / w_at_1)
    instruction_font_size = max(round(instruction_max_size), 10)
    instruction_height = (instruction_font_size + 10) if has_instruction else 0

    if settings["cut_lines"]:
        c.saveState()
        c.setDash(3, 3)
        c.setStrokeColorRGB(0.7, 0.7, 0.7)
        grid_x = margin
        grid_y = page_h - margin - rows * cell_h
        c.rect(grid_x, grid_y, cols * cell_w, rows * cell_h, stroke=1, fill=0)
        for col in range(1, cols):
            lx = margin + col * cell_w
            c.line(lx, grid_y, lx, grid_y + rows * cell_h)
        for row in range(1, rows):
            ly = page_h - margin - row * cell_h
            c.line(grid_x, ly, grid_x + cols * cell_w, ly)
        c.restoreState()

    for row in range(rows):
        for col in range(cols):
            cx = margin + col * cell_w
            cy = page_h - margin - (row + 1) * cell_h

            avail_qr_h = cell_h - 2 * cell_pad - text_block_height - instruction_height
            avail_qr_w = cell_w - 2 * cell_pad
            qr_size = min(avail_qr_w, avail_qr_h)
            qr_size = max(qr_size, 0.5 * inch)

            if has_instruction:
                instr_y = cy + cell_h - cell_pad - instruction_font_size
                c.setFont("Helvetica-Bold", instruction_font_size)
                c.drawCentredString(cx + cell_w / 2, instr_y, instruction_text)

            qr_x = cx + (cell_w - qr_size) / 2
            qr_y = cy + cell_h - cell_pad - instruction_height - qr_size
            c.drawImage(qr_reader, qr_x, qr_y, width=qr_size, height=qr_size)

            if text_entries:
                text_x = cx + cell_w / 2
                text_y = qr_y - line_spacing - label_font_size
                for label, value in text_entries:
                    # Print-first labels: smaller caps + bold black (values stay large bold below).
                    c.setFont("Helvetica-Bold", label_font_size)
                    c.setFillColorRGB(0, 0, 0)
                    c.drawCentredString(text_x, text_y, label.upper())
                    text_y -= value_font_size + line_spacing
                    c.setFont("Helvetica-Bold", value_font_size)
                    c.setFillColorRGB(0, 0, 0)
                    c.drawCentredString(text_x, text_y, value)
                    text_y -= label_font_size + line_spacing

    c.save()
    return tmp_path


def open_file(path: str) -> None:
    if sys.platform == "win32":
        os.startfile(path)
    elif sys.platform == "darwin":
        subprocess.run(["open", path], check=False)
    else:
        subprocess.run(["xdg-open", path], check=False)


def send_to_printer(path: str) -> None:
    if sys.platform == "win32":
        os.startfile(path, "print")
    elif sys.platform == "darwin":
        subprocess.run(["lpr", path], check=False)
    else:
        subprocess.run(["lpr", path], check=False)


def render_print_preview_thumbnail(
    copies: int,
    orientation: str,
    include_ssid: bool,
    include_password: bool,
    include_security: bool,
    include_instruction: bool,
    cut_lines: bool,
    size: tuple[int, int] = (200, 260),
) -> Image.Image:
    """Small PIL preview mimicking the Tk canvas layout preview."""
    cw, ch = size
    img = Image.new("RGB", (cw, ch), "white")
    draw = ImageDraw.Draw(img)
    pad = 8
    cols, rows = GRID_LAYOUTS[copies]
    is_landscape = orientation == "landscape"

    if is_landscape:
        pw = cw - 2 * pad
        ph = int(pw * 8.5 / 11)
        px = pad
        py = pad + (ch - 2 * pad - ph) // 2
    else:
        ph = ch - 2 * pad
        pw = int(ph * 8.5 / 11)
        px = pad + (cw - 2 * pad - pw) // 2
        py = pad

    draw.rectangle([px, py, px + pw, py + ph], outline=(153, 153, 153), width=1)

    cell_gap = 3
    cell_w = (pw - cell_gap * (cols + 1)) / cols
    cell_h = (ph - cell_gap * (rows + 1)) / rows

    has_text = include_ssid or include_password or include_security
    has_instruction = include_instruction

    if cut_lines:
        gx1 = px + cell_gap
        gy1 = py + cell_gap
        gx2 = gx1 + cols * cell_w + (cols - 1) * cell_gap
        gy2 = gy1 + rows * cell_h + (rows - 1) * cell_gap
        draw.rectangle([gx1, gy1, gx2, gy2], outline=(170, 170, 170), width=1)
        for c in range(1, cols):
            lx = gx1 + c * (cell_w + cell_gap) - cell_gap / 2
            draw.line([(lx, gy1), (lx, gy2)], fill=(170, 170, 170), width=1)
        for r in range(1, rows):
            ly = gy1 + r * (cell_h + cell_gap) - cell_gap / 2
            draw.line([(gx1, ly), (gx2, ly)], fill=(170, 170, 170), width=1)

    for r in range(rows):
        for c in range(cols):
            x1 = px + cell_gap * (c + 1) + cell_w * c
            y1 = py + cell_gap * (r + 1) + cell_h * r
            y2 = y1 + cell_h

            top_off = cell_h * (0.15 if has_instruction else 0.08)
            shrink = 0.08 if has_instruction else 0.0
            qr_sz = min(
                cell_w * 0.7,
                cell_h * max(0.55 - shrink if has_text else 0.7 - shrink, 0.35),
            )
            qr_x = x1 + (cell_w - qr_sz) / 2
            qr_y = y1 + top_off

            if has_instruction:
                iy = y1 + cell_h * 0.06
                iw = qr_sz * 0.8
                ix = x1 + (cell_w - iw) / 2
                if iy + 2 < qr_y:
                    draw.line([(ix, iy), (ix + iw, iy)], fill=(153, 153, 153), width=1)

            draw.rectangle(
                [qr_x, qr_y, qr_x + qr_sz, qr_y + qr_sz],
                fill=(221, 221, 221),
                outline=(187, 187, 187),
            )

            if has_text:
                ty = qr_y + qr_sz + cell_h * 0.06
                lw = qr_sz * 0.6
                lx = x1 + (cell_w - lw) / 2
                n_lines = sum([include_ssid, include_password, include_security])
                for i in range(n_lines):
                    ly = ty + i * (cell_h * 0.07 + 1.5)
                    if ly + 1.5 < y2:
                        draw.line([(lx, ly), (lx + lw, ly)], fill=(187, 187, 187), width=1)

    return img
