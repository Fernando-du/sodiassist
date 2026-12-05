import json
import os
from datetime import datetime
from typing import Any, Dict, List, Optional

LOG_PATH = "logs/trazas_agente.jsonl"


class ObservabilityTracer:
    def __init__(self, log_path: str = LOG_PATH):
        self.log_path = log_path
        os.makedirs(os.path.dirname(self.log_path), exist_ok=True)

    @staticmethod
    def _extraer_prioridad(plan_texto: str) -> str:
        for nivel in ("ALTA", "MEDIA", "BAJA"):
            if f"PRIORIDAD: {nivel}" in (plan_texto or "").upper():
                return nivel
        return "DESCONOCIDA"

    @staticmethod
    def _es_consistente(mensaje: str, plan_texto: str, tools_usadas: List[str]) -> bool:
        texto = (mensaje or "").lower()
        prioridad = ObservabilityTracer._extraer_prioridad(plan_texto)

        if any(k in texto for k in ("atrasado", "no ha llegado", "lavadora", "linea blanca", "línea blanca")):
            return prioridad == "ALTA"
        if any(k in texto for k in ("devolver", "cambio", "garantía", "garantia")):
            return prioridad in ("MEDIA", "ALTA") and (
                "consultar_pedido" in tools_usadas or "evaluar_elegibilidad_plazos" in tools_usadas
            )
        return prioridad != "DESCONOCIDA"

    def registrar_turno(
        self,
        thread_id: str,
        cliente_id: str,
        mensaje_usuario: str,
        plan_texto: str,
        respuesta_agente: str,
        latencia_total_s: float,
        espera_cuota_s: float = 0.0,
        tools_invocadas: Optional[List[str]] = None,
        hubo_error: bool = False,
        detalle_error: Optional[str] = None,
        resuelto_ok: Optional[bool] = None,
    ) -> Dict[str, Any]:
        tools_lista = tools_invocadas or []
        prioridad = self._extraer_prioridad(plan_texto)
        plan_fallback = "Consultar contexto, validar políticas y responder." in (plan_texto or "")
        consistente = self._es_consistente(mensaje_usuario, plan_texto, tools_lista)

        if resuelto_ok is None:
            resuelto_ok = (not hubo_error) and bool((respuesta_agente or "").strip())

        registro = {
            "timestamp": datetime.now().isoformat(timespec="seconds"),
            "thread_id": thread_id,
            "cliente_id": cliente_id,
            "prioridad_plan": prioridad,
            "plan_fallback": plan_fallback,
            "latencia_total_s": round(latencia_total_s, 3),
            "latencia_sin_espera_s": round(max(0.0, latencia_total_s - espera_cuota_s), 3),
            "espera_cuota_s": round(espera_cuota_s, 3),
            "num_tools": len(tools_lista),
            "tools_invocadas": tools_lista,
            "chars_input": len(mensaje_usuario or ""),
            "chars_output": len(respuesta_agente or ""),
            "hubo_error": hubo_error,
            "tasa_error": 1.0 if hubo_error else 0.0,
            "consistente": consistente,
            "resuelto_ok": resuelto_ok,
            "detalle_error": detalle_error,
            "mensaje_usuario": mensaje_usuario,
            "respuesta_preview": (respuesta_agente or "")[:240],
        }

        with open(self.log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(registro, ensure_ascii=False) + "\n")

        return registro