from __future__ import annotations

import re
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.pdfgen import canvas

from app.schemas.pdf import PdfGenerationRequest

COMPANY_NAME = "Optica GYD Limitada"
COMPANY_ADDRESS = "Agustinas # 681 of 1205, Santiago Centro, R.M"
COMPANY_CONTACT = "+56 9 7398 0408 / gyd.optica@gmail.com"
COMPANY_SOCIAL = "Instagram: @opticagyd_cl"

WARRANTY_LINES = [
    "Todas las compras cuentan con garantia de 3 meses, la cual consiste en cambio de armazon",
    "por fallas de fabrica y cambio de cristales por error de medida siempre y cuando sea",
    "comprobado en laboratorio tecnico. Conserve esta orden de trabajo para hacer valida su",
    "garantia. La garantia no aplica para los siguientes casos: mal uso, golpes o quiebre.",
]

TABLE_COLUMNS: list[tuple[str, str, float]] = [
    ("armazon", "Armazon", 31),
    ("cristal", "Cristal", 20),
    ("material_filtros", "Material / Filtros", 39),
    ("receta", "Receta", 30),
    ("esf", "Esf", 13),
    ("cil", "Cil", 13),
    ("eje", "Eje", 13),
    ("dp", "DP", 15),
]


def _sanitize_filename_fragment(value: str) -> str:
    sanitized = re.sub(r"[^A-Za-z0-9_-]+", "_", value.strip())
    sanitized = sanitized.strip("_")
    return sanitized or "document"


def _resolve_file_name(payload: PdfGenerationRequest) -> str:
    if payload.output_filename:
        base_name = payload.output_filename.removesuffix(".pdf")
        return f"{_sanitize_filename_fragment(base_name)}.pdf"

    timestamp = datetime.now(UTC).strftime("%Y%m%d_%H%M%S")
    sale_id_fragment = _sanitize_filename_fragment(payload.sale_id)
    return f"venta_{sale_id_fragment}_{timestamp}.pdf"


def _normalize_key(key: str) -> str:
    return re.sub(r"[^a-z0-9]", "", key.lower())


def _build_lookup(*sources: dict[str, Any]) -> dict[str, Any]:
    lookup: dict[str, Any] = {}

    def ingest(source: dict[str, Any]) -> None:
        for key, value in source.items():
            normalized = _normalize_key(key)

            if isinstance(value, dict):
                if normalized and normalized not in lookup:
                    lookup[normalized] = value
                ingest(value)
                continue

            if normalized and normalized not in lookup and value not in (None, ""):
                lookup[normalized] = value

    for source in sources:
        ingest(source)

    return lookup


def _lookup_value(lookup: dict[str, Any], *keys: str) -> Any:
    for key in keys:
        normalized = _normalize_key(key)
        if normalized in lookup:
            return lookup[normalized]
    return None


def _to_text(value: Any, default: str = "") -> str:
    if value is None:
        return default

    if isinstance(value, (list, tuple, set)):
        cleaned = [str(item).strip() for item in value if str(item).strip()]
        return ", ".join(cleaned) if cleaned else default

    if isinstance(value, dict):
        if "nombre" in value:
            named_value = str(value["nombre"]).strip()
            return named_value if named_value else default
        cleaned_dict = [str(item).strip() for item in value.values() if str(item).strip()]
        return ", ".join(cleaned_dict) if cleaned_dict else default

    text = str(value).strip()
    return text if text else default


def _format_currency(value: Any, default: str = "") -> str:
    if value in (None, ""):
        return default

    if isinstance(value, str):
        stripped = value.strip()
        if not stripped:
            return default
        if stripped.startswith("$"):
            return stripped
        try:
            value = float(stripped.replace(".", "").replace(",", "."))
        except ValueError:
            return f"${stripped}"

    if isinstance(value, (int, float)):
        return f"${value:,.0f}".replace(",", ".")

    return f"${value}"


def _safe_draw_text(
    pdf: canvas.Canvas,
    text: str,
    x: float,
    y: float,
    max_width: float,
    font_name: str = "Helvetica",
    font_size: int = 8,
) -> None:
    if not text:
        return

    draw_text = text
    while pdf.stringWidth(draw_text, font_name, font_size) > max_width and len(draw_text) > 4:
        draw_text = f"{draw_text[:-4]}..."

    pdf.setFont(font_name, font_size)
    pdf.drawString(x, y, draw_text)


def _draw_logo(
    pdf: canvas.Canvas,
    logo_path: Path,
    x: float,
    y: float,
    width: float,
    height: float,
) -> None:
    if logo_path.exists():
        pdf.drawImage(
            str(logo_path),
            x,
            y,
            width=width,
            height=height,
            preserveAspectRatio=True,
            mask="auto",
            anchor="sw",
        )
        return

    pdf.setLineWidth(0.4)
    pdf.rect(x, y, width, height)
    pdf.setFont("Helvetica-Bold", 8)
    pdf.drawCentredString(x + (width / 2), y + (height / 2), "LOGO")


def _load_context(payload: PdfGenerationRequest) -> dict[str, str]:
    client = payload.client
    extras = payload.model_extra or {}
    metadata = payload.metadata or {}
    lookup = _build_lookup(extras, metadata)

    items_total = sum(item.total for item in payload.items)

    context = {
        "orden_visual": _to_text(
            payload.orden_visual
            or _lookup_value(
                lookup,
                "orden_visual",
                "id_orden_visual",
                "order_visual",
                "Orden_Visual",
                "Orden",
            )
        ),
        "fecha_venta": _to_text(
            payload.fecha_venta
            or _lookup_value(lookup, "fecha_venta", "Fecha_Venta", "fecha", "created_at")
            or (payload.created_at.strftime("%d-%m-%Y") if payload.created_at else "")
        ),
        "metodo_entrega": _to_text(
            payload.metodo_entrega
            or _lookup_value(
                lookup,
                "metodo_entrega",
                "Metodo_Entrega",
                "tipo_entrega",
                "delivery_method",
            )
        ),
        "cliente_nombre": _to_text(
            client.nombre
            if client and client.nombre
            else _lookup_value(lookup, "Cliente", "nombre", "cliente_nombre")
        ),
        "cliente_rut": _to_text(
            client.rut
            if client and client.rut
            else _lookup_value(lookup, "rut", "cliente_rut", "Cliente_RUT")
        ),
        "cliente_fono": _to_text(
            client.telefono
            if client and client.telefono
            else _lookup_value(lookup, "telefono", "cliente_fono", "Cliente_Telefono")
        ),
        "cliente_direccion": _to_text(
            client.calle_nro
            if client and client.calle_nro
            else _lookup_value(lookup, "calle_nro", "direccion", "Cliente_Direccion")
        ),
        "cliente_region_comuna": _to_text(
            f"{client.region}, {client.comuna}"
            if client and (client.region or client.comuna)
            else _lookup_value(
                lookup,
                "region_comuna",
                "comuna_region",
                "Comuna",
                "Region",
                "Cliente_Comuna",
                "Cliente_Region",
            )
        ),
        "observaciones": _to_text(
            payload.observaciones
            or _lookup_value(lookup, "observaciones", "Observaciones", "obs", "notas")
            or payload.notes
        ),
        "armazon": _to_text(_lookup_value(lookup, "armazon", "marco", "Producto")),
        "cristal": _to_text(_lookup_value(lookup, "cristal", "tipo_cristal", "Tipo_Cristal")),
        "material_filtros": _to_text(
            _lookup_value(
                lookup,
                "material_filtros",
                "material",
                "filtro",
                "filtros",
                "Filtro_Cristal",
            )
        ),
        "receta": _to_text(
            _lookup_value(
                lookup,
                "receta",
                "receta_aplicada",
                "Receta_Aplicada",
                "Distancia_Focal",
            )
        ),
        "esf": _to_text(_lookup_value(lookup, "esf", "od_esf", "oi_esf")),
        "cil": _to_text(_lookup_value(lookup, "cil", "od_cil", "oi_cil")),
        "eje": _to_text(_lookup_value(lookup, "eje", "od_eje", "oi_eje")),
        "dp": _to_text(_lookup_value(lookup, "dp", "distancia_pupilar")),
        "total_final": _format_currency(
            payload.total_final
            if payload.total_final not in (None, "")
            else _lookup_value(
                lookup,
                "total_final",
                "Total_Final",
                "total",
                "monto_total",
                "Total",
            )
            or items_total,
            default="",
        ),
        "desp_nombre": _to_text(
            (client.contacto_despacho if client else None)
            or _lookup_value(lookup, "contacto_despacho", "nombre_despacho")
        ),
        "desp_rut": _to_text(
            (client.rut_despacho if client else None) or _lookup_value(lookup, "rut_despacho")
        ),
        "desp_fono": _to_text(
            (client.telef_despacho if client else None)
            or _lookup_value(lookup, "telef_despacho", "telefono_despacho")
        ),
        "desp_email": _to_text(
            (client.email_despacho if client else None) or _lookup_value(lookup, "email_despacho")
        ),
        "desp_direccion": _to_text(
            (client.calle_nro if client else None)
            or _lookup_value(lookup, "direccion_despacho", "calle_nro")
        ),
        "desp_region_comuna": _to_text(
            f"{client.region}, {client.comuna}"
            if client and (client.region or client.comuna)
            else _lookup_value(lookup, "desp_region_comuna", "region_comuna")
        ),
    }
    return context


def _build_item_row(item_data: dict[str, Any], context: dict[str, str]) -> dict[str, str]:
    item_lookup = _build_lookup(item_data)

    product_label = _to_text(_lookup_value(item_lookup, "Producto", "producto"))
    variation_label = _to_text(
        _lookup_value(item_lookup, "Variacion_Producto", "variacion_producto")
    )

    armazon_base = _to_text(_lookup_value(item_lookup, "armazon", "marco"))
    if not armazon_base:
        armazon_parts = [part for part in [product_label, variation_label] if part]
        armazon_base = " - ".join(armazon_parts)

    distancia_focal = _to_text(
        _lookup_value(item_lookup, "Distancia_Focal", "distancia_focal", "distanciafocal")
    )
    tipo_cristal = _to_text(_lookup_value(item_lookup, "Tipo_Cristal", "tipo_cristal", "cristal"))
    filtro_cristal = _to_text(
        _lookup_value(item_lookup, "Filtro_Cristal", "filtro_cristal", "material_filtros", "filtro")
    )

    receta_aplicada = _to_text(_lookup_value(item_lookup, "Receta_Aplicada", "receta_aplicada"))
    receta_value = receta_aplicada or distancia_focal

    od_esf = _to_text(_lookup_value(item_lookup, "OD_Esf", "od_esf"))
    oi_esf = _to_text(_lookup_value(item_lookup, "OI_Esf", "oi_esf"))
    od_cil = _to_text(_lookup_value(item_lookup, "OD_Cil", "od_cil"))
    oi_cil = _to_text(_lookup_value(item_lookup, "OI_Cil", "oi_cil"))
    od_eje = _to_text(_lookup_value(item_lookup, "OD_Eje", "od_eje"))
    oi_eje = _to_text(_lookup_value(item_lookup, "OI_Eje", "oi_eje"))

    esf_value = _to_text(_lookup_value(item_lookup, "esf"))
    cil_value = _to_text(_lookup_value(item_lookup, "cil"))
    eje_value = _to_text(_lookup_value(item_lookup, "eje"))

    def od_oi_pair(od_value: str, oi_value: str) -> str:
        pair_parts = []
        if od_value:
            pair_parts.append(f"OD {od_value}")
        if oi_value:
            pair_parts.append(f"OI {oi_value}")
        return " / ".join(pair_parts)

    if od_esf or oi_esf:
        esf_value = od_oi_pair(od_esf, oi_esf)
    if od_cil or oi_cil:
        cil_value = od_oi_pair(od_cil, oi_cil)
    if od_eje or oi_eje:
        eje_value = od_oi_pair(od_eje, oi_eje)

    dp_value = _to_text(_lookup_value(item_lookup, "DP", "dp", "distancia_pupilar"))

    return {
        "armazon": armazon_base or context["armazon"],
        "cristal": tipo_cristal or context["cristal"],
        "material_filtros": filtro_cristal or context["material_filtros"],
        "receta": receta_value or context["receta"],
        "esf": esf_value or context["esf"],
        "cil": cil_value or context["cil"],
        "eje": eje_value or context["eje"],
        "dp": dp_value or context["dp"],
    }


def _build_table_rows(
    payload: PdfGenerationRequest,
    context: dict[str, str],
) -> list[dict[str, str]]:
    if not payload.items:
        return [_build_item_row({}, context), _build_item_row({}, context)]

    rows: list[dict[str, str]] = []
    for item in payload.items:
        rows.append(_build_item_row(item.model_dump(exclude_none=True), context))
    return rows


def _estimate_order_block_height(row_count: int, include_total: bool) -> float:
    header_h = 24 * mm
    customer_h = 13 * mm
    table_header_h = 6 * mm
    row_h = 5.8 * mm
    obs_h = 7 * mm
    total_h = 7 * mm if include_total else 0
    footer_gap = 2.5 * mm
    return (
        header_h
        + customer_h
        + table_header_h
        + (row_count * row_h)
        + obs_h
        + total_h
        + footer_gap
    )


def _draw_order_header(
    pdf: canvas.Canvas,
    x: float,
    top: float,
    width: float,
    context: dict[str, str],
    logo_path: Path,
) -> float:
    header_h = 24 * mm
    bottom = top - header_h

    _draw_logo(pdf, logo_path, x + 2 * mm, top - 16 * mm, 24 * mm, 12 * mm)

    text_x = x + 30 * mm
    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawString(text_x, top - 4.5 * mm, COMPANY_NAME)
    pdf.setFont("Helvetica", 7)
    pdf.drawString(text_x, top - 8.8 * mm, COMPANY_ADDRESS)
    pdf.drawString(text_x, top - 12.4 * mm, COMPANY_CONTACT)
    pdf.drawString(text_x, top - 16 * mm, COMPANY_SOCIAL)

    right_x = x + width - 58 * mm
    pdf.setFillColorRGB(0.82, 0.08, 0.08)
    pdf.setFont("Helvetica-Bold", 10)
    pdf.drawString(right_x, top - 4.5 * mm, f"Orden de Trabajo {context['orden_visual']}")
    pdf.setFillColorRGB(0, 0, 0)
    pdf.setFont("Helvetica", 8)
    _safe_draw_text(pdf, f"Fecha: {context['fecha_venta']}", right_x, top - 8.8 * mm, 57 * mm)
    _safe_draw_text(
        pdf,
        f"Metodo de Entrega: {context['metodo_entrega']}",
        right_x,
        top - 13 * mm,
        57 * mm,
    )

    pdf.line(x, bottom, x + width, bottom)
    return bottom


def _draw_customer_section(
    pdf: canvas.Canvas,
    x: float,
    top: float,
    width: float,
    context: dict[str, str],
) -> float:
    left_x = x + 1.2 * mm
    left_value_x = x + 17 * mm
    right_x = x + width - 52 * mm
    right_value_x = right_x + 12 * mm

    y = top - 4.5 * mm
    pdf.setFont("Helvetica", 8)
    pdf.drawString(left_x, y, "Cliente:")
    _safe_draw_text(pdf, context["cliente_nombre"], left_value_x, y, 97 * mm)
    pdf.drawString(right_x, y, "RUT:")
    _safe_draw_text(pdf, context["cliente_rut"], right_value_x, y, 38 * mm)

    y -= 4.4 * mm
    pdf.drawString(left_x, y, "Direccion:")
    _safe_draw_text(pdf, context["cliente_direccion"], left_value_x, y, 97 * mm)
    pdf.drawString(right_x, y, "Fono:")
    _safe_draw_text(pdf, context["cliente_fono"], right_value_x, y, 38 * mm)

    y -= 4.4 * mm
    if context["cliente_region_comuna"]:
        pdf.drawString(left_x, y, "Region, Comuna:")
        _safe_draw_text(pdf, context["cliente_region_comuna"], left_value_x + 14 * mm, y, 83 * mm)

    bottom = top - 13 * mm
    pdf.line(x, bottom, x + width, bottom)
    return bottom


def _draw_dynamic_table(
    pdf: canvas.Canvas,
    x: float,
    top: float,
    width: float,
    rows: list[dict[str, str]],
    context: dict[str, str],
    include_total: bool,
) -> float:
    row_count = max(1, len(rows))
    header_h = 6 * mm
    row_h = 5.8 * mm
    body_h = row_count * row_h
    table_h = header_h + body_h

    table_bottom = top - table_h
    pdf.rect(x, table_bottom, width, table_h)
    pdf.line(x, top - header_h, x + width, top - header_h)

    cursor_x = x
    for _, _, col_w_mm in TABLE_COLUMNS[:-1]:
        cursor_x += col_w_mm * mm
        pdf.line(cursor_x, table_bottom, cursor_x, top)

    for row_index in range(1, row_count):
        line_y = top - header_h - row_index * row_h
        pdf.line(x, line_y, x + width, line_y)

    cursor_x = x
    for _, title, col_w_mm in TABLE_COLUMNS:
        col_w = col_w_mm * mm
        pdf.setFont("Helvetica-Bold", 8)
        pdf.drawCentredString(cursor_x + (col_w / 2), top - 4.2 * mm, title)
        cursor_x += col_w

    for row_index, row in enumerate(rows):
        text_y = top - header_h - ((row_index + 0.68) * row_h)
        cursor_x = x
        for key, _, col_w_mm in TABLE_COLUMNS:
            col_w = col_w_mm * mm
            _safe_draw_text(
                pdf,
                row.get(key, ""),
                cursor_x + 1.2 * mm,
                text_y,
                col_w - 2.4 * mm,
                font_size=7,
            )
            cursor_x += col_w

    obs_h = 7 * mm
    total_h = 7 * mm if include_total else 0
    lower_h = obs_h + total_h
    lower_bottom = table_bottom - lower_h
    pdf.rect(x, lower_bottom, width, lower_h)

    if include_total:
        pdf.line(x, table_bottom - obs_h, x + width, table_bottom - obs_h)
        split_x = x + width * 0.68
        pdf.line(split_x, table_bottom - obs_h, split_x, table_bottom)

        pdf.setFont("Helvetica", 8)
        pdf.drawString(x + 2 * mm, table_bottom - 4.8 * mm, "Observaciones:")
        _safe_draw_text(
            pdf,
            context["observaciones"],
            x + 28 * mm,
            table_bottom - 4.8 * mm,
            (width * 0.67) - 30 * mm,
            font_size=7,
        )

        pdf.setFont("Helvetica-Bold", 8.5)
        pdf.drawString(split_x + 2 * mm, table_bottom - 11.8 * mm, "Total:")
        _safe_draw_text(
            pdf,
            context["total_final"],
            split_x + 18 * mm,
            table_bottom - 11.8 * mm,
            (x + width - split_x) - 20 * mm,
            font_name="Helvetica-Bold",
            font_size=8.5,
        )
    else:
        pdf.setFont("Helvetica", 8)
        pdf.drawString(x + 2 * mm, table_bottom - 4.8 * mm, "Observaciones:")
        _safe_draw_text(
            pdf,
            context["observaciones"],
            x + 28 * mm,
            table_bottom - 4.8 * mm,
            width - 30 * mm,
            font_size=7,
        )

    return lower_bottom


def _draw_order_block(
    pdf: canvas.Canvas,
    x: float,
    top: float,
    width: float,
    context: dict[str, str],
    rows: list[dict[str, str]],
    include_total: bool,
    logo_path: Path,
) -> float:
    block_h = _estimate_order_block_height(len(rows), include_total)
    pdf.rect(x, top - block_h, width, block_h)

    header_bottom = _draw_order_header(pdf, x, top, width, context, logo_path)
    customer_bottom = _draw_customer_section(pdf, x, header_bottom, width, context)
    table_bottom = _draw_dynamic_table(
        pdf,
        x,
        customer_bottom,
        width,
        rows,
        context,
        include_total,
    )
    return table_bottom - 2.5 * mm


def _draw_warranty_box(pdf: canvas.Canvas, x: float, top: float, width: float) -> float:
    box_h = 23 * mm
    bottom = top - box_h
    pdf.rect(x, bottom, width, box_h)
    y = top - 4.2 * mm
    pdf.setFont("Helvetica", 7.4)
    for line in WARRANTY_LINES:
        pdf.drawString(x + 1.5 * mm, y, line)
        y -= 3.8 * mm
    return bottom


def _draw_shipping_box(
    pdf: canvas.Canvas,
    x: float,
    top: float,
    width: float,
    context: dict[str, str],
) -> float:
    box_h = 33 * mm
    bottom = top - box_h
    pdf.rect(x, bottom, width, box_h)

    title_h = 6 * mm
    pdf.line(x, top - title_h, x + width, top - title_h)
    pdf.setFont("Helvetica-Bold", 8.8)
    pdf.drawCentredString(
        x + (width / 2),
        top - 4.2 * mm,
        f"DATOS DE ENVIO: {context['metodo_entrega']}",
    )

    rows = [
        ("Nombre:", context["desp_nombre"]),
        ("RUT:", context["desp_rut"]),
        ("Telefono:", context["desp_fono"]),
        ("Email:", context["desp_email"]),
        ("Direccion:", context["desp_direccion"]),
        ("Comuna, Region:", context["desp_region_comuna"]),
    ]

    row_h = (box_h - title_h) / len(rows)
    current_y = top - title_h
    label_x = x + 1.4 * mm
    value_x = x + 33 * mm

    for index, (label, value) in enumerate(rows):
        if index > 0:
            pdf.line(x, current_y, x + width, current_y)
        pdf.setFont("Helvetica-Bold", 8.2)
        pdf.drawString(label_x, current_y - 4.3 * mm, label)
        _safe_draw_text(pdf, value, value_x, current_y - 4.3 * mm, width - 35 * mm, font_size=8)
        current_y -= row_h

    return bottom


def _draw_thanks_box(
    pdf: canvas.Canvas,
    x: float,
    top: float,
    width: float,
    logo_path: Path,
) -> float:
    box_h = 30 * mm
    bottom = top - box_h
    pdf.rect(x, bottom, width, box_h)

    _draw_logo(pdf, logo_path, x + 2 * mm, top - 20 * mm, 45 * mm, 18 * mm)
    pdf.setFont("Helvetica-Bold", 20)
    pdf.drawString(x + 55 * mm, top - 11 * mm, "MUCHAS GRACIAS")
    pdf.drawString(x + 55 * mm, top - 19 * mm, "POR SU COMPRA")

    footer_h = 5 * mm
    pdf.line(x, bottom + footer_h, x + width, bottom + footer_h)
    split_x = x + 48 * mm
    pdf.line(split_x, bottom, split_x, bottom + footer_h)
    pdf.setFont("Helvetica-Bold", 6.2)
    pdf.drawCentredString(x + 24 * mm, bottom + 1.4 * mm, "DATOS REMITENTE:")
    pdf.drawCentredString(
        split_x + (width - (split_x - x)) / 2,
        bottom + 1.4 * mm,
        "OPTICA GYD LIMITADA - 77.343.965-6 - AGUSTINAS 681 OF 1205 - +56973980408",
    )

    return bottom


def _draw_bottom_sections(
    pdf: canvas.Canvas,
    x: float,
    top: float,
    width: float,
    context: dict[str, str],
    logo_path: Path,
) -> float:
    bottom = _draw_warranty_box(pdf, x, top, width)
    bottom = _draw_shipping_box(pdf, x, bottom - 2 * mm, width, context)
    bottom = _draw_thanks_box(pdf, x, bottom - 2 * mm, width, logo_path)
    return bottom


def generate_sale_pdf(
    payload: PdfGenerationRequest,
    output_dir: Path,
    template_file: str | Path | None = None,
) -> Path:
    del template_file

    output_dir.mkdir(parents=True, exist_ok=True)
    file_name = _resolve_file_name(payload)
    file_path = output_dir / file_name

    document = canvas.Canvas(str(file_path), pagesize=A4)
    page_width, page_height = A4

    left = 12 * mm
    content_width = page_width - (24 * mm)
    logo_path = Path(__file__).resolve().parents[2] / "logo.png"

    context = _load_context(payload)
    rows = _build_table_rows(payload, context)
    row_count = len(rows)

    y = page_height - 8 * mm

    first_h = _estimate_order_block_height(row_count, include_total=False)
    if y - first_h < 10 * mm:
        document.showPage()
        y = page_height - 8 * mm
    y = _draw_order_block(
        document,
        left,
        y,
        content_width,
        context,
        rows,
        include_total=False,
        logo_path=logo_path,
    )

    y -= 2 * mm
    second_h = _estimate_order_block_height(row_count, include_total=True)
    if y - second_h < 20 * mm:
        document.showPage()
        y = page_height - 8 * mm
    y = _draw_order_block(
        document,
        left,
        y,
        content_width,
        context,
        rows,
        include_total=True,
        logo_path=logo_path,
    )

    y -= 2 * mm
    estimated_bottom_h = 90 * mm
    if y - estimated_bottom_h < 10 * mm:
        document.showPage()
        y = page_height - 8 * mm
    _draw_bottom_sections(document, left, y, content_width, context, logo_path)

    document.save()
    return file_path
