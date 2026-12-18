# Textos para el complemento de interfaz (BepInEx + XUnity.AutoTranslator)

Estos textos no están en `StreamingAssets/data`, así que el mod de datos no puede traducirlos.
Van al complemento opcional; ver la memoria del proyecto y la conversación del 2026-12-12.

| Dónde se ve | Ejemplos | Dónde está |
|---|---|---|
| Datos de la nave | Make, Model, Year, Designation, Dimensions, Mass, RCS Count, Torch Drive, Location, Docked / Mortgage, Payment per shift | `Managed/Assembly-CSharp.dll` (UTF-16) |
| Tutorial / objetivos | Open Your Inventory, Get Dressed, Inventory viewed. … (con íconos de teclas en medio) | `Managed/Assembly-CSharp.dll` (UTF-16) |
| Menú de pausa (Esc) | Options, Save, Load, Main Menu, Ship Editor, Quit App | escenas y prefabs: `level0`, `level2`, `resources.assets` |
| Menú principal | (todo) | por confirmar |

Las frases del tutorial se arman con íconos insertados, así que probablemente necesiten reglas con patrones (`r:"..."=...`) en XUnity.
