# Verified facts for Phase 1 (fetched or measured on 12 December 2026 unless stated). Attribute them; do not extend them.

## Python on Windows  (python.org, docs.python.org; read 12 Dec 2026)
- python.org/downloads/windows: latest stable Python 3.15.3, released 8 December 2026. Offers "Python install manager 26.5" and 64-bit/32-bit/ARM64
  installers; the page says "Download using the Python install manager."
- docs.python.org/3/using/windows.html: the Python install manager provides `python`, `py` and `pymanager`. "The recommended command for launching
  Python is `python`; `py` is recommended when managing or selecting among multiple runtimes." `py install 3.15` installs a runtime;
  `py -V:3.15 ...` runs a specific one (`py -3.12` also works for compatibility); `py list` lists runtimes. Python 3.15 supports Windows 10 and newer.
  Adding `%LocalAppData%\Python\bin` to PATH is optional; the page recommends `py` if you do not want to modify PATH. If `python`/`py` is not
  found, check "Manage app execution aliases" and that `%UserProfile%\AppData\Local\Microsoft\WindowsApps` is on PATH. `py hello.py` runs a script.
- docs.python.org/3/library/venv.html activation: POSIX `source <venv>/bin/activate`; cmd.exe `<venv>\Scripts\activate.bat`; PowerShell
  `<venv>\Scripts\Activate.ps1`. PowerShell may need `Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser` ("may be required").
  "Because scripts installed into virtual environments have absolute paths to their environment's interpreters, environments are inherently
  non-portable, in the general case." Always keep a way to recreate one (requirements.txt: `pip install -r requirements.txt`). `deactivate` leaves it.
- Text encoding: docs.python.org/3.13 open(): "In text mode, if encoding is not specified the encoding used is platform-dependent:
  locale.getencoding() is called". UTF-8 mode: `-X utf8` / `PYTHONUTF8`. docs.python.org/3.15/whatsnew: "Python now uses UTF-8 as the default
  encoding, independent of the system's environment" (open() without encoding); opt out with `PYTHONUTF8=0`; "ensure that an explicit `encoding`
  argument is always provided" for compatibility between versions.
- OUR PIN: use Python 3.13 for the course environment. Evidence (PyPI JSON, 12 Dec 2026): for Windows x86-64, wheels exist for cp313 AND cp314
  for numpy 2.5.5, pandas 3.1.2, matplotlib 3.11.2, scipy 1.18.1, scikit-learn 1.10.0, torch 2.15.0, tokenizers, safetensors, pydantic-core,
  chromadb 1.5.9, grpcio, cryptography, pillow, pyarrow; but for cp315 (Python 3.15) there was NO Windows wheel for onnxruntime 1.32.0 or
  faiss-cpu 1.16.1 (both used later in the RAG module). So 3.15 is current but 3.13 is the safe choice for this course; recheck later.
  jupyterlab 4.6.7 is pure Python. Latest versions on PyPI: numpy 2.5.5 (needs >=3.12), pandas 3.1.2, matplotlib 3.11.2, seaborn 0.13.2, httpx 0.29.0,
  pytest 9.2.0, mypy 2.4.1, torch 2.15.0 (>=3.11).
## pandas 3 (pandas.pydata.org/docs/whatsnew/v3.0.0.html, read 12 Dec 2026; 3.0.0 dated January 21, 2026; needs Python >= 3.11)
- "Starting with pandas 3.0, a dedicated string data type is enabled by default": strings are inferred as `str`, not NumPy `object`; "The `str`
  dtype can only hold strings (or missing values), in contrast to `object` dtype."
- Copy-on-write: "The result of any indexing operation ... always behaves as if it were a copy"; "chained assignment ... will stop working";
  use `df.loc[df["a"] > 0, "b"] = 1`, not `df[df["a"] > 0]["b"] = 1`.
## GPU, CUDA, PyTorch
- NVIDIA laptop comparison page (nvidia.com/en-us/geforce/laptops/compare, read 12 Dec 2026): GeForce RTX 4050 Laptop GPU: 6 GB GDDR6,
  2560 CUDA cores, 96-bit memory interface, Ada Lovelace architecture; memory bandwidth "not listed". developer.nvidia.com/cuda-gpus lists compute
  capability 8.9 for the desktop RTX 4050 and does NOT list the laptop part (so: read it from `torch.cuda.get_device_capability()` on the laptop).
  The laptop's CPU (Intel i7-12650HX) specs were NOT fetched: do not state core counts, cache or bandwidth for it.
- nvidia-smi docs (docs.nvidia.com/deploy/nvidia-smi, read 12 Dec 2026): "CUDA Version: Deprecated; use CUDA UMD Version instead"; the CUDA UMD
  version is "the latest CUDA version supported by the driver". Memory usage: "On-board frame buffer memory information". GPU utilization: "Percent
  of time over the past sample period during which one or more kernels was executing on the GPU." Options: `--query-gpu=`, `--format=`
  (e.g. csv), `-l SEC` / `--loop=SEC`, `-lms ms`.
- NVIDIA CUDA compatibility doc: "allows applications built within the same major CUDA release family to run on a sufficiently new driver ...
  with some feature limitations." (it did not state the nvidia-smi meaning or the toolkit question in the part read).
- MEASURED (we listed the wheel contents with HTTP range requests, 12 Dec 2026): the Windows wheel installed by a plain `pip install torch`
  from PyPI (torch-2.15.0-cp313-cp313-win_amd64.whl, 127 MB, 9 DLLs) contains NO CUDA libraries (no cudart, cublas, cudnn, torch_cuda.dll,
  c10_cuda.dll): it is CPU-only. The CUDA build from download.pytorch.org/whl/cu132 (torch-2.15.0+cu132-cp313-cp313-win_amd64.whl) is 2,108 MB,
  12,389 files, 37 DLLs, and CONTAINS cudart64_13.dll, cublas64_13.dll, cublasLt64_13.dll, cudnn64_9.dll (+ cudnn_adv/cnn), cufft64_12.dll,
  nvrtc64_130_0.dll, c10_cuda.dll, torch_cuda.dll, and its metadata lists no nvidia/cuda Requires-Dist for Windows. Therefore: the CUDA wheel ships
  its own CUDA runtime, so the separate "CUDA Toolkit" installer is NOT needed to RUN PyTorch; the NVIDIA DRIVER is (it provides the GPU interface;
  reasoning, not quoted from a doc).
- PyTorch wheel indexes (download.pytorch.org/whl/, 12 Dec 2026): Windows builds exist under cpu, cu118, cu121, cu124, cu126, cu128, cu129, cu130, cu132,
  cu134. Newest torch per index: cu126 2.14.1; cu128 2.11.0; cu129 2.9.0; cu130 2.14.1; cu132 2.15.0; cu134 2.15.0; cpu 2.15.0. Python tags: cu132/cu134 and cpu
  cover cp313 and cp314 and cp315. Install pattern: `python -m pip install torch --index-url https://download.pytorch.org/whl/cu132`.
  (We could NOT read pytorch.org/get-started/locally in usable form; tell the learner to confirm the command there. Which index suits the learner's
  DRIVER is unknown: choose from `nvidia-smi`'s "CUDA UMD Version"/"CUDA Version" and tell the learner to pick an index whose CUDA version
  is not higher than that; that selection rule is our advice, not a quoted rule.)
- Verified in the installed CPU torch 2.15.0 on a Mac: `torch.cuda.is_available()` -> False, `torch.backends.mps.is_available()` -> True,
  `torch.cuda.OutOfMemoryError`, `torch.cuda.synchronize`, `torch.cuda.get_device_capability`, `torch.cuda.mem_get_info`, `torch.cuda.max_memory_allocated`
  all exist. dtype facts printed by torch.finfo: fp16 max 65504, eps 0.0009765625; bf16 max 3.3895e38, eps 0.0078125; fp32 max 3.4028e38, eps 1.19e-07.
## Git, tools
- gitforwindows.org (12 Dec 2026): "Version 2.56.1.2"; a Download link to the latest GitHub release; no winget command shown on the page.
- Not verified, so do not state them: any `winget` package id, the Windows Terminal/PowerShell version, VS Code settings, Windows 11 menu paths.
## Data
- datasets/penguins.csv = seaborn project's copy of the Palmer penguins (github.com/mwaskom/seaborn-data), 344 rows x 7 columns; missing:
  bill_length 2, bill_depth 2, flipper 2, body_mass 2, sex 11; species Adelie 152 / Gentoo 124 / Chinstrap 68. The palmerpenguins authors state the
  data are available under CC-0 (allisonhorst.github.io/palmerpenguins, read 12 Dec 2026): Horst AM, Hill AP, Gorman KB (2020) palmerpenguins R package v0.1.0;
  original: Gorman KB, Williams TD, Fraser WR (2014), "Ecological sexual dimorphism and environmental variability within a community of Antarctic
  penguins", PLoS ONE 9(3):e90081.
- datasets/tickets_raw.csv (synthetic, 2,080 rows x 13 cols; seed 11) with datasets/tickets_raw_truth.json (planted problems; the learner must be told
  it is a spoiler). Measured in the file: 60 exact duplicate rows; 20 rows repeating a ticket_id with a different channel; plan spellings: 12 variants
  (pro/Pro/PRO/' pro ' ...), 325 rows not exactly lower-case; created_at in two formats (165 rows day-first dd/mm/yyyy HH:MM, the rest ISO), of which
  the two formats use different separators (ISO uses '-', day-first uses '/'), so a row's format is recognisable from its shape; but 66 of the day-first rows have day <= 12, so a parser that guesses month-first for '/' dates would silently read them as the WRONG date (a lesson-worthy trap: measure it, do not assume); 277 open tickets (rows) have no resolution time or satisfaction;
  satisfaction == 9 on 90 rows (a sentinel for "declined"); 6 distinct tickets with a negative first response (7 rows); first_response_min blank on ~5%,
  country blank on ~3%. Unit errors: 12 planted (minutes entered as hours, x60); a fixed '> 500' test finds only some of them, but a test relative to the
  ticket's PRIORITY (closed ticket slower than 10 x the median for its priority) finds exactly the 12 with no false alarm (verified, examples/m03/tickets_pipeline.py).
  The day-first dates: of the 165 day-first rows, parsing them as MONTH-first raises an error on 99 (day > 12) and silently gives a DIFFERENT date on 65 (measured), and the
  same date on only 1. pandas reads it as 2080 x 13.
- seaborn.pydata.org palette tutorial (12 Dec 2026): the six variants are called deep, muted, pastel, bright, dark and colorblind; "be mindful that not
  everyone sees colors the same way"; use another cue such as shape; qualitative palettes use hue to separate categories, sequential palettes use
  luminance for ordered values, diverging palettes use two hues around a meaningful midpoint.
## From earlier lessons
- Dartmouth proposal 31 Aug 1955; GPT-3 paper abstract: 175 billion parameters, ten times more than any earlier non-sparse language model (Brown et al.,
  arXiv 2005.14165, v1 28 May 2020); InstructGPT paper: 1.3B-parameter InstructGPT outputs preferred over 175B GPT-3 (arXiv 2203.02155, v1 4 Mar 2022);
  Attention Is All You Need arXiv 1706.03762 v1 12 Jun 2017; ChatGPT announced 30 Nov 2022, fine-tuned from a GPT-3.5-series model, trained with RLHF.
## Our own measurements (Mac, Apple M5, macOS, Python 3.13.18 unless stated) -- NOT the learner's hardware; never present as such
- tools/capture.py stored outputs under examples/*/out/. gpu_check.py on this Mac used Apple's MPS backend, not CUDA.
## Could not be fetched / not verified (do not use)
- pytorch.org/get-started/locally (page markup only), PyTorch CUDA notes page (404 / empty), Nature "Points of view: Color blindness", Intel ARK page
  for the i7-12650HX (redirect), a Git for Windows winget command.

## A finished shared artefact (do not rewrite it)
- examples/m03/tickets_pipeline.py: load_raw(), parse_created_at(), clean(raw) -> (df, report); main() writes datasets/tickets_clean.csv. Verified against the generator's
  planted truth: 60 exact duplicates and 20 repeated ids dropped, 6 negative first responses and 88 satisfaction==9 values set missing, 12/12 unit errors fixed (none
  missed, no false alarms), plan counts equal the true counts {free 1080, pro 673, enterprise 247}, 2,000 rows out. The pandas lessons TEACH how to reach each step; they
  import clean() for later lessons instead of re-implementing it. If you find a defect in it, report it (do not silently edit).
- httpx 0.29.0 has `httpx.MockTransport`; an AsyncClient(transport=MockTransport(handler), base_url=...) runs fully in-process (verified), so async/API lessons never need
  the network, a key, or a real server. Say so in the lesson; show the real-API call shape as code the learner will use in phase 2, clearly marked not run here.
