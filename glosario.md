# Glosario y criterios de estilo

Primera versión. Los términos marcados con (?) están por confirmar con Jona.

## Estilo

- Español neutro: nada de voseo ni de "vosotros". El narrador le habla al jugador de **tú**.
- Títulos de acciones y botones en infinitivo: "Repair" → "Reparar", "Talk" → "Conversar".
- Descripciones con `[us]` en presente y tercera persona: "[us] [starts] repairing [them]." → "[us] empieza a reparar [them]."
- No se sabe el género de los personajes, así que hay que evitar adjetivos y participios con género.
  Por ejemplo, "[us] [is] tired" → "[us] tiene cansancio", no "está cansado/a". Si no hay forma de evitarlo, usar masculino.
- **Nunca usar "coger"** (es vulgar en gran parte de Latinoamérica): usar tomar, agarrar, recoger, contestar, buscar.
- Mantener la puntuación española: ¿…? y ¡…!. Comillas: las mismas del original.
- Mantener números, unidades (kg, kPa, km, AU) y el símbolo $.

## Marcas del juego

| Marca | Qué hacer |
|---|---|
| `[us]`, `[them]`, `[3rd]`, `[contact]`, `[target]`, `[protag]`, `[itm]`, `[object]`, `[data]`, `[txt1]`, `[DOCKID]`… | **Conservar idénticas.** El juego las reemplaza por un nombre o dato. |
| `[us-shipfriendly]`, `[them-regID]`, `[us-firstname]`, `[them-captain]`… | **Conservar idénticas.** También son nombres o datos. |
| Verbos: `[is]`, `[has]`, `[says]`, `[asks]`, `[hasn't]`, `[us-asks]`, `[them-needs]`… | **Quitar** y escribir el verbo conjugado en español: "[us] [is] hungry" → "[us] tiene hambre". |
| Contracciones: `[us-contractIs]`, `[them-contractHas]`… | Quitar y redactar en español: "[us] [feels] [us-contractIs] too greedy" → "[us] siente que es demasiado codicioso". |
| Pronombres: `[us-pos]`, `[them-pos]` (his/her/their) | Quitar y usar "su" o "sus". |
| Pronombres: `[us-subj]`, `[them-subj]` (he/she/they) | Quitar (el español omite el sujeto), o repetir el rol: `[us]`. |
| Pronombres: `[us-obj]`, `[them-obj]`, `[us-reflexive]` | Usar "le", "se" o "sí mismo/a", o repetir el rol: `[them]`. |
| Etiquetas `<b>`, `</b>`, `<i>`, `<color=…>`, `<size=…>`, `<align=…>` | Conservar idénticas, alrededor del texto que corresponda. |
| Saltos de línea `\n` | Conservar la misma cantidad y en el mismo lugar. |
| Espacios al inicio o al final del texto | Conservar (son textos que el juego concatena). |

## No se traducen

- **Nombres de personas, naves, estaciones, empresas, marcas y facciones**: Testudo, Caylon, Choong, Merga,
  Langdon-Phillips, Ayotimiwa, AyoSec, DuraFlor Int, Minsheng, Xinhua, Newcal, Ryokka, Voltaire, Halvorson,
  Van Hummel, Middlemist, Mobile Space Systems, Concourse Series, Encantado Station, Quanzhan/Ring Station,
  Tharsis Landing, Hangzhou, Atlantis, Breakout (deporte) y los modelos de productos ("X[x] TW", "TU-77a").
- **Siglas y códigos**: PDA, EVA, LEO, RCS, CCRE, EJDR, OKLG, K-Leg, K-LEG, LA Zone, NAV, VID, TXT, SND, BIN, AI/IA,
  NASA, HVAC, XPDR, códigos de estación (MSUZ, VENC, BCER…), fórmulas químicas (O2, CH4, He3, D2O).
- **Nombres de archivo** con extensión: `ROSTER_PMC.BIN`.

## Lugares y astronomía

| Inglés | Español |
|---|---|
| Earth | la Tierra |
| Mars / Martian | Marte / marciano |
| Venus / Venusian | Venus / venusino |
| Luna / the Moon | Luna / la Luna |
| Jupiter | Júpiter |
| Titan | Titán |
| Ganymede | Ganímedes |
| Europa, Ceres | Europa, Ceres |
| the Belt | el Cinturón |
| the System | el Sistema |
| Galilean Confederacy | Confederación Galileana |

## Términos del juego

| Inglés | Español |
|---|---|
| ship | nave |
| station | estación |
| dock / undock | atracar / desatracar |
| salvage (desarmar naves abandonadas) | desguace / desguazar (nunca "rescate") |
| salvage pod | cápsula de desguace |
| torch drive / fusion torch | impulsor de antorcha / antorcha de fusión (nunca "soplete") |
| salvager | chatarrero |
| The Mariner (leyenda) | el Marinero |
| loose (objeto suelto) | suelto |
| damaged | dañado |
| patched | parchado (?) |
| kiosk | quiosco |
| crew | tripulación |
| captain | capitán |
| shore leave | permiso en tierra |
| arrest warrant | orden de arresto |
| fine | multa |
| clue | pista |
| bluff | engañar, mentir, fingir (nunca "farol", que es de España) |
| call the bluff (póker) | pagar para ver |
| condition | estado (?) |
| interaction | interacción |
| plot | trama (?) |
| hull | casco |
| airlock | esclusa |
| space suit / EVA suit | traje espacial / traje EVA |
| helmet | casco espacial |
| fusion reactor | reactor de fusión |
| thrust / thruster | empuje / propulsor |
| Unfit / Feeble (rasgos) | No apto / Débil (?) |
| Civil / Spaceship / Software / Robotics / Combat Engineering | Ingeniería Civil / Naval Espacial / de Software / Robótica / de Combate |
| Armed / Unarmed Melee Combat | Combate cuerpo a cuerpo armado / sin armas |
| Hacking | Hackeo |
| Excavation | Excavación |
