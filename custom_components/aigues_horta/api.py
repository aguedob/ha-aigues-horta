"""Read-only client for the Aigües de l'Horta customer portal."""
import re
import logging
from datetime import date, timedelta
from urllib.parse import urljoin, urlsplit

import aiohttp

BASE = "https://www.aigueshorta.es"
HOME = "/group/aigues-de-l-horta/inicio"
CONSUMPTION = "/group/aigues-de-l-horta/mis-consumos"
TOKEN = re.compile(r"Liferay\.authToken\s*=\s*['\"]([^'\"]+)")
FORM = re.compile(r'<form\s+action="([^"]+)"[^>]*name="loginForm"', re.I)
CONTRACT = re.compile(r"mis-contratos/-/detail/(\d+)")
_LOGGER = logging.getLogger(__name__)


class PortalError(Exception):
    """The portal did not return usable data."""


class AuthenticationError(PortalError):
    """The portal did not establish a session."""


def decimal_es(value):
    if isinstance(value, (int, float)):
        return float(value)
    value = re.sub(r"[^0-9,\.\-]", "", str(value))
    if "," in value:
        value = value.replace(".", "").replace(",", ".")
    return float(value)


async def fetch(username, password):
    """Log in using a separate cookie jar, then read the latest daily records."""
    timeout = aiohttp.ClientTimeout(total=45)
    headers = {"User-Agent": "Mozilla/5.0", "Accept-Language": "es-ES,es;q=0.9"}
    async with aiohttp.ClientSession(timeout=timeout, headers=headers) as session:
        async with session.get(BASE + "/login") as response:
            response.raise_for_status()
            html = await response.text()
        match = FORM.search(html)
        if not match:
            raise PortalError("No se encontró el formulario de acceso")
        import html as html_lib
        action = urljoin(BASE, html_lib.unescape(match.group(1)))
        target = urlsplit(action)
        if target.scheme != "https" or target.hostname != "www.aigueshorta.es" or target.port not in (None, 443):
            raise PortalError("Destino de acceso inesperado")
        data = {"saveLastPath": "false", "redirect": "", "doActionAfterLogin": "false", "_CustomLoginPortlet_lastContract": "", "_CustomLoginPortlet_login": username, "_CustomLoginPortlet_password": password}
        async with session.post(action, data=data) as response:
            response.raise_for_status()
            await response.read()
        async with session.get(BASE + HOME) as response:
            response.raise_for_status()
            home = await response.text()
        contract = CONTRACT.search(home)
        token = TOKEN.search(home)
        if not contract:
            raise AuthenticationError("No se pudo acceder al contrato; comprueba el inicio de sesión")
        if not token:
            raise PortalError("No se encontró el token de sesión")
        async with session.get(BASE + CONSUMPTION) as response:
            response.raise_for_status()
            await response.read()
        today = date.today()
        params = {"p_p_id": "MisConsumos", "p_p_lifecycle": "2", "p_p_state": "normal", "p_p_mode": "view", "p_p_cacheability": "cacheLevelPage", "p_auth": token.group(1), "_MisConsumos_op": "buscarConsumosDiaria", "_MisConsumos_fechaInicio": (today - timedelta(days=45)).strftime("%d/%m/%Y"), "_MisConsumos_fechaFin": today.strftime("%d/%m/%Y"), "_MisConsumos_inicio": "0", "_MisConsumos_fin": "99"}
        async with session.get(BASE + CONSUMPTION, params=params, headers={"X-Requested-With": "XMLHttpRequest", "Referer": BASE + CONSUMPTION}) as response:
            response.raise_for_status()
            try:
                result = await response.json(content_type=None)
            except (ValueError, aiohttp.ContentTypeError) as err:
                raise PortalError("Respuesta de consumo inesperada") from err
        rows = result.get("consumos") if isinstance(result, dict) else None
        if not isinstance(rows, list) or not rows:
            raise PortalError("El portal no devolvió lecturas diarias")
        row = rows[0]
        invoices = None
        try:
            path = "/group/aigues-de-l-horta/mis-facturas"
            async with session.get(BASE + path) as response:
                response.raise_for_status()
                await response.read()
            invoice_params = {"p_p_id": "MisFacturas", "p_p_lifecycle": "2", "p_p_state": "normal", "p_p_mode": "view", "p_p_cacheability": "cacheLevelPage", "p_auth": token.group(1), "_MisFacturas_op": "loadFacturas", "_MisFacturas_numeroContrato": contract.group(1), "_MisFacturas_inicio": "0", "_MisFacturas_fin": "24", "_MisFacturas_numeroFacturaBusqueda": "", "_MisFacturas_estadoBusqueda": "", "_MisFacturas_fechaEmisionDesdeBusqueda": "", "_MisFacturas_fechaEmisionHastaBusqueda": "", "_MisFacturas_importeDesdeBusqueda": "", "_MisFacturas_importeHastaBusqueda": ""}
            async with session.get(BASE + path, params=invoice_params, headers={"X-Requested-With": "XMLHttpRequest", "Referer": BASE + path}) as response:
                response.raise_for_status()
                invoice_payload = await response.json(content_type=None)
            if not isinstance(invoice_payload, dict) or not isinstance(invoice_payload.get("facturas"), list):
                raise PortalError("Formato de facturas desconocido")
            invoices = [{"fecha_emision": item.get("fechaEmision"), "inicio": item.get("fechaInicio"), "fin": item.get("fechaFin"), "periodo": item.get("periodo"), "ano": item.get("anyo"), "importe": decimal_es(item["importeEuros"]), "estado": item.get("estado")} for item in invoice_payload["facturas"]]
        except (aiohttp.ClientError, TimeoutError, ValueError, TypeError, KeyError, PortalError) as err:
            _LOGGER.warning("No se pudieron consultar las facturas: %s", type(err).__name__)
        try:
            return {"contract": contract.group(1), "reading": decimal_es(row["lectura"]), "daily": decimal_es(row["consumo"]), "date": row.get("fechaConsumo"), "estimated": bool(row.get("lecturaEstimada", False)), "invoices": invoices}
        except (KeyError, ValueError, TypeError) as err:
            raise PortalError("Formato de lectura desconocido") from err
