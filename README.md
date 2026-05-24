# Impacto-de-forward-secrecy-en-latencia-TLS
Comparación empírica de configuraciones TLS con y sin forward secrecy, evaluando diferencias en latencia y comportamiento observable.

## Descripción general

Este repositorio contiene un experimento para medir el costo operativo del establecimiento de conexiones TLS, con énfasis en el tiempo de handshake. El código ejecuta múltiples conexiones hacia un servidor TLS local, mide el tiempo requerido para completar el handshake y registra métricas del sistema como uso de CPU, memoria RAM y, si está disponible, GPU.

El objetivo principal es analizar cómo una configuración TLS específica impacta la latencia del handshake y generar datos experimentales que puedan ser procesados en tablas y figuras.

## Objetivo del experimento

El objetivo del experimento es medir de forma repetida el tiempo de handshake TLS bajo una configuración controlada. Para ello, el script realiza múltiples conexiones hacia un servidor local y registra el tiempo de cada handshake en milisegundos.

Además, se recolectan métricas del sistema antes y después de cada iteración, con el fin de observar el contexto computacional en el que se ejecutan las mediciones.

## Pregunta técnica

¿Cuál es el costo temporal del handshake TLS bajo una configuración específica de cipher suite y cómo se comporta este tiempo a través de múltiples iteraciones experimentales?

De forma complementaria, el experimento permite observar:

- La variación del tiempo de handshake entre iteraciones.
- El promedio, mínimo, máximo, mediana y desviación estándar del tiempo de handshake.
- El uso de CPU y RAM antes y después de cada medición.
- La posible disponibilidad de métricas de GPU en el sistema.