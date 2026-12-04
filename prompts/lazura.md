# Independent pigment layers

The pipeline supports soft and splattered grayscale watercolor underpainting.
`lazura-ai.md` and `lazura-splattered.md` define the image directions;
`lazura-python-plan.md` defines the optional geometric recipe workflow.

`prompts/references/lazura/splattered.png` is an inherited pigment-only style
sample. It does not establish this book's scenes, cast or approved drawing style.
The source canvas and XML geometry remain binding.

Final AI and Python PNGs live in `03_composition/lazura/<spread>/` and job state
in `orchestrator/lazura_jobs.xml`. Working files are under `cache/lazura/`.
New results are reviewed through Composition or Layers; the API uses guarded
page XML writes and records measured source sampling.
