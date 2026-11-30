"""Paint the Standard & Industrial cover as a full A4 PNG (EST-001 layout)."""

from __future__ import annotations

import os
from django.conf import settings
from PIL import Image, ImageDraw, ImageFont


A4_W = 1191  # 595.27pt at 2x
A4_H = 1684  # 841.89pt at 2x
YELLOW = (255, 210, 0)
NAVY = (10, 37, 64)
BLACK = (17, 17, 17)
WHITE = (255, 255, 255)


def _font(size, bold=False):
    names = []
    if bold:
        names += [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
            r"C:\Windows\Fonts\arialbd.ttf",
            r"C:\Windows\Fonts\calibrib.ttf",
        ]
    else:
        names += [
            "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
            "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
            r"C:\Windows\Fonts\arial.ttf",
            r"C:\Windows\Fonts\calibri.ttf",
        ]
    for path in names:
        if os.path.isfile(path):
            return ImageFont.truetype(path, size)
    return ImageFont.load_default()


def _text_w(font, text):
    if hasattr(font, "getlength"):
        return font.getlength(text)
    if hasattr(font, "getbbox"):
        box = font.getbbox(text)
        return box[2] - box[0]
    return font.getsize(text)[0]


def _wrap(text, font, max_width):
    text = (text or "").replace("\r", "").strip()
    if not text:
        return []
    lines = []
    for raw in text.split("\n"):
        words = raw.split()
        if not words:
            lines.append("")
            continue
        current = words[0]
        for word in words[1:]:
            trial = current + " " + word
            if _text_w(font, trial) <= max_width:
                current = trial
            else:
                lines.append(current)
                current = word
        lines.append(current)
    return lines


def _cover_fit(im, tw, th):
    im = im.convert("RGB")
    scale = max(tw / float(im.width), th / float(im.height))
    nw = max(1, int(round(im.width * scale)))
    nh = max(1, int(round(im.height * scale)))
    im = im.resize((nw, nh), Image.Resampling.LANCZOS if hasattr(Image, "Resampling") else Image.LANCZOS)
    left = max(0, (nw - tw) // 2)
    top = max(0, (nh - th) // 2)
    return im.crop((left, top, left + tw, top + th))


def _open_image(field_or_path):
    """Open a path or Django ImageField. Empty FieldFile must not raise."""
    if field_or_path is None:
        return None
    path = None
    if isinstance(field_or_path, (str, bytes, os.PathLike)):
        path = str(field_or_path)
    else:
        # Do not use hasattr(..., "path"): Django FieldFile.path raises ValueError
        # when no file is stored.
        name = ""
        try:
            name = field_or_path.name or ""
        except Exception:
            name = ""
        if not name:
            return None
        try:
            path = field_or_path.path
        except Exception:
            try:
                path = os.path.join(
                    str(settings.MEDIA_ROOT),
                    str(name).lstrip("/").replace("/", os.sep),
                )
            except Exception:
                return None
    if not path or not os.path.isfile(str(path)):
        return None
    try:
        return Image.open(path)
    except Exception:
        return None


def _static_cover_path():
    candidates = [
        settings.BASE_DIR / "static" / "quotation" / "proposal" / "cover_left.png",
        settings.BASE_DIR / "asert" / "quotation" / "proposal" / "cover_left.png",
        settings.BASE_DIR / "staticfiles" / "quotation" / "proposal" / "cover_left.png",
    ]
    for path in candidates:
        if os.path.isfile(path):
            return str(path)
    return None


def _draw_right(draw, x_right, y, lines, font, fill, line_gap):
    for line in lines:
        draw.text((x_right - _text_w(font, line), y), line, font=font, fill=fill)
        y += line_gap
    return y


def _draw_left(draw, x, y, lines, font, fill, line_gap):
    for line in lines:
        draw.text((x, y), line, font=font, fill=fill)
        y += line_gap
    return y


def _draw_right_labeled(draw, x_right, y, label, value, label_font, value_font, fill, line_gap):
    value = value or ""
    label_text = label
    total = _text_w(label_font, label_text) + _text_w(value_font, value)
    x = x_right - total
    draw.text((x, y), label_text, font=label_font, fill=fill)
    draw.text((x + _text_w(label_font, label_text), y), value, font=value_font, fill=fill)
    return y + line_gap


def quotation_reference_id(quotation, this_year):
    ctype = getattr(quotation, "consumer_type", "") or ""
    qno = getattr(quotation, "quotation_no", "") or quotation.pk
    if ctype == "Residential":
        return "DB/Res/{}/{}".format(qno, this_year)
    if ctype == "Commercial":
        return "DB/Comm/{}/{}".format(qno, this_year)
    if ctype == "Industrial":
        return "DB/Ind/{}/{}".format(qno, this_year)
    if ctype == "Government":
        return "DB/Gov/{}/{}".format(qno, this_year)
    return str(qno)


def _strip_leading_person_title(name):
    """Remove a leading Mr/Mrs/Ms (with optional period) from a name string."""
    import re

    text = (name or "").strip()
    return re.sub(
        r"^(?:mr|mrs|ms|miss)\.?\s+",
        "",
        text,
        count=1,
        flags=re.IGNORECASE,
    ).strip()


def consumer_display_name(quotation):
    """
    Cover / Bill-To name. Mr / Mrs / Ms only for Residential.
    Commercial, Industrial, and Government show the name without title.
    """
    name = (getattr(quotation, "consumer_name", "") or "").strip()
    ctype = (getattr(quotation, "consumer_type", "") or "").strip()
    title = (getattr(quotation, "title", "") or "").strip()
    if ctype == "Residential":
        if title:
            return "{} {}".format(title, name).strip()
        return name
    return _strip_leading_person_title(name)


def quotation_scan_password(quotation, year=None):
    from datetime import datetime

    if year is None:
        year = datetime.now().year
    name = (getattr(quotation, "consumer_name", "") or "").strip()
    letters = "".join(ch for ch in name.upper() if ch.isalpha())[:4]
    if len(letters) < 4:
        letters = (letters + "XXXX")[:4]
    return "{}{}".format(letters, year)


def build_quotation_scan_url(request, pk):
    from django.urls import reverse

    if request is not None:
        return request.build_absolute_uri(
            reverse("quotation:standard_industrial_scan", kwargs={"pk": pk})
        )
    base = os.environ.get("SITE_BASE_URL", "https://app.db-solar.co.in").rstrip("/")
    return "{}/quotation/{}/standard_industrial_scan/".format(base, pk)


def _make_white_transparent(img_rgb, threshold=235):
    img = img_rgb.convert("RGBA")
    pixels = img.load()
    for y in range(img.height):
        for x in range(img.width):
            r, g, b = pixels[x, y][:3]
            if r >= threshold and g >= threshold and b >= threshold:
                pixels[x, y] = (255, 255, 255, 0)
    return img


def _render_pdf417_bars_rgba(data, target_width, max_height=None):
    """Render compact PDF417 2D barcode with transparent background."""
    from pdf417gen import encode, render_image

    columns = 5 if len(data) > 120 else 4
    try:
        codes = encode(data, columns=columns)
    except Exception:
        codes = encode(data)

    img = render_image(
        codes,
        scale=1,
        ratio=3,
        padding=0,
        fg_color="#000000",
        bg_color="#FFFFFF",
    )

    target_width = max(60, int(target_width))
    scale = target_width / float(img.width)
    if max_height:
        max_height = max(20, int(max_height))
        scale = min(scale, max_height / float(img.height))
    new_w = max(1, int(round(img.width * scale)))
    new_h = max(1, int(round(img.height * scale)))
    img = img.resize(
        (new_w, new_h),
        Image.Resampling.LANCZOS if hasattr(Image, "Resampling") else Image.LANCZOS,
    )
    return _make_white_transparent(img)


def _cover_proposal_title_lines(quotation):
    """Cover heading from quotation project_type, e.g. Ground Mount PV Solar Proposal."""
    project_type = (getattr(quotation, "project_type", None) or "").strip()
    mapping = {
        "RoofTop": ("Roof Top Solar", "Proposal"),
        "Rooftop": ("Roof Top Solar", "Proposal"),
        "Ground Mount PV": ("Ground Mount PV Solar", "Proposal"),
        "Street Light": ("Street Light Solar", "Proposal"),
        "Water Pump": ("Water Pump Solar", "Proposal"),
        "Hi-Mas": ("Hi Mas Solar", "Proposal"),
        "Hi Mas": ("Hi Mas Solar", "Proposal"),
        "Other": ("Solar", "Proposal"),
    }
    if project_type in mapping:
        return mapping[project_type]
    if project_type.lower().replace("-", " ").replace("_", " ") in ("rooftop", "roof top"):
        return ("Roof Top Solar", "Proposal")
    if project_type:
        label = project_type.replace("Hi-Mas", "Hi Mas").strip()
        if not label.lower().endswith(" solar"):
            label = "{} Solar".format(label)
        return (label, "Proposal")
    return ("Roof Top Solar", "Proposal")


def _cover_by_and_contact(quotation):
    """Associate dropdown first; otherwise first representative."""
    associate = getattr(quotation, "assigned_associate", None)
    if associate is not None:
        name = (associate.get_full_name() or "").strip() or (associate.username or "")
        contact = ""
        try:
            profile = getattr(associate, "profile", None)
            if profile is not None:
                contact = (profile.phone or profile.workphone or "").strip()
        except Exception:
            pass
        if name:
            return name, contact

    by_name = getattr(quotation, "employee_name", "") or ""
    by_contact = ""
    try:
        reps = list(quotation.representatives.all())
        if reps:
            by_name = getattr(reps[0], "name", None) or by_name
            by_contact = getattr(reps[0], "contact", "") or ""
    except Exception:
        pass
    return by_name, by_contact


def render_proposal_cover_png(
    quotation, master, formatted_date, this_year, formatted_expiry_date=None, scan_url=None
):
    """
    Full A4 JPEG with equal white margins on all four sides.
    Left photo + yellow / navy / yellow like the Sample 2 edit preview.
    """
    import tempfile

    m = 0  # bleed to the JPEG edges; PDF places this image on full A4
    ox, oy = m, m
    inner_r = A4_W - m
    inner_b = A4_H - m
    cw, ch = inner_r - ox, inner_b - oy
    mid = ox + cw // 2

    canvas = Image.new("RGB", (A4_W, A4_H), WHITE)

    photo = None
    if master is not None:
        photo = _open_image(getattr(master, "proposal_cover_image", None))
    if photo is None:
        photo = _open_image(_static_cover_path())
    left_w = mid - ox
    if photo is not None:
        canvas.paste(_cover_fit(photo, left_w, ch), (ox, oy))
        photo.close()
    else:
        ImageDraw.Draw(canvas).rectangle((ox, oy, mid, inner_b), fill=(20, 60, 90))

    # Navy band: slightly lower and shorter than the previous 18%–50% band
    y1 = oy + int(ch * 0.24)
    y2 = y1 + int(ch * 0.20)
    draw = ImageDraw.Draw(canvas)
    draw.rectangle((mid, oy, inner_r, y1), fill=YELLOW)
    draw.rectangle((mid, y1, inner_r, y2), fill=NAVY)
    draw.rectangle((mid, y2, inner_r, inner_b), fill=YELLOW)

    pad = 28
    x_left = mid + pad
    x_right = inner_r - pad
    col_w = max(40, x_right - x_left)

    qid = quotation_reference_id(quotation, this_year)

    title_font = _font(42, bold=True)
    title_lines = _cover_proposal_title_lines(quotation)
    title_width = max(_text_w(title_font, line) for line in title_lines)
    if title_width > col_w - 10:
        title_font = _font(36, bold=True)
        title_width = max(_text_w(title_font, line) for line in title_lines)
    if title_width > col_w - 10:
        title_font = _font(30, bold=True)
        title_width = max(_text_w(title_font, line) for line in title_lines)
    ty = oy + 40
    for line in title_lines:
        draw.text((x_right - _text_w(title_font, line), ty), line, font=title_font, fill=BLACK)
        ty += 52

    try:
        barcode_width = int(title_width * 0.52)
        barcode_height = int(title_width * 0.16)
        barcode_img = _render_pdf417_bars_rgba(
            scan_url or str(qid),
            barcode_width,
            max_height=barcode_height,
        )
        bx = x_right - barcode_img.width
        by = ty + 8
        canvas.paste(barcode_img, (bx, by), barcode_img)
        label_font = _font(14)
        label_y = by + barcode_img.height + 3
        draw.text((x_right - _text_w(label_font, str(qid)), label_y), str(qid), font=label_font, fill=BLACK)
    except Exception:
        import logging

        logging.getLogger(__name__).exception("Sample 2 cover barcode placement failed")

    ny = y1 + 18
    logo = _open_image(getattr(master, "company_logo", None) if master else None)
    if logo is not None:
        logo = logo.convert("RGBA")
        max_h, max_w = 72, 200
        scale = min(max_w / float(logo.width), max_h / float(logo.height), 1.0)
        logo = logo.resize(
            (max(1, int(logo.width * scale)), max(1, int(logo.height * scale))),
            Image.Resampling.LANCZOS if hasattr(Image, "Resampling") else Image.LANCZOS,
        )
        bg = Image.new("RGB", (logo.width + 12, logo.height + 12), WHITE)
        if logo.mode == "RGBA":
            bg.paste(logo, (6, 6), logo)
        else:
            bg.paste(logo.convert("RGB"), (6, 6))
        canvas.paste(bg, (x_left, ny))
        ny += bg.height + 10
        logo.close()

    name_font = _font(31, bold=True)
    body_font = _font(20)
    label_font = _font(20, bold=True)
    company = (getattr(master, "company_name", None) or "Heramb Industries") if master else "Heramb Industries"
    company = company.upper()
    ny = _draw_left(draw, x_left, ny, _wrap(company, name_font, col_w), name_font, WHITE, 36)
    ny += 8
    address = ""
    if master is not None:
        address = (getattr(master, "from_address", None) or getattr(master, "address", None) or "").strip()
    if not address:
        address = (
            "Bhagya Banglow, Near Sant Eknath Rang Mandir,\n"
            "New Osman Pura, Chh. Sambhajinagar (MH) - 431001"
        )
    _draw_left(draw, x_left, ny, _wrap(address, body_font, col_w), body_font, WHITE, 26)

    consumer = consumer_display_name(quotation)
    addr1 = getattr(quotation, "consumer_address1", "") or ""
    addr2 = getattr(quotation, "consumer_address2", "") or ""
    consumer_addr = ",\n".join([line for line in (addr1, addr2) if line])
    consumer_mobile = getattr(quotation, "consumer_mobile", "") or ""

    ctype = getattr(quotation, "consumer_type", "") or ""

    by_name, by_contact = _cover_by_and_contact(quotation)

    expiry = formatted_expiry_date or formatted_date or ""

    cy = y2 + 22
    type_label = ctype or ""
    if type_label:
        card_h = 50
        card_box = (x_left, cy, x_right, cy + card_h)
        try:
            draw.rounded_rectangle(card_box, radius=12, fill=WHITE, outline=NAVY, width=3)
        except Exception:
            draw.rectangle(card_box, fill=WHITE, outline=NAVY, width=3)
        type_font = _font(24, bold=True)
        tw = _text_w(type_font, type_label)
        draw.text((x_left + max(10, (col_w - tw) / 2), cy + 10), type_label, font=type_font, fill=NAVY)
        cy += card_h + 14

    cy = _draw_right(draw, x_right, cy, _wrap(consumer, name_font, col_w), name_font, BLACK, 34)
    cy += 6
    cy = _draw_right(draw, x_right, cy, _wrap(consumer_addr, body_font, col_w), body_font, BLACK, 26)
    if consumer_mobile:
        cy += 4
        cy = _draw_right_labeled(draw, x_right, cy, "Mobile : ", consumer_mobile, label_font, body_font, BLACK, 26)
    cy += 12
    draw.line((x_left, cy, x_right, cy), fill=BLACK, width=2)
    cy += 16
    cy = _draw_right_labeled(draw, x_right, cy, "ID : ", str(qid), label_font, body_font, BLACK, 28)
    cy = _draw_right_labeled(draw, x_right, cy, "Date : ", str(formatted_date or ""), label_font, body_font, BLACK, 28)
    cy = _draw_right_labeled(draw, x_right, cy, "Expiry Date : ", str(expiry), label_font, body_font, BLACK, 28)
    cy = _draw_right_labeled(draw, x_right, cy, "By : ", str(by_name), label_font, body_font, BLACK, 28)
    if by_contact:
        _draw_right_labeled(draw, x_right, cy, "Contact : ", str(by_contact), label_font, body_font, BLACK, 28)

    fd, out_path = tempfile.mkstemp(prefix="dbsolar_cover_", suffix=".jpg")
    os.close(fd)
    canvas.convert("RGB").save(out_path, "JPEG", quality=90, dpi=(144, 144))
    return out_path.replace("\\", "/")


def render_proposal_cover_html_jpeg(full_jpeg_path):
    """A4 at 72 dpi (595x842 px) so xhtml2pdf cannot zoom the cover."""
    if not full_jpeg_path or not os.path.isfile(full_jpeg_path):
        return ""
    import tempfile

    im = Image.open(full_jpeg_path)
    fitted = im.resize(
        (595, 842),
        Image.Resampling.LANCZOS if hasattr(Image, "Resampling") else Image.LANCZOS,
    )
    im.close()
    fd, out_path = tempfile.mkstemp(prefix="dbsolar_cover_a4_", suffix=".jpg")
    os.close(fd)
    fitted.convert("RGB").save(out_path, "JPEG", quality=92, dpi=(72, 72))
    fitted.close()
    return out_path.replace("\\", "/")


def _jpeg_to_a4_pdf_bytes(jpeg_path):
    """Wrap a JPEG in a single A4 PDF page. Does not need ReportLab."""
    from io import BytesIO

    with Image.open(jpeg_path) as im:
        rgb = im.convert("RGB")
        buf = BytesIO()
        rgb.save(buf, format="JPEG", quality=92)
        img_w, img_h = rgb.size
    jpeg_data = buf.getvalue()

    page_w = 595.27
    page_h = 841.89
    content = "q {:.4f} 0 0 {:.4f} -1 -1 cm /Im0 Do Q\n".format(page_w + 2.0, page_h + 2.0)
    content_b = content.encode("latin1")

    def _obj(num, payload):
        return "{0} 0 obj\n".format(num).encode("latin1") + payload + b"\nendobj\n"

    objects = [
        _obj(1, b"<< /Type /Catalog /Pages 2 0 R >>"),
        _obj(2, b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>"),
        _obj(
            3,
            (
                "<< /Type /Page /Parent 2 0 R "
                "/MediaBox [0 0 {w:.2f} {h:.2f}] "
                "/CropBox [0 0 {w:.2f} {h:.2f}] "
                "/Resources << /XObject << /Im0 4 0 R >> >> "
                "/Contents 5 0 R >>"
            ).format(w=page_w, h=page_h).encode("latin1"),
        ),
        (
            b"4 0 obj\n"
            + (
                "<< /Type /XObject /Subtype /Image /Width {w} /Height {h} "
                "/ColorSpace /DeviceRGB /BitsPerComponent 8 /Filter /DCTDecode "
                "/Length {n} >>\nstream\n"
            ).format(w=img_w, h=img_h, n=len(jpeg_data)).encode("latin1")
            + jpeg_data
            + b"\nendstream\nendobj\n"
        ),
        _obj(
            5,
            b"<< /Length %d >>\nstream\n" % len(content_b) + content_b + b"endstream",
        ),
    ]

    header = b"%PDF-1.4\n%\xe2\xe3\xcf\xd3\n"
    offsets = []
    pos = len(header)
    for obj in objects:
        offsets.append(pos)
        pos += len(obj)
    xref_lines = ["xref", "0 {}".format(len(objects) + 1), "0000000000 65535 f "]
    for off in offsets:
        xref_lines.append("{:010d} 00000 n ".format(off))
    xref_b = "\n".join(xref_lines).encode("latin1") + b"\n"
    trailer = (
        "trailer\n<< /Size {size} /Root 1 0 R >>\nstartxref\n{sx}\n%%EOF\n"
    ).format(size=len(objects) + 1, sx=pos).encode("latin1")
    return header + b"".join(objects) + xref_b + trailer


def stamp_cover_on_pdf(jpeg_path, pdf_bytes):
    """Put the painted A4 cover as page 1. Keep every later page unchanged."""
    from io import BytesIO

    try:
        from pypdf import PdfReader, PdfWriter
    except ImportError:
        from PyPDF2 import PdfReader, PdfWriter

    if not jpeg_path or not os.path.isfile(jpeg_path) or not pdf_bytes:
        return pdf_bytes

    cover_pdf = None
    try:
        cover_pdf = _jpeg_to_a4_pdf_bytes(jpeg_path)
        PdfReader(BytesIO(cover_pdf)).pages[0]
    except Exception:
        cover_pdf = None
    if not cover_pdf:
        from reportlab.lib.pagesizes import A4
        from reportlab.lib.utils import ImageReader
        from reportlab.pdfgen import canvas as rl_canvas

        cover_buf = BytesIO()
        c = rl_canvas.Canvas(cover_buf, pagesize=A4)
        page_w, page_h = A4
        c.drawImage(
            ImageReader(jpeg_path),
            -1,
            -1,
            width=page_w + 2,
            height=page_h + 2,
            preserveAspectRatio=False,
            mask="auto",
        )
        c.save()
        cover_pdf = cover_buf.getvalue()

    writer = PdfWriter()
    writer.add_page(PdfReader(BytesIO(cover_pdf)).pages[0])
    rest = PdfReader(BytesIO(pdf_bytes))
    for page in rest.pages:
        writer.add_page(page)
    out = BytesIO()
    writer.write(out)
    return out.getvalue()


def render_cover_left_photo(master, width=298, height=842):
    """Portrait-crop the cover photo and save a temp JPEG. Empty string if unavailable."""
    import tempfile
    photo = None
    if master is not None:
        photo = _open_image(getattr(master, "proposal_cover_image", None))
    if photo is None:
        photo = _open_image(_static_cover_path())
    if photo is None:
        return ""
    fitted = _cover_fit(photo, int(width), int(height))
    photo.close()
    fd, out_path = tempfile.mkstemp(prefix="dbsolar_cover_left_", suffix=".jpg")
    os.close(fd)
    fitted.convert("RGB").save(out_path, "JPEG", quality=85, dpi=(72, 72))
    return out_path.replace("\\", "/")


PROPOSAL_ABOUT_MEDIA = "quotation/master/proposal_about.jpg"


def _uploaded_about_path():
    try:
        path = os.path.join(str(settings.MEDIA_ROOT), PROPOSAL_ABOUT_MEDIA.replace("/", os.sep))
    except Exception:
        return None
    return path if os.path.isfile(path) else None


def _static_about_path():
    candidates = [
        settings.BASE_DIR / "static" / "quotation" / "proposal" / "about_page.jpg",
        settings.BASE_DIR / "asert" / "quotation" / "proposal" / "about_page.jpg",
        settings.BASE_DIR / "staticfiles" / "quotation" / "proposal" / "about_page.jpg",
        settings.BASE_DIR / "static" / "quotation" / "proposal" / "about_hero.png",
    ]
    for path in candidates:
        if os.path.isfile(path):
            return str(path)
    return None


def render_about_photo(master=None):
    """About-page photo as temp JPEG for PDF (uploaded media or static default)."""
    import tempfile
    photo = _open_image(_uploaded_about_path())
    if photo is None:
        photo = _open_image(_static_about_path())
    if photo is None:
        return ""
    fitted = _cover_fit(photo, 1040, 480)
    photo.close()
    fd, out_path = tempfile.mkstemp(prefix="dbsolar_about_", suffix=".jpg")
    os.close(fd)
    fitted.convert("RGB").save(out_path, "JPEG", quality=85)
    return out_path.replace("\\", "/")


def about_image_public_url():
    if not _uploaded_about_path():
        return ""
    base = (getattr(settings, "MEDIA_URL", "/media/") or "/media/").rstrip("/")
    return "{}/{}".format(base, PROPOSAL_ABOUT_MEDIA)
