from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, field_validator, model_validator

CLIENT_FLAT_FIELDS = [
    "ID_Cliente",
    "id_cliente",
    "Cliente",
    "cliente",
    "Cliente_nombre",
    "Cliente_RUT",
    "Cliente_Telefono",
    "Cliente_Email",
    "Cliente_Direccion",
    "Cliente_Comuna",
    "Cliente_Region",
    "nombre",
    "rut",
    "telefono",
    "email",
    "Region",
    "region",
    "Comuna",
    "comuna",
    "calle_nro",
    "referencia",
    "telef_despacho",
    "contacto_despacho",
    "rut_despacho",
    "email_despacho",
]

ITEMS_ALIAS_FIELDS = [
    "items",
    "Items",
    "detalle_lentes",
    "Detalle_Lentes",
    "Related Detalle_Lentes",
    "Related_Detalle_Lentes",
    "detalle_compras",
    "Detalle_Compras",
    "Related Detalle_Compras",
    "Related_Detalle_Compras",
]


class ClientPayload(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="allow")

    id_cliente: str | None = Field(
        default=None,
        validation_alias=AliasChoices("ID_Cliente", "id_cliente"),
    )
    nombre: str | None = None
    rut: str | None = None
    telefono: str | None = None
    email: str | None = None
    region: str | None = Field(default=None, validation_alias=AliasChoices("Region", "region"))
    comuna: str | None = Field(default=None, validation_alias=AliasChoices("Comuna", "comuna"))
    calle_nro: str | None = None
    referencia: str | None = None
    telef_despacho: str | None = None
    contacto_despacho: str | None = None
    rut_despacho: str | None = None
    email_despacho: str | None = None

    @field_validator(
        "id_cliente",
        "nombre",
        "rut",
        "telefono",
        "email",
        "region",
        "comuna",
        "calle_nro",
        "referencia",
        "telef_despacho",
        "contacto_despacho",
        "rut_despacho",
        "email_despacho",
        mode="before",
    )
    @classmethod
    def normalize_text_values(cls, value: Any) -> str | None:
        if value is None:
            return None
        text = str(value).strip()
        if not text:
            return None
        return text


class SaleItem(BaseModel):
    model_config = ConfigDict(extra="allow")

    descripcion: str | None = None
    cantidad: float | None = None
    precio_unitario: float | None = None
    sku: str | None = None
    armazon: str | None = None
    cristal: str | None = None
    material_filtros: str | None = None
    receta: str | None = None
    esf: str | None = None
    cil: str | None = None
    eje: str | None = None
    dp: str | None = None

    @property
    def total(self) -> float:
        quantity = self.cantidad if self.cantidad and self.cantidad > 0 else 1
        unit_price = (
            self.precio_unitario if self.precio_unitario and self.precio_unitario >= 0 else 0
        )
        return round(quantity * unit_price, 2)


class PdfGenerationRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="allow")

    sale_id: str = Field(
        ...,
        validation_alias=AliasChoices(
            "sale_id",
            "id_venta",
            "ID_Venta",
            "ID_VENTA",
            "Orden",
            "orden",
            "Orden_Visual",
            "orden_visual",
        ),
    )
    client: ClientPayload | None = Field(
        default=None,
        validation_alias=AliasChoices("client", "cliente"),
    )
    items: list[SaleItem] = Field(
        default_factory=list,
        validation_alias=AliasChoices(*ITEMS_ALIAS_FIELDS),
    )
    notes: str | None = Field(default=None, validation_alias=AliasChoices("notes", "Notes"))
    orden_visual: str | None = Field(
        default=None,
        validation_alias=AliasChoices("orden_visual", "Orden_Visual", "Orden"),
    )
    fecha_venta: str | None = Field(
        default=None,
        validation_alias=AliasChoices("fecha_venta", "Fecha_Venta", "Fecha"),
    )
    metodo_entrega: str | None = Field(
        default=None,
        validation_alias=AliasChoices("metodo_entrega", "Metodo_Entrega"),
    )
    observaciones: str | None = Field(
        default=None,
        validation_alias=AliasChoices("observaciones", "Observaciones", "obs"),
    )
    total_final: str | float | None = Field(
        default=None,
        validation_alias=AliasChoices("total_final", "Total_Final", "total", "Total"),
    )
    event_name: str | None = None
    generated_by: str | None = None
    created_at: datetime | None = None
    metadata: dict[str, Any] = Field(default_factory=dict)
    output_filename: str | None = None

    @field_validator("sale_id", mode="before")
    @classmethod
    def normalize_sale_id(cls, value: Any) -> str:
        if value is None:
            raise ValueError("sale_id is required")
        text = str(value).strip()
        if not text:
            raise ValueError("sale_id cannot be empty")
        return text

    @field_validator("output_filename", mode="before")
    @classmethod
    def normalize_output_filename(cls, value: Any) -> str | None:
        if value is None:
            return None
        text = str(value).strip()
        return text or None

    @model_validator(mode="before")
    @classmethod
    def hydrate_items_from_alternate_keys(cls, value: Any) -> Any:
        if not isinstance(value, dict):
            return value

        data = dict(value)
        if "items" in data and isinstance(data["items"], list):
            return data

        for alias_key in ITEMS_ALIAS_FIELDS:
            if alias_key in data and isinstance(data[alias_key], list):
                normalized_items: list[dict[str, Any]] = []
                for item in data[alias_key]:
                    if isinstance(item, dict):
                        normalized_items.append(item)
                    elif item is not None:
                        normalized_items.append({"descripcion": str(item)})
                data["items"] = normalized_items
                break

        return data

    @model_validator(mode="before")
    @classmethod
    def hydrate_client_from_flat_payload(cls, value: Any) -> Any:
        if not isinstance(value, dict):
            return value

        data = dict(value)

        if "client" in data and isinstance(data["client"], dict):
            return data

        if "cliente" in data and isinstance(data["cliente"], dict):
            data["client"] = data["cliente"]
            return data

        client_payload = {
            key: data[key]
            for key in CLIENT_FLAT_FIELDS
            if key in data and data[key] not in (None, "")
        }

        if client_payload:
            if (
                "Cliente" in data
                and isinstance(data["Cliente"], str)
                and "nombre" not in client_payload
            ):
                client_payload["nombre"] = data["Cliente"]
            data["client"] = client_payload

        return data


class PdfGenerationResponse(BaseModel):
    status: str = "success"
    sale_id: str
    file_name: str
    file_url: str
    generated_at: datetime