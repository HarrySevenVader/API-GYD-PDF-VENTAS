from __future__ import annotations

from datetime import datetime
from typing import Any

from pydantic import AliasChoices, BaseModel, ConfigDict, Field, field_validator, model_validator

CLIENT_FLAT_FIELDS = [
    "ID_Cliente",
    "id_cliente",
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


class ClientPayload(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="allow")

    id_cliente: str = Field(..., validation_alias=AliasChoices("ID_Cliente", "id_cliente"))
    nombre: str
    rut: str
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

    @field_validator("id_cliente", "nombre", "rut", mode="before")
    @classmethod
    def validate_required_text(cls, value: Any) -> str:
        if value is None:
            raise ValueError("This field is required")
        text = str(value).strip()
        if not text:
            raise ValueError("This field cannot be empty")
        return text


class SaleItem(BaseModel):
    model_config = ConfigDict(extra="allow")

    descripcion: str
    cantidad: float = Field(gt=0)
    precio_unitario: float = Field(ge=0)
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
        return round(self.cantidad * self.precio_unitario, 2)


class PdfGenerationRequest(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="allow")

    sale_id: str = Field(
        ...,
        validation_alias=AliasChoices("sale_id", "id_venta", "ID_Venta", "ID_VENTA"),
    )
    client: ClientPayload | None = Field(
        default=None,
        validation_alias=AliasChoices("client", "cliente"),
    )
    items: list[SaleItem] = Field(default_factory=list)
    notes: str | None = None
    orden_visual: str | None = None
    fecha_venta: str | None = None
    metodo_entrega: str | None = None
    observaciones: str | None = None
    total_final: str | float | None = None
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
    def hydrate_client_from_flat_payload(cls, value: Any) -> Any:
        if not isinstance(value, dict):
            return value

        data = dict(value)

        if "client" in data:
            return data

        if "cliente" in data:
            data["client"] = data["cliente"]
            return data

        client_payload = {
            key: data[key]
            for key in CLIENT_FLAT_FIELDS
            if key in data and data[key] not in (None, "")
        }

        if client_payload:
            data["client"] = client_payload

        return data

class PdfGenerationResponse(BaseModel):
    status: str = "success"
    sale_id: str
    file_name: str
    file_url: str
    generated_at: datetime