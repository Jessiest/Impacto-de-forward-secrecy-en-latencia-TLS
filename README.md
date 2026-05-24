# Impacto de *Forward Secrecy* en Latencia TLS

## ¿De qué trata este proyecto?

Este proyecto mide empíricamente el costo operativo (en términos de latencia) que introduce el uso de *forward secrecy* en el establecimiento de sesiones TLS. Se comparan dos configuraciones de cipher suite sobre TLS 1.2:

| Configuración | Cipher Suite | ¿Tiene Forward Secrecy? |
|---|---|---|
| `No_FS` | `AES128-SHA` | ❌ No |
| `With_FS` | `ECDHE-RSA-AES128-GCM-SHA256` | ✅ Sí |

El script Python (`RUN_Experimento.PY`) realiza **300 handshakes TLS** contra un servidor local levantado con OpenSSL, registra el tiempo de cada handshake en milisegundos y recolecta métricas del sistema (CPU, RAM, GPU). Los resultados se exportan a un archivo `.xlsx` con datos crudos y un resumen estadístico.

---

## Requisitos previos

### 1. Python 3.8 o superior
Descarga desde: https://www.python.org/downloads/

### 2. Librerías de Python
Instala las dependencias ejecutando en tu terminal:
```bash
pip install -r requirements.txt
```

### 3. OpenSSL instalado en el sistema
OpenSSL es necesario para levantar el servidor TLS local desde la terminal.

- **Windows:** Descarga el instalador desde https://slproweb.com/products/Win32OpenSSL.html  
  Selecciona la versión **Win64 OpenSSL** (la versión completa, no la "Light").  
  Durante la instalación, elige copiar las DLLs al directorio de OpenSSL.  
  Después de instalar, asegúrate de que `openssl` esté disponible en tu PATH (abre una nueva terminal y escribe `openssl version` para verificarlo).

- **Linux/macOS:** Generalmente ya viene instalado. Verifica con `openssl version`.

---

## Estructura del repositorio

```
├── RUN_Experimento.PY          # Script principal del benchmark
├── requirements.txt            # Librerías de Python requeridas
├── README.md                   # Este archivo
└── Results                     # Carpeta con resultados
```

Los archivos `cert.pem` y `key.pem` se generan en el **Paso 1** y no se incluyen en el repositorio.

---

## Tutorial completo para ejecutar el experimento

El experimento se corre en **dos fases separadas**: primero sin *forward secrecy* (`No_FS`) y luego con *forward secrecy* (`With_FS`). Cada fase requiere:
1. Generar/tener el certificado SSL.
2. Levantar el servidor OpenSSL en la terminal con el cipher correspondiente.
3. Ejecutar el script Python.

---

### PASO 1 — Generar el certificado SSL autofirmado

Este paso solo se hace **una vez**. El certificado permite que el servidor TLS local funcione.

Abre una terminal en la carpeta del proyecto y ejecuta:

```bash
openssl req -x509 -newkey rsa:2048 -keyout key.pem -out cert.pem -days 365 -nodes
```

Se te pedirá ingresar información para el certificado. Puedes llenar los campos como quieras o dejarlos en blanco (presiona Enter). Ejemplo de lo que verás:

```
Country Name (2 letter code) [XX]: MX
State or Province Name (full name) []: EdoMex
Locality Name (eg, city) [Default City]: Cuautitlan Izcalli
Organization Name (eg, company) [Default Company Ltd]: TEC
Organizational Unit Name (eg, section) []: IDM
Common Name (eg, your name or your server's hostname) []: alex
Email Address []: tucorreo@gmail.com
```

Esto genera dos archivos en tu carpeta: `cert.pem` y `key.pem`.

---

### FASE A — Experimento SIN Forward Secrecy (`No_FS`, cipher: `AES128-SHA`)

#### Paso 2A — Configurar el script Python para `No_FS`

Abre `RUN_Experimento.PY` y edita el diccionario `CIPHERS` para que quede así (descomenta `No_FS` y comenta `With_FS`):

```python
CIPHERS = {
    "No_FS": "AES128-SHA",
    #"With_FS": "ECDHE-RSA-AES128-GCM-SHA256"
}
```

Guarda el archivo.

#### Paso 3A — Levantar el servidor OpenSSL con cipher RSA (sin FS)

En una terminal, ejecuta:

```bash
openssl s_server -accept 4433 -cert cert.pem -key key.pem -tls1_2 -cipher AES128-SHA
```

Deberías ver algo similar a:
```
Using default temp DH parameters
ACCEPT
```

Eso significa que el servidor está activo y esperando conexiones. **Deja esta terminal abierta.**

#### Paso 4A — Ejecutar el script Python

Abre **una segunda terminal** (sin cerrar la del servidor) en la carpeta del proyecto y ejecuta:

```bash
python RUN_Experimento.PY
```

El script realizará 300 handshakes e irá imprimiendo el tiempo de cada uno. Al terminar, se generará el archivo:

```
tls_benchmark_results_FS300.xlsx
```

Una vez terminado, **detén el servidor** con `Ctrl + C` en la primera terminal.

---

### FASE B — Experimento CON Forward Secrecy (`With_FS`, cipher: `ECDHE-RSA-AES128-GCM-SHA256`)

#### Paso 2B — Configurar el script Python para `With_FS`

Abre `RUN_Experimento.PY` y edita el diccionario `CIPHERS` para que quede así (comenta `No_FS` y descomenta `With_FS`):

```python
CIPHERS = {
    #"No_FS": "AES128-SHA",
    "With_FS": "ECDHE-RSA-AES128-GCM-SHA256"
}
```

Guarda el archivo.

#### Paso 3B — Levantar el servidor OpenSSL con cipher ECDHE (con FS)

En una terminal, ejecuta:

```bash
openssl s_server -accept 4433 -cert cert.pem -key key.pem -tls1_2 -cipher ECDHE-RSA-AES128-GCM-SHA256
```

Deberías ver:
```
Using default temp DH parameters
ACCEPT
```

**Deja esta terminal abierta.**

#### Paso 4B — Ejecutar el script Python

En **una segunda terminal**, ejecuta:

```bash
python RUN_Experimento.PY
```

Al terminar se generará nuevamente `tls_benchmark_results_FS300.xlsx` (o puedes cambiar el nombre del archivo de salida en `OUTPUT_FILE` dentro del script para no sobreescribir el anterior).

---

## Resumen del flujo completo

```
[UNA VEZ] openssl req ... → genera cert.pem y key.pem

[FASE A - No FS]
  Terminal 1: openssl s_server ... -cipher AES128-SHA
  Terminal 2: python RUN_Experimento.PY   (con No_FS activo en el script)

[FASE B - Con FS]
  Terminal 1: openssl s_server ... -cipher ECDHE-RSA-AES128-GCM-SHA256
  Terminal 2: python RUN_Experimento.PY   (con With_FS activo en el script)
```

---

## Salida esperada

Al finalizar cada ejecución verás en consola un resumen como:

```
========= SUMMARY =========

Configuration: With_FS
  Samples OK      : 300
  Samples Failed  : 0
  Mean            : X.XXX ms
  Min             : X.XXX ms
  Max             : X.XXX ms
  Std Dev         : X.XXX ms
  Median          : X.XXX ms
```

Y se generará el archivo Excel con dos hojas:
- `raw_data`: los 300 registros individuales con tiempos y métricas del sistema.
- `summary`: estadísticas agregadas por configuración.

---

## Notas adicionales

- El script ignora errores de certificado (`CERT_NONE`) porque el certificado es autofirmado.
- Se fuerza TLS 1.2 tanto en el servidor como en el cliente.
- Si `GPUtil` no puede detectar tu GPU, las columnas de GPU quedarán como `None` (esto no afecta el experimento).
- Asegúrate de que el puerto `4433` esté libre antes de correr el servidor.
