# Integracion Mamdani en navegacion industrial

Control hibrido:
- Navegacion hacia puntos de control mediante odometria.
- Correcciones angulares mediante motor Mamdani de 15 reglas.
- Un unico publicador de /cmd_vel.
- Seguridad frontal incorporada desde el Avance 2.

Prueba 1:
- 31 intervenciones Mamdani registradas.
- CP1 a CP6 visitados.
- Base alcanzada con error de 0.030 m.

Prueba 2:
- Mamdani activo durante el recorrido.
- Mision finalizada y base alcanzada.
- Error final de posicion: 0.029 m.
- Histéresis 0.35 / 0.50 m: 5 de 5 pruebas unitarias correctas.
- Giro de emergencia +1.20 rad/s: pendiente de activacion
  y observacion especifica en Gazebo.

Limitacion:
- Control hibrido, no seguimiento exclusivamente Mamdani.
- Los resultados de las diez misiones comparativas anteriores
  corresponden al navegador original.
