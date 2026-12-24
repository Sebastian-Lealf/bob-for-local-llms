# Bob for local LLMs

[English](README.md)

**Enséñale a una IA de tu propio computador a hacer modelos 3D.** Escribe en [Bob](https://github.com/Bndrwe/bob), un lenguaje pequeño para modelar. Esto es el traductor entre los dos: el texto que le enseña, el programa que revisa lo que escribió y las vueltas en las que mira y corrige.

![Una camioneta, primera y quinta vuelta](docs/rounds.jpg)

Las dos imágenes las hizo Bonsai 2 27B en un computador de casa, a partir de una frase. Nadie tocó el guion.

## Por qué Bob y no Blender

Una IA pequeña se pierde en las funciones de Blender: son cientos, y un error en el paso 40 daña los 39 anteriores. Un modelo de Bob es una página de texto donde cada línea es una pieza:

```
tank = box(0.5, 0.35, 0.25) | move(0, 0, 0.6) | mat("red", color=(0.5, 0.08, 0.05), roughness=0.5)
```

Todo el lenguaje cabe en 700 palabras, así que cabe en la memoria de una IA pequeña. El resultado es un `.glb` con piezas separadas y con nombre, y no pide tarjeta gráfica: Bob usa el procesador.

## Empezar

Necesitas [Python 3.10 o más nuevo](https://www.python.org/downloads/), [Ollama](https://ollama.com) y [Bob](https://github.com/Bndrwe/bob/releases).

```
git clone https://github.com/Sebastian-Lealf/bob-for-local-llms
cd bob-for-local-llms
pip install -r requirements.txt
ollama pull bonsai-2:27b
python bobllm.py make "An old petrol pump from the 1950s" --out pump
```

Tarda unos tres minutos en una tarjeta de 16 GB. En la carpeta `pump` quedan `object.glb`, el guion `object.pipe`, que puedes cambiar a mano, y una imagen de cada vuelta. Si Bob no está en el PATH, pon su dirección en la variable `FORJA_BOB`. Los pedidos funcionan mejor en inglés.

## Qué modelo usar

El mismo pedido para todos, sin ayuda. Repítelo con los tuyos:

```
python bobllm.py compare "An old petrol pump from the 1950s" bonsai-2:27b qwen3.5:9b qwen3.5:4b
```

![El mismo pedido en tres modelos](docs/compare.png)

| Modelo | Tamaño | Tiempo | Resultado |
|---|---|---|---|
| **Bonsai 2 27B** | 8,3 GB | 187 s | Un surtidor sencillo que se reconoce. Recomendado |
| Qwen3.5 9B | 5,7 GB | 120 s | Construye, pero no es un surtidor |
| Qwen3.5 4B | 2,7 GB | 61 s | Construye, pero no es un surtidor. Solo para una caja o una mesa |
| Muse Glimmer 1.5 30B, comprimido para caber en 16 GB | 12 GB | | Gastó sus respuestas pensando y no construyó nada |

Dos avisos. Bonsai miró sus propias imágenes y las copias de Qwen que usamos no pueden ver, así que no es una competencia pareja; aunque la primera vuelta de Bonsai, antes de mirar, ya era un surtidor. Y un solo pedido no es una prueba seria: con otro objeto el orden puede cambiar. Los vehículos con curvas todavía les cuestan a todos.

## Cómo le enseña

1. **Una guía corta y un buen ejemplo.** [guia_bob.md](bob-local/bob_local/guia_bob.md) dice cómo trabajar; [spec_bob.txt](bob-local/bob_local/spec_bob.txt) es el lenguaje; [ejemplo_jeep.pipe](bob-local/bob_local/ejemplo_jeep.pipe) lo muestra hecho.
2. **Primero el plan, después el guion.** La IA reparte el largo, el ancho y el alto antes de escribir. Sin esto pone la cabina donde quiere y luego no hay cómo arreglarlo.
3. **El programa corrige lo que es solo forma.** Las IA pequeñas escriben `a, b = 1, 2`, que existe en Python y no en Bob. Bonsai gastó en eso 5 de sus 6 vueltas. Ahora el programa separa las líneas y la IA dedica sus vueltas a la figura.
4. **El programa mide.** Dice qué pieza flota, cuál quedó enterrada dentro de otra y cuál es demasiado grande, con números.
5. **La IA mira.** Si puede ver, recibe imágenes de su propio modelo y dice qué está mal. Mirar y escribir son dos preguntas aparte: juntas, se salta el mirar.
6. **Cambia líneas, no todo el guion.** Así no daña lo que ya estaba bien.
7. **Al final escoge.** La última vuelta no siempre es la mejor.

## Úsalo en cualquier chat

`python bobllm.py prompt` muestra la lección completa. Pégala en LM Studio, Open WebUI, ChatGPT o Claude, pide un objeto y guarda la respuesta como `object.pipe`. Con Claude, Sonnet basta. [SKILL.md](SKILL.md) es lo mismo para las IA que usan skills.

## Límites

- Las formas son sencillas: muebles, herramientas, máquinas, edificios, vehículos cuadrados. No personas ni animales.
- Probado en un solo computador: Windows 11, RTX 5070 Ti (16 GB) y 32 GB de memoria. En Linux y macOS debería funcionar, pero nadie lo ha probado.
- Una IA que no puede ver solo corrige lo que el programa mide.

## Blender para tu IA

Es opcional. Para lo que Bob no puede, como las formas orgánicas, una IA grande puede usar Blender. `python app/forja3d/blender_ai.py install` lo deja listo:

- **[MCP for Blender](https://github.com/ahujasid/mcp-for-blender)**, para que Claude, Codex, Cursor y otras trabajen en el Blender que tienes abierto. Corre su propio instalador y conecta tus aplicaciones de IA.
- **[Blender Agent Skills](https://github.com/EL4CTEO/blender-skills)**: 28 guías de modelado, UV, materiales, luz, cámaras, esqueletos, animación y revisión del resultado. Se copian a las carpetas de skills de Claude Code y Codex. Si ya tienes alguna, la tuya no se toca.

Los dos son de otras personas y conservan su licencia (GPL-3.0 y MIT). Las guías están escritas para Blender 5.2 o más nuevo.

## Su familia

- [Paintlore](https://github.com/Sebastian-Lealf/paintlore): pinta el resultado con texturas de foto, también en tu computador.
- [Framelore](https://github.com/Sebastian-Lealf/framelore): el estudio completo, con ventana: texturas, fotos, 3D y cortos.

## Licencia

Es gratis: puedes usarlo, cambiarlo y compartirlo, también en trabajos que vendas. Lo que no puedes es vender este proyecto, ni un servicio que en el fondo sea este proyecto: MIT con [Commons Clause](LICENSE). Por eso el código está a la vista, pero no es «open source» en sentido estricto. Bob, Ollama y los modelos no vienen incluidos y conservan sus licencias: mira [THIRD_PARTY.md](THIRD_PARTY.md). Este proyecto es independiente de los autores de Bob.
