# Historial de cambios · iCON Platform Nano Air para FL Studio / Changelog · iCON Platform Nano Air for FL Studio

Lo más nuevo va arriba. / Newest first.

## v1.2.4 (2026-12)

- **La rueda avanza con la Playlist vacía / The wheel moves on with an empty Playlist.** Sin clips en la Playlist, FL dice que la canción mide 0 y la rueda siempre caía en el mismo lugar cerca del inicio. Ahora lee la posición real y avanza de línea en línea. / With no clips in the Playlist, FL says the song is 0 long and the wheel always landed on the same spot near the start. Now it reads the real position and moves on line by line.
- **Más rápido si giras rápido / Further when you turn fast.** En la Playlist, un giro lento o normal avanza una línea del imán, uno rápido 2 y uno muy rápido 3. / In the Playlist, a slow or normal turn moves one magnet line, a fast one 2 and a very fast one 3.
- **Mixer de una en una / Mixer one by one.** En modo Mixer, y sin modo con la ventana del Mixer de FL activa, la rueda cambia de pista de una en una aunque la gires rápido (`NanoMixerMaxStep`). En Channel y Pattern, máximo 2 por paso (`NanoWheelMaxStep`). / In Mixer mode, and with no mode while FL's Mixer window is focused, the wheel changes tracks one at a time even when you turn it fast (`NanoMixerMaxStep`). In Channel and Pattern, at most 2 per step (`NanoWheelMaxStep`).
- `dev/flsim.py`: 187 pruebas. / 187 checks.

## v1.2.3 (2026-12)

- **Grupos de 8 en 8 / Groups of 8.** Los cuadros siempre muestran 1-8, 9-16, 17-24…; en el último grupo, los cuadros después de la última pista se quedan vacíos y sus perillas, Select y Flip no hacen nada. `<<8` / `8>>` cambian de grupo y dan la vuelta (del último a 1-8 y al revés). / The squares always show 1-8, 9-16, 17-24…; in the last group, the squares after the last track stay empty and their knobs, Select and Flip do nothing. `<<8` / `8>>` change group and wrap around (from the last to 1-8 and back).
- **El Master en el cuadro 1 / The Master on square 1.** Al seleccionar el Master, los cuadros van a 1-8 y el cuadro 1 muestra `>Mastr<` con su volumen; la perilla 1 no hace nada mientras tanto. / When you select the Master, the squares go to 1-8 and square 1 shows `>Mastr<` with its volume; knob 1 does nothing meanwhile.
- **Sin canal falso / No fake channel.** En modo Mixer la rueda se salta la selección vacía que FL pone entre la última pista y el Master (la del aviso "Invalid mixer track nr 501"). Si FL se queda un momento sin pista válida, el fader y la pantalla siguen con la última pista. / In Mixer mode the wheel skips the empty selection FL puts between the last track and the Master (the one behind the "Invalid mixer track nr 501" warning). If FL briefly has no valid track, the fader and the screen stay on the last one.
- `dev/flsim.py`: 171 pruebas. / 171 checks.

## v1.2.2 (2026-12)

Una revisión completa del script, probada en el Nano. / A full review of the script, tested on the Nano.

- **Fader seguro / Safe fader.** El motor del Nano no se mueve mientras tienes el dedo encima; al soltarlo, el script vuelve a mandar el volumen de la pista seleccionada y el fader se va a su lugar. Si tocas el fader cuando no está en ese volumen, no escribe nada hasta que pasa por él, así nunca le pone a una pista el volumen de otra (opción `NanoFaderStale`). / The Nano's motor doesn't move while your finger is on it; when you let go, the script sends the selected track's volume again and the fader goes to its place. If you touch the fader while it isn't at that volume, it writes nothing until it passes through it, so it never gives one track another track's volume (option `NanoFaderStale`).
- **Mute, Solo y Rec con la pista seleccionada en todas las páginas / Mute, Solo and Rec on the selected track on every page.** También en EQ y con Flip; en Free siguen siendo botones libres. / Also on EQ and with Flip; on Free they are still free buttons.
- **La pista seleccionada sale entre flechas / The selected track shows between arrows:** `>Vocal<`.
- **Los nombres conservan su número / Names keep their number:** `Insert 101` sale `Ins101` (o `>In101<` si es la seleccionada); antes salía `Ins10`. / `Insert 101` shows `Ins101` (or `>In101<` when selected); it used to show `Ins10`.
- **La rueda con imán solo con la canción parada / The magnet wheel only with the song stopped.** Mientras suena, o en modo Pattern, la rueda se mueve rápido como antes, sin brincos. / While the song plays, or in Pattern mode, the wheel moves fast as before, without jumps.
- **Pantalla externa / External display:** `<<8` / `8>>` ya no se deshacen solos; al salir de la página Free los cuadros regresan al grupo de la pista seleccionada; el último grupo ya no se pasa al Master. / `<<8` / `8>>` no longer undo themselves; leaving the Free page brings the squares back to the selected track's group; the last group no longer wraps onto Master.
- **Botones / Keys:** Undo (y Cut, Copy, Paste…) ya no se queda pegado si aprietas Shift mientras lo mantienes; « y » se sueltan bien aunque cambies Shift a medio camino; las luces de los modos de la rueda se apagan al recargar el script o cerrar FL. / Undo (and Cut, Copy, Paste…) no longer sticks if you press Shift while holding it; « and » release properly even if Shift changes in between; the wheel-mode lights go off when the script reloads or FL closes.
- `dev/flsim.py`: 162 pruebas. / 162 checks.

## v1.2.1 (2026-12)

- **El `>` de la pista seleccionada ahora es fijo / The selected-track `>` is now steady.** En la v1.2.0 parpadeaba, y cada parpadeo reescribía la pantalla; el Nano entonces hacía parpadear sus números rojos (el reloj de la canción). Ahora el `>` solo se escribe cuando cambias de pista y el reloj ya no parpadea. Opción nueva `NanoSelMark`; `NanoSelBlink` ahora vale `0` (sin parpadeo). / In v1.2.0 it blinked, and each blink rewrote the screen; the Nano then flickered its red digits (the song clock). Now the `>` is written only when you change tracks and the clock no longer flickers. New option `NanoSelMark`; `NanoSelBlink` now defaults to `0` (no blink).
- `dev/flsim.py`: 143 pruebas; una revisa que con el `>` fijo la pantalla no se reescriba mientras nada cambia. / 143 checks; one checks that with the steady `>` the screen is not rewritten while nothing changes.

## v1.2.0 (2026-12)

Cambios en la rueda y en la pantalla externa Platform D3. El fader y los botones funcionan igual. / Changes to the wheel and to the Platform D3 external display. The fader and the keys work as before.

- **La rueda sigue el imán de la Playlist / The wheel follows the Playlist's magnet.** Sin modo y con la Playlist enfocada, cada movimiento de la rueda lleva la posición de la canción a la siguiente línea del imán (snap) de la Playlist: en Step un step, en Beat un beat, en Bar un compás, y así con 1/2, 1/4 y los demás; con `(none)`, un tick. Si giras rápido, avanza igual una línea por movimiento. Fuera de la Playlist (Mixer, plugins…) y con Shift, la rueda funciona como antes. FL no deja a los scripts leer el imán, así que el script lo encuentra probando posiciones; un imán apagado se ve igual que `(none)`. / With no mode and the Playlist focused, each wheel movement takes the song position to the next line of the Playlist's magnet (snap): on Step one step, on Beat one beat, on Bar one bar, and so on with 1/2, 1/4 and the rest; with `(none)`, one tick. A fast turn still moves one line per movement. Outside the Playlist (Mixer, plugins…) and with Shift, the wheel works as before. FL doesn't let scripts read the magnet, so the script finds it by probing positions; a magnet that is switched off looks the same as `(none)`.
- **dB en todos los cuadros / dB on every square.** En Pan, Stereo y Sends cada cuadro muestra su canal y su volumen en dB, no solo el de la pista seleccionada. Al girar una perilla, su cuadro muestra 1 segundo lo que mueve (por ejemplo el paneo) y regresa a los dB. / On Pan, Stereo and Sends each square shows its track and its volume in dB, not only the selected track's. When you turn a knob, its square shows what it moves for 1 second (for example the pan) and goes back to the dB.
- **Los cuadros siguen a la pista seleccionada / The squares follow the selected track.** Muestran el grupo de 8 canales donde está la pista seleccionada: si seleccionas la 9, pasan a 9-16; si regresas a la 8, a 1-8. El Master no cambia el grupo, y `<<8` / `8>>` siguen funcionando. / They show the group of 8 tracks that holds the selected track: select track 9 and they move to 9-16; go back to track 8 and they show 1-8. The Master doesn't change the group, and `<<8` / `8>>` still work.
- **Marca de la pista seleccionada / Selected-track mark.** Un `>` parpadea en la primera columna del cuadro de la pista seleccionada. Esa columna se queda libre en todos los cuadros para que las letras no se muevan, así que los nombres ahí se acortan a 6 letras. / A `>` blinks in the first column of the selected track's square. That column is kept free on every square so the letters don't move, which is why names there are squeezed to 6 characters.
- **Desde que abre FL / From the moment FL opens.** Cada cuadro muestra su canal antes de tocar el fader; antes, los 8 repetían lo mismo. / Each square shows its own track before you touch the fader; before, all 8 repeated the same view.
- **Opciones nuevas / New options:** `NanoJogSnap`, `NanoStripDB`, `NanoKnobShow`, `NanoBankFollow`, `NanoSelBlink`.
- **Pruebas / Checks:** `dev/flsim.py` pasa de 112 a 141 pruebas; el tutorial muestra las pantallas nuevas. / `dev/flsim.py` goes from 112 to 141 checks; the tutorial shows the new screens.

## v1.1.0 (2026-11)

El script funciona igual que en la v1.0.1: solo cambiaron sus comentarios del principio, que ahora también vienen en español. / The script works exactly as in v1.0.1: only its header comments changed, and they now come in Spanish too.

- **Tutorial en español e inglés / Tutorial in Spanish and English.** La página del tutorial y su copia en el ZIP tienen un botón **Español | English** y abren en el idioma de tu navegador (también puedes abrirla con `?lang=en` o `?lang=es`). Todo su texto está en los dos idiomas, también para buscadores y asistentes de IA. Los textos que muestran las pantallas del Nano y de la D3 no se traducen, porque son los que ves en el aparato. / The tutorial page and its copy in the ZIP have an **Español | English** switch and open in your browser's language (you can also open it with `?lang=en` or `?lang=es`). All of its text is in both languages, also for search engines and AI assistants. The texts on the Nano's and the D3's screens are not translated, because they are what the device shows.
- **El tutorial del ZIP cambió de nombre / The ZIP's tutorial file was renamed** a / to `Tutorial iCON Platform Nano Air FL Studio (ES-EN).html`.
- **Todo lo publicado, en los dos idiomas / Everything published, in both languages.** El README, el resumen para asistentes de IA (`llms.txt`), las notas de cada versión y los comentarios del script están en español e inglés. / The README, the summary for AI assistants (`llms.txt`), the release notes and the script's header comments are in Spanish and English.

## v1.0.1 (2026-11)

El script funciona exactamente igual que en la v1.0.0: solo cambiaron sus comentarios del principio. / The script works exactly as in v1.0.0: only its header comments changed.

- **Dice FL Studio en todos lados / "FL Studio" in every name.** La carpeta ahora se llama `iCON Platform Nano Air FL Studio` y el archivo `device_iCON_PlatformNanoAir_FLStudio.py`, y los títulos del README, de los demás documentos, del tutorial y de las descargas dicen que es para FL Studio. Si tenías la v1.0.0, borra la carpeta vieja `iCON Platform Nano Air` y revisa en MIDI settings que el Controller type siga en iCON Platform Nano Air (custom). / The folder is now called `iCON Platform Nano Air FL Studio` and the file `device_iCON_PlatformNanoAir_FLStudio.py`, and the titles of the README, the other documents, the tutorial and the downloads say it is for FL Studio. If you had v1.0.0, delete the old `iCON Platform Nano Air` folder and check in MIDI settings that the Controller type is still iCON Platform Nano Air (custom).
- **El tutorial viene en el ZIP / The tutorial is in the ZIP.** `Tutorial iCON Platform Nano Air para FL Studio.html`: ábrelo con doble clic; se abre en tu navegador y funciona sin internet. / Double-click it: it opens in your web browser and works offline.
- **Créditos en el script / Credits in the script.** El encabezado del script ahora nombra a Image-Line, dice qué cubre la licencia MIT y trae el enlace a este proyecto; el código no cambió. / The script header now names Image-Line, says what the MIT license covers and links to this project; the code did not change.
- **Manual más claro / Clearer manual.** Avisa que los menús de FL están en inglés (F10 abre MIDI settings en cualquier idioma), te lleva a la carpeta de datos que muestra FL, agrega al resumen el aviso de Enable y el paso de cerrar y volver a abrir FL, y explica **Refresh device list**, las carpetas repetidas de **Code > Download ZIP**, que hay que cerrar iMap y que una versión nueva regresa las opciones del script a sus valores normales. / It says FL's menus are named in English (F10 opens MIDI settings in any language), points to the user data folder FL shows, adds the Enable warning and the close-and-reopen-FL step to the summary, and explains **Refresh device list**, the nested folders of **Code > Download ZIP**, closing iMap, and that a new version brings the script options back to their defaults.
- **Tutorial mejorado / Better tutorial.** En el celular, al tocar un botón su explicación aparece a la vista y las teclas chicas son más fáciles de tocar; la lista de los 69 botones se puede cerrar; el buscador entiende más palabras (d3, automatización, abrir, f1 y f3 a f8) y pone primero el botón correcto; al cambiar de capa, las pantallas muestran la tecla nueva; casi todo el texto se lee sin JavaScript, para buscadores y asistentes de IA; tiene ícono e imagen para cuando compartes el enlace; mejor uso con teclado y lector de pantalla; los ejemplos de Zoom y de <<8 quedaron corregidos. / On phones, tapping a key brings its card into view and small keys are easier to hit; the list of the 69 keys can be collapsed; search understands more words (d3, automatización, abrir, f1 and f3 to f8) and ranks the right key first; switching layers shows the new key's screens; almost all of the text can be read without JavaScript, for search engines and AI assistants; it has an icon and a share image; better keyboard and screen-reader use; the Zoom and <<8 examples are fixed.

## v1.0.0 (2026-11)

**Español** · [English](#english)

### Español

Primera versión pública. Probada con un iCON Platform Nano Air real y FL Studio 2025 en Windows (API de scripts de FL versión 40), por cable USB y con el receptor inalámbrico.

Base: el script «Mackie Control Universal» de FL Studio (`device_MackieCU.py`, versión 2026.1, © Image-Line Software). En FL aparece como **iCON Platform Nano Air (custom)**.

#### El fader sigue a la pista seleccionada

- El fader motorizado, los botones Mute, Solo y Rec y la pantalla trabajan sobre la pista del Mixer que tengas seleccionada en FL. Vale en las páginas Pan, Stereo, Sends y Effects; con Flip o en las páginas EQ y Free todo funciona como en el script original.
- Las luces de Mute, Solo y Rec muestran cómo está la pista seleccionada.
- Botón Master: el fader mueve el volumen principal de FL y la pantalla dice `MASTER` y el porcentaje.

#### Fader más estable

- Un dedo apoyado en el fader ya no cambia el volumen: se ignoran los movimientos chiquitos.
- Toma suave: si la pista seleccionada cambia mientras tienes el dedo en el fader, la pista nueva no se toca hasta que el fader llega a su nivel o hasta que lo sueltas.

#### Botones de modo de la rueda

- Pattern, Mixer, Channel, Tempo, Free 1–4, Window, Move y Mark se quedan prendidos: un toque prende el modo y otro toque lo apaga.
- Si mantienes el botón apretado mientras giras la rueda, el modo es momentáneo: se apaga al soltar (como en FL).
- La luz del modo activo, ZOOM incluido, se queda prendida.

#### Zoom

- ZOOM también se prende con un toque y se apaga con otro.
- Con ZOOM prendido: flechas arriba/abajo = zoom vertical (alto de las pistas); izquierda/derecha = zoom horizontal; la rueda hace zoom horizontal (con Shift, vertical).

#### Undo

- Tecla amarilla 7 «Undo»: un toque deshace un paso; mantenerla apretada y girar la rueda recorre el historial de deshacer.
- Tecla amarilla 8 «Un/Redo»: igual que Ctrl+Z en FL (deshace o rehace el último paso).

#### Transporte

- LOOP prende y apaga la grabación en loop (*loop recording*), y su luz muestra ese estado.
- Shift + LOOP prende y apaga el snap (el imán a la cuadrícula). En el script original, LOOP era el snap.

#### La pantallita del Nano (2 renglones de 7 letras)

- Vista normal: arriba la pista seleccionada y abajo su volumen real en dB (por ejemplo `Ins 12` / `-5.2dB`).
- Los nombres se acortan para caber en 7 letras (`Insert 12` → `Ins 12`, `Kick Drum` → `KickDrm`) y se quitan los acentos, porque la pantalla no los muestra.
- Cuando tocas un botón sale un mensaje corto y completo durante 1.5 s (arriba la función, abajo el estado): `METRO ON`, `LOOPREC OFF`, `SNAP ON`, `3..2..1 ON`, `MODO SONG`, `MUTE ON`, `SOLO ON`, `REC ARM ON`, `SAVE OK`, `UNDO 3/10`, `FLIP ON`, `SCRUB ON`, `TIEMPO MIN:SEG`, `PAN PAGINA`… Lo último que tocas reemplaza al mensaje anterior.
- Con un modo de la rueda prendido: arriba el modo y abajo lo que vas cambiando (`MIXER` + pista, `CHANNEL` + canal, `PATTERN` + pattern, `TEMPO` + BPM, `WINDOW` + ventana, `MARKER` + último salto).
- En modo Tempo, los dígitos LED muestran el BPM (por ejemplo `130.00`).
- Cuando el script arranca dice `FL` / `LISTO` unos 2 segundos; al cerrar FL dice `FL` / `CERRADO`.
- La pantalla se dibuja solo desde el ciclo de espera de FL, así no parpadea, ni siquiera mientras mueves el fader.
- Algunas palabras de la pantalla están en español: `LISTO`, `PAGINA`, `MODO`, `TIEMPO`, `COMPAS`, `CERRADO`.

#### Pantalla externa Platform D3 (opcional, 8 cuadros)

- Cada cuadro muestra un canal del banco: arriba su nombre y abajo lo que hace su perilla en la página actual (por ejemplo `Snare` / `10%L`).
- El cuadro del canal donde está el fader (el mismo que ves en la pantallita del Nano) muestra la pista seleccionada y su volumen, o el modo de la rueda.
- Los mensajes de los botones llenan los 8 cuadros; al girar una perilla solo cambia su cuadro.
- Después de abrir FL, toca el fader una vez: así el script aprende en qué canal está. Mientras tanto, los 8 cuadros repiten lo mismo.

#### Errores del script original que se corrigieron

- Shift + Solo ya no da error (`NameError`).
- Shift + tecla amarilla (F1–F8): si sueltas Shift antes que la tecla, FL recibe igual que soltaste esa tecla F, y ya no se dispara la función normal de la tecla (por ejemplo, deshacer con la 7).
- Mantener Undo y girar la rueda ya no da error (decía `ui.GetHintMsg` en lugar de `ui.getHintMsg`).
- Página Free: el texto con el valor del fader ahora sale bien (usaba una escala equivocada).

#### Opciones para usuarios avanzados

Al principio del script hay interruptores (`True` / `False`) por si prefieres algo como en el script original:

- `NanoFollowSelected`: el fader sigue a la pista seleccionada.
- `NanoLatchJogSources`: los modos de la rueda se quedan prendidos (`False` = hay que mantenerlos apretados, como en FL).
- `NanoScreen`: textos cortos para la pantallita (`False` = los textos del script original).
- `NanoStrips`: un canal por cuadro en la Platform D3 (`False` = los 8 cuadros repiten la pantallita del Nano).
- `NanoFaderKick`: un empujoncito extra del motor para movimientos muy chicos (apagado de fábrica).
- `NanoDebug`: escribe diagnósticos en VIEW > Script output.

#### Lo que no cambió

- Los 40 botones de colores (5 capas) mandan lo mismo que dice el overlay oficial de iCON para FL Studio; lo que cambia es cómo responde el script.
- Todo lo demás funciona como el script Mackie Control Universal de FL.

#### Documentación y herramientas

- README con un manual de instalación paso a paso.
- Tutorial interactivo en español: <https://noisybeats03-eng.github.io/icon-platform-nano-air-fl-studio/>. Tocas cualquier tecla del controlador dibujado y te dice qué hace; las pantallas dibujadas muestran lo que deben mostrar las de verdad. Incluye la lista de los 69 controles, los modos de la rueda, las combinaciones con Shift, las páginas de las perillas, recetas y solución de problemas.
- Carpeta `dev/`: un simulador de FL con 112 pruebas y las herramientas que generan las pantallas del tutorial.

#### Bueno saber

- Mientras navegas los menús de FL, sus textos (por ejemplo `Menu` / `View`) también salen en la pantallita. Es normal.
- En VIEW > Script output puede salir el aviso `Invalid mixer track nr 501`. Viene del script original de FL y no afecta.
- FL guarda la configuración MIDI por nombre de dispositivo, y el Nano se llama distinto por cable que con el receptor inalámbrico (por ejemplo `PlatformNano(A) V2.05` y `PlatformNano Air V1.02`). Si usas los dos, configura los dos nombres una vez.
- No se probó en Mac (el script es Python normal y debería funcionar).

### English

First public release. Tested with a real iCON Platform Nano Air and FL Studio 2025 on Windows (FL scripting API version 40), over the USB cable and through the wireless receiver.

Based on FL Studio's "Mackie Control Universal" script (`device_MackieCU.py`, version 2026.1, © Image-Line Software). It shows up in FL as **iCON Platform Nano Air (custom)**.

#### The fader follows the selected track

- The motorized fader, the Mute, Solo and Rec buttons and the screen work on the mixer track selected in FL. This applies on the Pan, Stereo, Sends and Effects pages; with Flip or on the EQ and Free pages everything works as in the original script.
- The Mute, Solo and Rec lights show the state of the selected track.
- Master button: the fader controls FL's main volume and the screen shows `MASTER` and the percentage.

#### Steadier fader

- A finger resting on the fader no longer changes the volume: tiny movements are ignored.
- Soft take-over: if the selected track changes while your finger is on the fader, the new track is not touched until the fader reaches its level or you let go.

#### Wheel-mode buttons

- Pattern, Mixer, Channel, Tempo, Free 1–4, Window, Move and Mark latch: one tap turns the mode on, another tap turns it off.
- Holding the button while turning the wheel makes the mode momentary: it turns off when you let go (as in FL).
- The light of the active mode, ZOOM included, stays on.

#### Zoom

- ZOOM also turns on with one tap and off with another.
- With ZOOM on: up/down arrows = vertical zoom (track height); left/right = horizontal zoom; the wheel zooms horizontally (vertically with Shift).

#### Undo

- Yellow key 7 "Undo": one tap undoes one step; holding it and turning the wheel walks through the undo history.
- Yellow key 8 "Un/Redo": the same as Ctrl+Z in FL (undoes or redoes the last step).

#### Transport

- LOOP turns loop recording on and off, and its light shows that state.
- Shift + LOOP turns snap to grid on and off. In the original script, LOOP was snap.

#### The Nano's small screen (2 lines of 7 characters)

- Normal view: the selected track on top and its real volume in dB below (for example `Ins 12` / `-5.2dB`).
- Names are squeezed into 7 characters (`Insert 12` → `Ins 12`, `Kick Drum` → `KickDrm`) and accents are removed, because the screen cannot show them.
- When you press a button, a short whole message stays up for 1.5 s (function on top, state below): `METRO ON`, `LOOPREC OFF`, `SNAP ON`, `3..2..1 ON`, `MODO SONG`, `MUTE ON`, `SOLO ON`, `REC ARM ON`, `SAVE OK`, `UNDO 3/10`, `FLIP ON`, `SCRUB ON`, `TIEMPO MIN:SEG`, `PAN PAGINA`… The newest press replaces the previous message.
- With a wheel mode on: the mode on top and what you are changing below (`MIXER` + track, `CHANNEL` + channel, `PATTERN` + pattern, `TEMPO` + BPM, `WINDOW` + window, `MARKER` + last jump).
- In Tempo mode, the LED digits show the BPM (for example `130.00`).
- When the script starts it shows `FL` / `LISTO` for about 2 seconds; when FL closes it shows `FL` / `CERRADO`.
- The screen is drawn only from FL's idle loop, so it does not flicker, not even while you move the fader.
- Some screen words are Spanish: `LISTO` (ready), `PAGINA` (page), `MODO` (mode), `TIEMPO` (time), `COMPAS` (bars), `CERRADO` (closed).

#### Platform D3 external display (optional, 8 squares)

- Each square shows one bank channel: its name on top and what its knob does on the current page below (for example `Snare` / `10%L`).
- The square of the strip the fader is on (the same one you see on the Nano's small screen) shows the selected track and its volume, or the wheel mode.
- Button messages fill all 8 squares; turning a knob changes only its own square.
- After opening FL, touch the fader once: that is how the script learns which strip it is on. Until then, all 8 squares repeat the same view.

#### Bugs of the original script that were fixed

- Shift + Solo no longer raises an error (`NameError`).
- Shift + yellow key (F1–F8): if you let go of Shift before the key, FL still gets the release of that F key, and the key's normal function is no longer triggered (for example, undo on key 7).
- Holding Undo and turning the wheel no longer raises an error (it said `ui.GetHintMsg` instead of `ui.getHintMsg`).
- Free page: the fader's value text is now right (it used the wrong scale).

#### Options for advanced users

At the top of the script there are switches (`True` / `False`) in case you prefer something as in the original script:

- `NanoFollowSelected`: the fader follows the selected track.
- `NanoLatchJogSources`: wheel modes latch (`False` = hold them down, as in FL).
- `NanoScreen`: short texts for the small screen (`False` = the original script's texts).
- `NanoStrips`: one channel per square on the Platform D3 (`False` = all 8 squares repeat the Nano's small screen).
- `NanoFaderKick`: a small extra push of the motor for very small moves (off by default).
- `NanoDebug`: prints diagnostics in VIEW > Script output.

#### What did not change

- The 40 coloured buttons (5 layers) send exactly what iCON's official FL Studio overlay says; what changes is how the script responds.
- Everything else works like FL's Mackie Control Universal script.

#### Documentation and tools

- README with a step-by-step installation manual.
- Interactive tutorial in Spanish: <https://noisybeats03-eng.github.io/icon-platform-nano-air-fl-studio/>. Click any key of the drawn controller to read what it does; the drawn screens show what the real ones should show. It includes the list of all 69 controls, the wheel modes, the Shift combinations, the knob pages, recipes and troubleshooting.
- `dev/` folder: an FL simulator with 112 checks and the tools that generate the tutorial's screens.

#### Good to know

- While you browse FL's menus, their texts (for example `Menu` / `View`) also appear on the small screen. This is normal.
- The warning `Invalid mixer track nr 501` may appear in VIEW > Script output. It comes from FL's original script and is harmless.
- FL keeps MIDI settings per device name, and the Nano has a different name over the cable than through the wireless receiver (for example `PlatformNano(A) V2.05` and `PlatformNano Air V1.02`). If you use both, set up both names once.
- Not tested on a Mac (the script is plain Python and should work).
