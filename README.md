# Bob for local LLMs

[Español](README.es.md)

**Teach a language model on your own computer to make 3D models.** It writes [Bob](https://github.com/Bndrwe/bob), a small modelling language. This is the translator between the two: the text that teaches it, the program that checks what it wrote, and the loop that lets it look and correct.

![A small truck, first and fifth round](docs/rounds.jpg)

Both pictures are the work of Bonsai 2 27B on a home computer, from one sentence. Nobody touched the script.

## Why Bob and not Blender

A small model gets lost in the Blender API: hundreds of functions, and an error at step 40 spoils the previous 39. A Bob model is one page of text where each line is one part:

```
tank = box(0.5, 0.35, 0.25) | move(0, 0, 0.6) | mat("red", color=(0.5, 0.08, 0.05), roughness=0.5)
```

The whole language fits in 700 words, so it fits in the memory of a small model. The result is a `.glb` with separate and named parts, and it needs no graphics card: Bob uses the processor.

## Start

You need [Python 3.10 or newer](https://www.python.org/downloads/), [Ollama](https://ollama.com) and [Bob](https://github.com/Bndrwe/bob/releases).

```
git clone https://github.com/Sebastian-Lealf/bob-for-local-llms
cd bob-for-local-llms
pip install -r requirements.txt
ollama pull bonsai-2:27b
python bobllm.py make "An old petrol pump from the 1950s" --out pump
```

It takes about three minutes on a 16 GB card. In the folder `pump` you have `object.glb`, the script `object.pipe`, which you can change by hand, and a picture of each round. If Bob is not on the PATH, put its address in the variable `FORJA_BOB`.

## Which model

The same request for all, without help. Repeat it with yours:

```
python bobllm.py compare "An old petrol pump from the 1950s" bonsai-2:27b qwen3.5:9b qwen3.5:4b
```

![The same request in three models](docs/compare.png)

| Model | Size | Time | Result |
|---|---|---|---|
| **Bonsai 2 27B** | 8.3 GB | 187 s | A simple pump that you recognise. Recommended |
| Qwen3.5 9B | 5.7 GB | 120 s | It builds, but it is not a pump |
| Qwen3.5 4B | 2.7 GB | 61 s | It builds, but it is not a pump. Only for a box or a table |
| Muse Glimmer 1.5 30B, compressed to fit in 16 GB | 12 GB | | It spent its answers thinking and built nothing |

Two warnings. Bonsai looked at its own pictures and the copies of Qwen that we used cannot see, so it is not an equal contest; although Bonsai's first round, before looking, was already a pump. And one request is not a serious test: the order may change with another object. Vehicles with curves are still hard for all of them.

## How it teaches

1. **A short guide and one good example.** [guia_bob.md](bob-local/bob_local/guia_bob.md) says how to work; [spec_bob.txt](bob-local/bob_local/spec_bob.txt) is the language; [ejemplo_jeep.pipe](bob-local/bob_local/ejemplo_jeep.pipe) shows it done.
2. **First the plan, then the script.** The model shares out the length, the width and the height before it writes. Without this, it puts the cabin where it likes and there is no way to fix it later.
3. **The program corrects what is only form.** Small models write `a, b = 1, 2`, which Python has and Bob does not. Bonsai wasted 5 of its 6 rounds on that. Now the program separates the lines and the model spends its rounds on the shape.
4. **The program measures.** It says which part floats, which one is buried inside another and which one is too big, with numbers.
5. **The model looks.** If it can see, it receives pictures of its own model and says what is wrong. Looking and writing are two separate questions: together, it skips the looking.
6. **It changes lines, not the whole script.** So it does not break what was already fine.
7. **At the end it chooses.** The last round is not always the best one.

## Use it in any chat

`python bobllm.py prompt` prints the whole lesson. Paste it in LM Studio, Open WebUI, ChatGPT or Claude, ask for an object and save the answer as `object.pipe`. With Claude, Sonnet is enough. [SKILL.md](SKILL.md) is the same for AIs that use skills.

## Limits

- The shapes are simple: furniture, tools, machines, buildings, blocky vehicles. Not people or animals.
- Tried on one computer: Windows 11, RTX 5070 Ti (16 GB), 32 GB of memory. On Linux and macOS it should run, but nobody has tried.
- A model without eyes only corrects what the program measures.

## Blender for your AI

Optional. For what Bob cannot do, such as organic shapes, a big AI can use Blender. `python app/forja3d/blender_ai.py install` leaves it ready:

- **[MCP for Blender](https://github.com/ahujasid/mcp-for-blender)**, so that Claude, Codex, Cursor and others can work in the Blender that is open. Its own installer runs, and your AI apps are connected.
- **[Blender Agent Skills](https://github.com/EL4CTEO/blender-skills)**: 28 guides about modelling, UVs, materials, light, cameras, rigging, animation and checking the result. They are copied to the skills folders of Claude Code and Codex. If you already have one, yours is not touched.

Both are made by other people and keep their licences (GPL-3.0 and MIT). The guides are written for Blender 5.2 and newer.

## Its family

- [Paintlore](https://github.com/Sebastian-Lealf/paintlore): paints the result with photographic textures, also on your computer.
- [Framelore](https://github.com/Sebastian-Lealf/framelore): the whole studio, with a window: textures, photographs, 3D and short films.

## Licence

Free to use, change and share, also in works that you sell. What you may not do is sell this project itself, or a service that is basically this project: MIT with the [Commons Clause](LICENSE). That makes it source-available, not "open source" in the strict sense. Bob, Ollama and the models are not included and keep their own licences: see [THIRD_PARTY.md](THIRD_PARTY.md). This project is independent of the authors of Bob.
