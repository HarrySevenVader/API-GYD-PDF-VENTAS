# API PDF GYD

API en FastAPI para recibir webhooks desde AppSheet y generar PDFs de ordenes de venta.

## Objetivo

- Recibir eventos por webhook cuando se crea o actualiza una venta.
- Validar datos de entrada.
- Generar un PDF con la informacion de la venta y cliente.
- Guardar el archivo en almacenamiento local.
- Responder con URL del PDF generado.

## Flujo esperado

1. AppSheet dispara un webhook HTTP.
2. Esta API recibe JSON por POST.
3. Se valida payload con Pydantic.
4. Se genera un PDF A4 con plantilla de orden de venta.
5. Se responde con metadatos y URL del archivo.

## Requisitos

- Python 3.12+

## Configuracion local

1. Crear entorno virtual:

```powershell
python -m venv .venv
```

2. Activar entorno virtual (PowerShell):

```powershell
.\.venv\Scripts\Activate.ps1
```

3. Instalar dependencias de desarrollo:

```powershell
pip install -r requirements-dev.txt
```

4. Crear variables de entorno:

```powershell
Copy-Item .env.example .env
```

## Ejecutar en local

```powershell
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

## Endpoints

- GET /api/v1/health
- POST /api/v1/sales/pdf
- GET /files/{nombre_archivo}
- GET /docs

## Plantilla PDF actual

- Formato A4 orientado a orden de trabajo de optica.
- Campos de datos quedan vacios cuando no se envian en el payload.
- La tabla de lentes usa filas dinamicas: cantidad de filas = cantidad de items enviados.
- Si no envias items, se genera una fila vacia para completar manualmente.
- Usa logo.png desde la raiz del proyecto en el encabezado y en el bloque de agradecimiento.

## Seguridad

El endpoint de generacion PDF exige header:

- x-api-key: valor definido en APP_API_KEY

## Ejemplo de request (formato plano compatible con AppSheet)

```json
{
  "id_venta": "V-1001",
  "ID_Cliente": "CL-001",
  "nombre": "Juan Perez",
  "rut": "11.111.111-1",
  "telefono": "+56912345678",
  "email": "juan@correo.cl",
  "Region": "Metropolitana",
  "Comuna": "Santiago",
  "calle_nro": "Alameda 1234",
  "referencia": "Oficina 5",
  "telef_despacho": "+56998765432",
  "contacto_despacho": "Maria Perez",
  "rut_despacho": "22.222.222-2",
  "email_despacho": "despacho@correo.cl",
  "items": [
    {
      "descripcion": "Lente monofocal",
      "cantidad": 1,
      "precio_unitario": 49990
    }
  ],
  "notes": "Entrega en 48 horas"
}
```

## Ejemplo con curl

```bash
curl -X POST http://127.0.0.1:8000/api/v1/sales/pdf \
  -H "Content-Type: application/json" \
  -H "x-api-key: local-dev-key" \
  -d '{
    "id_venta":"V-1001",
    "ID_Cliente":"CL-001",
    "nombre":"Juan Perez",
    "rut":"11.111.111-1"
  }'
```

## Configuracion AppSheet (HTTP webhook task)

- URL: https://TU-DOMINIO/api/v1/sales/pdf
- Method: POST
- Headers:
  - Content-Type: application/json
  - x-api-key: TU_API_KEY
- Body: template JSON con campos de la venta y cliente.

Nota para desarrollo local: AppSheet no puede llamar localhost directamente. Para pruebas locales usa un tunel publico (por ejemplo ngrok) y define APP_BASE_URL con esa URL.

Template listo para pegar en AppSheet:

- docs/appsheet-http-task-template.json

Campos recomendados para esta plantilla:

- orden_visual
- fecha_venta
- metodo_entrega
- armazon
- cristal
- material_filtros
- receta
- esf
- cil
- eje
- dp
- observaciones
- total_final

## Calidad y pruebas

```powershell
ruff check .
black --check .
pytest
```

## Nota para Render

El archivo render.yaml ya esta incluido para despliegue futuro.