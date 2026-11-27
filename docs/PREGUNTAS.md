# Preguntas técnicas de entrevista

Diez preguntas que pueden surgir al presentar este proyecto, con respuestas cortas y honestas.

---

**1. ¿Qué pasa si el flujo de Power Automate se ejecuta dos veces con el mismo evento?**

El header `Idempotency-Key` lleva el `evento_id` del CRM, que es un UUID único por evento.
El ERP guarda esa clave en la tabla `idempotency_keys`; si llega una segunda petición con
la misma clave, devuelve la respuesta original guardada sin crear otro pedido.
En el log aparece `resultado: idempotente` para que quede evidencia del reintento.

---

**2. ¿Cuándo usas RPA y cuándo API?**

API cuando el sistema destino lo expone: es más confiable, más rápido y no depende
de que la interfaz no cambie. RPA cuando el sistema no tiene API y no puedes modificarlo
(ERP legacy, sistemas de gobierno, software de terceros sin contrato de integración).
El costo de mantenimiento del RPA es mayor porque un cambio en la pantalla rompe el flujo.

---

**3. ¿Cómo manejas las credenciales en Power Automate?**

Nunca se pegan directo en una acción. La API key va en una variable de entorno de tipo
secreto dentro de la Solución; Power Automate la almacena cifrada y no la muestra en el
historial de ejecución. Las credenciales del ERP legacy para el RPA van como variables
de entrada del flujo de escritorio, no como texto literal en las acciones.

---

**4. ¿Cuál es la diferencia entre un flujo automatizado, uno instantáneo y uno programado?**

- **Automatizado:** se dispara por un evento externo (nueva fila en Excel, HTTP POST, correo recibido). Los flujos 1 y 2 son de este tipo.
- **Instantáneo:** lo lanza un humano manualmente (botón en la app móvil, Teams, SharePoint). Útil para aprobar algo puntual.
- **Programado:** corre en una hora fija (recurrencia). Los flujos 3 y 4 son de este tipo: diario a las 9AM y semanal los lunes.

---

**5. ¿Por qué usaste HMAC en el webhook y no solo la URL secreta?**

La URL del webhook de Power Automate es larga pero no es un secreto real: si alguien
la intercepta puede mandar eventos falsos. HMAC firma el body completo con un secreto
que solo conocen el CRM y el flujo. Power Automate puede verificar la firma en una
condición al inicio del flujo y rechazar peticiones que no vengan del CRM real.

---

**6. ¿Qué es un Ámbito (Scope) en Power Automate y para qué lo usaste?**

Es un contenedor que agrupa acciones. Sirve para hacer try/catch: el primer Ámbito
tiene el proceso normal; el segundo se configura para ejecutar solo cuando el primero
falla (`Configurar ejecución después de → Ha producido un error`). Así el flujo
no queda en estado de error silencioso: siempre manda una alerta a sistemas.

---

**7. ¿Cómo evitas que el flujo de seguimiento de cotizaciones envíe correos duplicados?**

La columna `procesado` en el Excel. Cuando el flujo de oportunidad ganada termina,
marca la fila como `Sí`. El flujo de seguimiento filtra con `procesado eq 'No'`,
así solo procesa eventos nuevos. El mismo patrón aplica al flujo RPA.

---

**8. ¿Qué limitaciones tiene el Camino B comparado con el Camino A?**

El Camino B tiene latencia: Power Automate revisa el Excel cada 1 minuto, así que
el evento puede tardar hasta un minuto en procesarse. El Camino A es casi en tiempo real.
Además, si dos eventos se escriben en el Excel en el mismo segundo, puede haber una
condición de carrera. Para un volumen bajo (demo, pyme pequeña) el Camino B es
suficiente; para volumen alto o tiempo real se necesita el Camino A con plan premium.

---

**9. ¿Cómo expondrías el ERP local a Power Automate en la nube en un entorno real?**

Para la demo uso un túnel (cloudflared o ngrok) que crea una URL pública temporal.
En producción eso se reemplaza por una API Management en Azure, una VPN site-to-site,
o desplegando la API directamente en un App Service de Azure. El túnel solo sirve
para desarrollo y demos; no es apropiado para producción por falta de SLA y seguridad.

---

**10. Si el gerente no responde la aprobación de descuento, ¿qué pasa?**

El conector de Aprobaciones tiene un timeout configurable. Si vence sin respuesta
puedes: (a) escalar a otro aprobador, (b) auto-rechazar para proteger el margen,
o (c) mandar un recordatorio. En este proyecto configuré un recordatorio por correo
a las 24 horas y auto-rechazo a las 48 horas, para que ninguna cotización quede
bloqueada indefinidamente esperando una aprobación.
