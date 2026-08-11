"""
bitacora_app.services.updater_service
──────────────────────────────────────
⚠️ PENDIENTE — FASE FUTURA, NO IMPLEMENTADO EN v6.0

Este módulo quedó pospuesto junto con el check de versión (celda A1)
y el envío de telemetría a Sheets, por la misma razón: se decidió
mantener v6.0 enfocado solo en la refactorización a POO + los
4 niveles de control por laboratorio, sin sumar complejidad de red
adicional hasta validar que la base nueva sea estable en las ~100 PCs.

Cuando se retome, la idea acordada es:

  1. Actualizador silencioso por chunks de 8KB (para no saturar
     discos mecánicos HDD durante la descarga).
  2. El binario nuevo se descarga a una ruta temporal, NUNCA
     reemplaza el .exe que está corriendo en ese momento.
  3. Reemplazo atómico vía un script .bat generado dinámicamente
     (ver deploy/update_apply.bat.template), que se ejecuta
     DESPUÉS de que la app actual cierra — evita el clásico error
     de "no se puede sobrescribir un .exe en uso".
  4. El check de si hay una versión nueva se reactivaría junto
     con el flag de versión en CONFIG_LABORATORIOS (o una hoja
     dedicada), que también quedó pospuesto.

No hay nada que programar aquí todavía — este archivo es
intencionalmente un recordatorio, no un stub funcional.
"""