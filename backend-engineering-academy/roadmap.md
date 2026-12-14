# Backend Engineering Academy: learning roadmap

17 modules · about 468.5 hours · roughly 50 weeks at 10 h/week. Open `roadmap.html` for diagrams.

## Phases and milestones

| Phase | Modules | Effort | At 10 h/week | Milestone |
|---|---|---|---|---|
| 1. Foundations | M1, M2 | 49.5 h | weeks 1-5 | Trace one web request end to end, naming every layer it crosses, and explain why a server with 200 threads can still fall over. |
| 2. Core backend engineering | M3, M4, M5 | 83 h | weeks 6-14 | Run CampusHub on PostgreSQL with correct transactions, layered code, and login with role-based access, with no known injection or access-control holes. |
| 3. Frameworks & quality | M6, M7, M15 | 88.5 h | weeks 15-23 | Both frameworks serve the same API contract, and a test suite (including Testcontainers) runs green in under two minutes. |
| 4. Scale & decouple | M9, M8 | 47 h | weeks 24-28 | Cut a hot endpoint's latency with a measured Redis cache, and publish grade events through an outbox that survives crashes and duplicates. |
| 5. Ship & run | M11, M10, M12 | 84 h | weeks 29-37 | git push builds, tests, containerises and deploys CampusHub to a Kubernetes cluster, and you can roll it back in minutes. |
| 6. Production-grade | M13, M14 | 54 h | weeks 38-43 | Place every component on AWS deliberately, then find a staged production fault using only logs, metrics and traces. |
| 7. Think like an architect | M16, M17 | 62.5 h | weeks 44-50 | Defend a full system design for 4 million users in 45 minutes, and run a production-readiness review on CampusHub. |

## Recommended order

| # | Module | Needs | Note |
|---|---|---|---|
| 1 | M1 Computer Science & Backend Fundamentals | - |  |
| 2 | M2 Networking & Web Fundamentals | M1 |  |
| 3 | M3 Backend Architecture & Application Design | M1, M2 |  |
| 4 | M4 Database Engineering | M1, M3 |  |
| 5 | M5 Authentication & Security | M2, M3, M4 |  |
| 6 | M6 Java & Spring Boot Backend Engineering | M1, M3, M4, M5 |  |
| 7 | M7 Python & FastAPI Backend Engineering | M1, M3, M4, M5 |  |
| 8 | M15 Testing & Quality Engineering | M3, M6 | Placed right after both frameworks, while you still remember the code you want to test. |
| 9 | M9 Caching & Performance Engineering | M2, M4, M6 | Before messaging: caching is the gentler first scaling step, and CampusHub hits slow reads before it needs events. |
| 10 | M8 Messaging & Event-Driven Systems | M3, M4, M6 | After caching: events are a bigger conceptual jump and need databases and a framework in your head. |
| 11 | M11 Linux & DevOps Fundamentals | M1, M2 | Before Docker: a container is a Linux process with extra isolation, so Linux has to come first. |
| 12 | M10 Docker & Containerization | M1, M2, M11 |  |
| 13 | M12 Kubernetes & Container Orchestration | M2, M10 |  |
| 14 | M13 Cloud & Distributed Systems | M2, M4, M8, M12 |  |
| 15 | M14 Observability & Production Engineering | M3, M12 |  |
| 16 | M16 System Design & Scalability | M2, M4, M8, M9, M13 |  |
| 17 | M17 Advanced Backend Engineering | M5, M13, M14, M16 |  |

## Dependency chains

- Operating systems → processes and threads → concurrency → asynchronous programming → request handling → thread pools → performance
- Networking → HTTP → REST → reverse proxy → load balancer → API gateway → microservices
- SQL → transactions → indexes → connection pooling → database scaling → distributed systems

## Folder structure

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

## CampusHub stages

| Module | Stage | What changes |
|---|---|---|
| M1 | Stage 0: The seed | CampusHub starts as a tiny Java program. You measure it, make it fail on purpose, and learn to read what the machine is doing. The login rush at 8:00 on Monday morning is the first problem you model. |
| M2 | Stage 1: Talking HTTP | CampusHub gets a public hostname, TLS, and a reverse proxy in front. The first REST API (students and classes) is designed on paper before a line of code. |
| M3 | Stage 2: Structure | The CampusHub monolith takes shape as a layered Spring Boot application with clear module boundaries (students, academics, billing) so it can be split later if needed. |
| M4 | Stage 3: Persistence | CampusHub moves from in-memory lists to PostgreSQL. Enrolling a student into a class with limited seats becomes the running example for transactions, locks and race conditions. |
| M5 | Stage 4: Identity | CampusHub gets registration and login, JWT access and refresh tokens, and role-based access for administrators, teachers, students and parents, plus the first security review. |
| M6 | Stage 5: Spring in depth | The CampusHub monolith is hardened: JPA mappings reviewed, transactions defined at the right boundaries, Spring Security wired to the JWT design, async work separated from request threads. |
| M7 | Stage 5b: A reporting service | Report-card generation and analytics move into a separate FastAPI service. This is CampusHub's first service boundary, and your first real cross-service contract. |
| M15 | Stage 6: The quality gate | CampusHub gets a layered test suite that runs in the pipeline, including Testcontainers for PostgreSQL and a contract test guarding the boundary with the reporting service. |
| M9 | Stage 7: Speed | Timetable and report-card reads dominate CampusHub traffic. You baseline them, add Redis cache-aside, measure the result, and write down how each cached value is invalidated. |
| M8 | Stage 8: Events | Publishing a grade now emits an event. Notifications, audit logging and report generation each react independently, and failures in one no longer slow down the others. |
| M11 | Stage 9: The pipeline | Every push to CampusHub is built and tested automatically, versioned artifacts are stored, and a deployment can be rolled back in minutes. Infrastructure is described in Terraform. |
| M10 | Stage 10: Containers | CampusHub, its FastAPI service, PostgreSQL, Redis and Kafka run together from one docker compose command, and the pipeline starts publishing images. |
| M12 | Stage 11: The cluster | CampusHub runs as Deployments behind an Ingress, with config in ConfigMaps and Secrets, PostgreSQL as a StatefulSet, autoscaling on load, and a Helm chart for repeatable releases. |
| M13 | Stage 12: Cloud & resilience | CampusHub moves to AWS across multiple availability zones. A failing notification provider is simulated, and the system degrades gracefully instead of falling over. |
| M14 | Stage 13: Seeing inside | CampusHub emits structured logs, Prometheus metrics and OpenTelemetry traces. You define SLOs, then run a staged incident and find the cause using only your dashboards. |
| M16 | Stage 14: Scale design | What if CampusHub had 5,000 schools and 4 million users? You size it with back-of-envelope maths, find the first three bottlenecks and design around them. |
| M17 | Stage 15: The platform | CampusHub becomes a true multi-tenant platform: each school is a tenant with isolated data, an API gateway fronts every service, and a second region provides recovery. |
