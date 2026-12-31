# Conducción VR

Simulador de conducción estereoscópico para teléfono Android en visor tipo Cardboard y mando Bluetooth. WebGL2, sin compilación.

Mundo abierto: una isla de 16,6 km de lado con unos 165 km de carreteras conectadas entre montaña, bosque, costa, pueblos y ciudad. El mapa se genera por trozos en un hilo aparte: solo existe en memoria lo que rodea al auto y se libera al alejarse.

```
npm start          # http://localhost:8080
npm test           # física, mapa y lentes (o por partes: node test/fisica.mjs red)
node test/navegador.cjs   # prueba integral (necesita playwright)
BT=<build-tools> PLAT=<android.jar> sh android/construir.sh   # APK
```

Choques: 64 nodos alrededor de la carrocería reciben fuerzas elastoplásticas a 240 Hz; de ahí salen el rebote, el giro y la abolladura, y con ella los daños de motor, suspensión, dirección, llantas, cristales y luces. Se acumulan durante la sesión; en pausa, "Estado del vehículo" los muestra y permite reparar.

| Control | Acción |
|---|---|
| RT / LT | Acelerar / frenar (analógicos); detenido, mantener LT da reversa |
| Girar el mando | Volante, con el sensor de movimiento del mando (app Android, Android 12 o posterior) |
| Stick izquierdo / derecho | Dirección / mirar |
| A, B, X, Y | Freno de mano, cámara, motor, tablero |
| LB / RB | Reversa y directa, o cambios en manual |
| Cruceta | Direccionales, faros, volver a la vía |
| Start / Select | Pausa / centrar la vista |

En el teléfono: tocar pausa o elige la opción que miras; mantener pulsado centra la vista. En PC: WASD, ratón y las teclas B, X, Y, Q, E, C y Esc.

## Estructura

- `src/vr` lentes, estéreo y seguimiento de cabeza
- `src/input` mando
- `src/physics` vehículo, contactos (`crash`), daños (`damage`) y objetos sueltos (`props`)
- `src/world` red de carreteras (`track`), generación por trozos (`gen`, `worker`), carga y descarga (`stream`), terreno, vegetación, ciudad, cielo
- `src/cars` autos, deformación en GPU (`deform`) y tráfico
- `src/ui`, `src/audio`, `src/core`, `src/main.js`
- `android` envoltorio nativo con el sensor de rotación

Créditos y licencias en [CREDITOS.md](CREDITOS.md).
