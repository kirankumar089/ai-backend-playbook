# Backend Engineering Academy

A self-paced course that teaches how complete enterprise backend systems are designed, built, deployed, secured, monitored, scaled and debugged.
Everything is taught through one evolving project, **CampusHub**: A multi-school management platform: students, teachers, classes, grades, fees, timetables, notifications.

## Start here

```bash
open index.html            # macOS; or just double-click it. No server, no internet needed.
```

- `index.html`: dashboard with your progress, every module, and search (press `/`).
- `roadmap.html` (or `roadmap.md`): the plan, study order, dependencies and timeline.
- `projects/campushub.html`: the project and how its architecture evolves.

## How a lesson is taught

Every lesson follows the same 14 steps: What is it? → Why does it exist? → What happens internally? → How does it work? → Visual explanation → Real-world analogy → Practical example → Real enterprise example → Common mistakes → When should we use it? → Alternatives & trade-offs → Interview perspective → Hands-on exercise → Senior engineer perspective.
Each module ends with a review page of interview questions, debugging scenarios and design decisions.

## Status

1 of 162 lessons written. See `PROGRESS.md`.

## Running the code examples

Java examples need JDK 21+, Python examples need Python 3.10+. Each lesson says which file to run.

```bash
cd examples/m01
javac -d /tmp/m01 *.java && java -cp /tmp/m01 RaceConditionDemo
python3 gil_demo.py
```

Timings quoted in lessons were measured on a 10-core Apple-silicon Mac. Yours will differ; the *ratios* and the *reasons* are what matter.

## Maintaining the academy

```bash
python3 tools/build.py      # regenerate pages from tools/curriculum.py and src/, run validation
python3 tools/verify.py     # open every page in headless Chrome: diagrams render, no script errors
```

Lesson authoring format: `tools/AUTHORING.md`.

## Layout

```
backend-engineering-academy/
  index.html                dashboard: progress, modules, search
  roadmap.html / roadmap.md   this plan
  README.md  PROGRESS.md
  assets/                   css, js, vendored mermaid + highlight.js (works offline)
  fundamentals/           module 1  Fundamentals  (1/8 ready)
  networking/             module 2  Networking  (0/10 ready)
  backend-architecture/   module 3  Architecture  (0/9 ready)
  databases/              module 4  Databases  (0/11 ready)
  security/               module 5  Security  (0/9 ready)
  java-spring/            module 6  Java & Spring  (0/13 ready)
  python-fastapi/         module 7  Python & FastAPI  (0/10 ready)
  messaging/              module 8  Messaging  (0/9 ready)
  caching/                module 9  Caching & performance  (0/8 ready)
  docker/                 module 10 Docker  (0/8 ready)
  linux-devops/           module 11 Linux & DevOps  (0/10 ready)
  kubernetes/             module 12 Kubernetes  (0/11 ready)
  cloud/                  module 13 Cloud & distributed  (0/10 ready)
  observability/          module 14 Observability  (0/8 ready)
  testing/                module 15 Testing  (0/8 ready)
  system-design/          module 16 System design  (0/11 ready)
  advanced-backend/       module 17 Advanced  (0/9 ready)
  projects/                 the CampusHub project, stage by stage
  diagrams/                 gallery of every diagram in the academy
  exercises/                every hands-on exercise in one place
  interview-preparation/    questions by module and level
  examples/                 runnable code that the lessons quote (Java 21, Python 3)
  src/                      lesson sources (tag-based HTML)
  tools/                    curriculum.py, build.py, verify.py, AUTHORING.md
```
