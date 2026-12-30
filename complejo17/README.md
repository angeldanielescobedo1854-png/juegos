# COMPLEJO N.º 17 — LAS INSTALACIONES

Terror psicológico en primera persona. Una residencia vacía desde 1979, una carta que te invita a volver y un recuento que no cuadra.
Hecho con Godot 4.5 y GDScript (renderizador *Compatibility*). Tiene dos finales.

## Jugar

- **Navegador:** abre `index.html` desde un servidor web (GitHub Pages sirve). No funciona con doble clic, porque los navegadores no cargan WebAssembly desde `file://`.
- **Local:** `python3 -m http.server` en esta carpeta y entra en `http://localhost:8000`.
- **Desde Godot:** abre `proyecto/project.godot`.

| Acción | Teclado y ratón | Mando |
|---|---|---|
| Moverse / mirar | WASD / ratón | palancas |
| Interactuar | E | LT |
| Usar lo que llevas en la mano (linterna) | F | RT |
| Correr | Mayús | clic de la palanca izquierda |
| Agacharse | Ctrl o C | B |
| Bolsa | Tab o I | LB |
| Menú | Esc o P | Start |

Si LT y RT salen al revés, se cambian en *Ajustes › Controles*, donde también se ve qué botón llega del mando.

En móvil: palanca a la izquierda, mirar a la derecha y botones que se pueden mover, escalar y atenuar en *Ajustes › Táctil*.

### Modo VR (visores en los que se mete el móvil)

*Ajustes › VR › Modo VR*. Divide la pantalla en dos vistas de borde curvo, una por ojo, con la corrección de lente de los visores tipo Cardboard, y la cabeza dirige la mirada con el giroscopio. *Separación de ojos* va de 55 a 75 mm (63 de fábrica).
Al entrar en la partida, mira al frente durante la cuenta atrás para calibrar. Para abrir el menú, mantén un dedo en la pantalla.
La cámara del juego está donde esté el móvil. En Android se sigue con la cámara trasera (ARCore): si tu cara está a 1,75 m y bajas a 1 m, la del juego baja a 1 m, y también se asoma si te asomas (hasta 60 cm, sin atravesar paredes). La altura de tu cara estando de pie se pone en *Ajustes › VR*. Hace falta un visor que no tape la cámara trasera, algo de luz, dar permiso de cámara y los «Servicios de Google Play para RA» (el juego ofrece instalarlos). Las imágenes no se guardan ni salen del móvil. Sin eso, y siempre en el navegador, la altura se calcula con el acelerómetro y es aproximada.
Al pasar de 45 cm por debajo de estar de pie cuentas como agachado (pasos más silenciosos, andar más lento, cabes por sitios bajos), y dejas de estarlo al volver a subir de 30 cm. Para caminar hace falta un mando o teclado conectado al móvil. En navegador, los sensores solo funcionan con `https`.

## Cómo está hecho (`proyecto/scripts`)

| Archivo | Qué hace |
|---|---|
| `plano.gd` | El edificio entero como datos: salas, puertas, luces, muebles y objetos |
| `constructor.gd`, `malla.gd`, `modelos.gd`, `materiales.gd` | Convierten el plano en geometría |
| `mundo.gd` | Montaje, visibilidad por salas y puertas, luces, niebla, calidad |
| `jugador.gd`, `tactil.gd` | Movimiento, cámara, linterna, manos, controles táctiles |
| `interactivo.gd`, `puerta.gd`, `ascensor.gd` | Objetos, puzles, puertas, montacargas |
| `director.gd`, `presencia.gd` | Director de tensión (30 sucesos) y la figura |
| `sonido.gd` | Ambientes, sonido espacial que se propaga por las puertas, voces, música |
| `mando.gd` | Gatillos del mando en todas sus variantes |
| `vr.gd` | Modo VR: cámaras de los dos ojos, sensores, calibración |
| `../addons/posicion_vr` | Posición real del móvil con ARCore (Java) y lo que añade al exportar |
| `partida.gd`, `ajustes.gd` | Guardado y configuración |
| `interfaz.gd`, `visor.gd`, `principal.gd` | Menús, inventario, examen de objetos, estados y finales |

La iluminación está horneada con una herramienta propia (`tools/hornear.cpp`). Tras cambiar `plano.gd`: `tools/luz.sh <godot> <carpeta temporal>`.

Exportar todo: `tools/exporta.sh <godot> <salida>` (para Android hacen falta el SDK con la plataforma 35, JDK 17 o posterior, conexión la primera vez para Gradle, y las variables `GODOT_ANDROID_KEYSTORE_RELEASE_*`).

## Pruebas

Un jugador automático recorre la partida andando, abriendo puertas y resolviendo los puzles:

```
godot --headless --fixed-fps 60 --path proyecto res://tools/prueba.tscn -- a   # final principal
godot --headless --fixed-fps 60 --path proyecto res://tools/prueba.tscn -- b   # final alternativo
godot --headless --fixed-fps 60 --path proyecto res://tools/prueba.tscn -- e   # los sucesos, uno a uno
godot --headless --fixed-fps 60 --path proyecto res://tools/prueba.tscn -- g   # guardar y cargar
godot --headless --fixed-fps 60 --path proyecto res://tools/prueba.tscn -- vr  # modo VR con sensores simulados
```

## Créditos

Modelos y texturas: Poly Haven (CC0). Tipografías: SIL Open Font License. Voces de megafonía: síntesis (ElevenLabs). Motor: Godot Engine (MIT).
Edificio, iluminación, documentos, efectos y música: hechos para este juego. Lugares y personas ficticios.
