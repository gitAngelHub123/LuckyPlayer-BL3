# Lucky Player 3 — Borderlands 3

**[English](#english) · [Español](#español)**

---

## English

A mod for **Borderlands 3** made with the [oak Python SDK](https://github.com/bl-sdk/oak-mod-manager).

### Features
- **Every boss drops a legendary:** its own legendary if the game gives it one, otherwise a random legendary. Always on top of the normal loot. Also works on early story bosses that the game treats as normal enemies (Shiv, in Covenant Pass).
- **Eridian Fabricator:** the alternate fire mode gives **5 legendaries for 50 eridium** (only legendary weapons). Standard mode glows purple and legendary mode glows orange.
- **Backpack +200 slots.**
- **Auto-pickup:** weapons, grenades, shields, artifacts and class mods within 3 m are picked up automatically. Mission items are never touched. Off by default; turn it on in the menu.
- **Speed multiplier:** 1x to 3x (default 2x).
- **Jump multiplier:** 1x to 3x (default 3x).
- **Mission XP multiplier:** 0.1x to 5x (default 5x).
- **General XP multiplier:** everything except missions (kills, etc.), 1x to 10x (default 1x).
- **Buttons:** add golden keys (1-100), diamond keys (1-50) and eridium (10-5000).
- **"Destrabar misión" (unstick mission) button:** for the mission you are tracking. Press it once to mark the pending objective as done; if the mission is still stuck, press it again to move to the next step.

All options are in the **Mods** menu on the main menu. Since v1.0.1 there is an **English menu**: use `LuckyPlayer3-EN.sdkmod` (or `LuckyPlayer3.sdkmod` for the Spanish menu). Install only one of them.

### Installation
1. Install the [oak SDK for Borderlands 3](https://bl-sdk.github.io/oak-mod-db/) (v1.11 or newer).
2. Copy `LuckyPlayer3-EN.sdkmod` (English menu) **or** `LuckyPlayer3.sdkmod` (Spanish menu) into the game's `sdk_mods` folder.
3. Start the game, open **Mods** on the main menu and enable **Lucky Player 3**.

**Linux / Steam Deck:** add this launch option in Steam:
```
WINEDLLOVERRIDES="dsound=n,b" %command%
```
With some Proton versions the game takes about 5 minutes to reach the main menu when the SDK is installed (a known Proton issue). **GE-Proton9-22** fixes it (about 1.5 minutes).

### Notes
- Recommended for offline / single-player.
- **Warning — stuck missions:** some story steps (especially transmissions/videos, or arriving at a place) can get stuck and stop showing the next objective. It seems more likely with a high speed multiplier, because you can get to places or skip triggers before the game expects it, and some of these bugs also happen in the unmodded game. If it happens: lower the speed, and use the **Destrabar misión** button in the mod menu. Only use it when the mission really is stuck.
- Works from the very start of a new game: nothing depends on progress (the Fabricator part only acts when you have one).
- Uninstall: delete `LuckyPlayer3.sdkmod`. The mod does not modify your save by itself, but anything you picked up stays in it. Without the mod the backpack goes back to its normal size; items above the limit stay, but you can't pick up more until you make room.

---

## Español

Mod para **Borderlands 3** hecho con el [SDK de Python oak](https://github.com/bl-sdk/oak-mod-manager).

### Qué hace
- **Cada jefe suelta una legendaria:** la suya propia si el juego le asigna una; si no, una legendaria al azar. Siempre además de su botín normal. También funciona con jefes de historia del principio que el juego trata como enemigos comunes (Pinchito, en el Paso del Pacto).
- **Fabricante eridiano:** el modo alternativo da **5 legendarias por 50 de eridio** (solo armas legendarias). El modo estándar brilla morado y el legendario naranja.
- **Mochila +200 espacios.**
- **Recogida automática:** armas, granadas, escudos, artefactos y mods de clase a menos de 3 m se recogen solos. Nunca toca objetos de misión. Viene apagada; se enciende en el menú.
- **Multiplicador de velocidad:** de 1x a 3x (viene en 2x).
- **Multiplicador de salto:** de 1x a 3x (viene en 3x).
- **Experiencia recibida por misión:** de 0,1x a 5x (viene en 5x).
- **Multiplicador de experiencia en general:** todo menos misiones (matar, etc.), de 1x a 10x (viene en 1x).
- **Botones:** añadir llaves doradas (1-100), llaves de diamante (1-50) y eridio (10-5000).
- **Botón "Destrabar misión":** actúa sobre la misión que estás siguiendo. Apriétalo una vez para marcar como hecho el objetivo pendiente; si la misión sigue pegada, apriétalo otra vez y pasa al paso siguiente.

Todo se ajusta desde **Mods** en el menú principal del juego.

### Instalación
1. Instala el [SDK oak para Borderlands 3](https://bl-sdk.github.io/oak-mod-db/) (v1.11 o superior).
2. Copia `LuckyPlayer3.sdkmod` en la carpeta `sdk_mods` del juego.
3. Abre el juego, entra a **Mods** en el menú principal y activa **Lucky Player 3**.

**Linux / Steam Deck:** agrega esta opción de lanzamiento en Steam:
```
WINEDLLOVERRIDES="dsound=n,b" %command%
```
Con algunas versiones de Proton el juego tarda unos 5 minutos en llegar al menú cuando el SDK está instalado (problema conocido de Proton). **GE-Proton9-22** lo soluciona (alrededor de 1,5 minutos).

### Notas
- Recomendado para jugar sin conexión / un jugador.
- **Aviso: misiones trabadas.** Algunas partes de la historia (sobre todo transmisiones o videos, o llegar a un lugar) pueden quedarse pegadas y no mostrar el objetivo siguiente. Parece pasar más con la velocidad alta, porque llegas a los lugares o te saltas zonas antes de lo que el juego espera; algunas de estas fallas también ocurren en el juego sin mods. Si te pasa: baja la velocidad y usa el botón **Destrabar misión** del menú del mod. Úsalo solo cuando la misión de verdad esté pegada.
- Funciona desde el inicio de una partida nueva: nada depende del avance (lo del Fabricante solo actúa cuando tienes uno).
- Desinstalar: borra `LuckyPlayer3.sdkmod`. El mod no modifica tu partida por sí mismo, pero lo que recojas se queda en ella. Sin el mod la mochila vuelve a su tamaño normal; lo que pase del límite se queda, pero no podrás recoger más hasta hacer espacio.

---

MIT License © 2026 Angel
