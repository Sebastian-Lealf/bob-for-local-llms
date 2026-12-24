---
name: bob-for-local-llms
description: Make a 3D model (.glb with named parts) by writing Bob, a small modelling language, or let a local model in Ollama write it. Use for furniture, tools, machines, buildings and blocky vehicles, when Blender is not available or a cheap and editable result is wanted. Not for people or animals.
---

# Models with Bob

You need Bob (`bob` on the PATH, or its address in `FORJA_BOB`).

**You write it.** Run `python bobllm.py prompt` once and read it: it is the whole language with an example. Then:
1. Share out the length, width and height among the main bodies before you write.
2. Write the script to `object.pipe`: one line for each part, with names, and measures in variables.
3. `bob eval --json --scene --out object.glb object.pipe`. If it gives an error, correct that line only.
4. `bob render --out object.png object.pipe` for a picture. Look at it before you say it is finished: floating parts, parts buried in others, front and back.

**A local model writes it.** `python bobllm.py make "<object>" --model bonsai-2:27b --out <folder>`. Needs Ollama and takes the graphics card for some minutes: ask first if the person is using it.

- `--size W L H` gives the real size in metres. Use it when you know it.
- `report.json` says if it built, which round was used and the problems left. `turnN_0.png` are the pictures. Look at the last one yourself.
- `python bobllm.py compare "<object>" <model> <model>` for choosing a model.

Requests work better in English. Do not promise curves, faces or thin organic shapes.
