"""
Master curriculum for the Backend Engineering Academy  -  the ONE place that defines the course shape.

Everything else is generated from this file by tools/build.py:
  assets/js/curriculum.js   (sidebar, dashboard, pager, progress tracking)
  <module>/index.html       (module landing pages)
  roadmap.md, PROGRESS.md

A lesson counts as "ready" automatically when its HTML file exists; nothing here needs a status flag.
Module numbers (m01..m17) follow the original brief and never change.
STUDY_ORDER is the recommended order, and it deliberately differs from the numbering in a few places.
"""

PROJECT = {
    "name": "CampusHub",
    "tagline": "A multi-school management platform: students, teachers, classes, grades, fees, timetables, notifications.",
}

# Recommended study order (module ids). Differences from numeric order, and why:
#   testing (m15) right after both frameworks, because you have just written code worth testing
#   caching (m09) before messaging (m08), because Redis is the gentler first step and the project hits slow reads before it needs events
#   Linux/DevOps (m11) before Docker (m10), because containers ARE Linux processes with extra isolation
STUDY_ORDER = ["m01", "m02", "m03", "m04", "m05", "m06", "m07", "m15", "m09", "m08",
               "m11", "m10", "m12", "m13", "m14", "m16", "m17"]

PHASES = [
    dict(id="p1", name="Foundations", milestone="Trace one web request end to end, naming every layer it crosses, and explain why a server with 200 threads can still fall over.", blurb="How computers, operating systems and networks actually work. Everything later stands on this.", modules=["m01", "m02"]),
    dict(id="p2", name="Core backend engineering", milestone="Run CampusHub on PostgreSQL with correct transactions, layered code, and login with role-based access, with no known injection or access-control holes.", blurb="Structure an application, store data correctly, and know who is calling you.", modules=["m03", "m04", "m05"]),
    dict(id="p3", name="Frameworks & quality", milestone="Both frameworks serve the same API contract, and a test suite (including Testcontainers) runs green in under two minutes.", blurb="Apply the core ideas in Spring Boot and FastAPI, and prove the code works.", modules=["m06", "m07", "m15"]),
    dict(id="p4", name="Scale & decouple", milestone="Cut a hot endpoint's latency with a measured Redis cache, and publish grade events through an outbox that survives crashes and duplicates.", blurb="Make it fast with caches, then make it resilient with events.", modules=["m09", "m08"]),
    dict(id="p5", name="Ship & run", milestone="git push builds, tests, containerises and deploys CampusHub to a Kubernetes cluster, and you can roll it back in minutes.", blurb="Linux, pipelines, containers and Kubernetes: how code reaches production.", modules=["m11", "m10", "m12"]),
    dict(id="p6", name="Production-grade", milestone="Place every component on AWS deliberately, then find a staged production fault using only logs, metrics and traces.", blurb="Cloud, distributed-systems theory, and the ability to see inside a running system.", modules=["m13", "m14"]),
    dict(id="p7", name="Think like an architect", milestone="Defend a full system design for 4 million users in 45 minutes, and run a production-readiness review on CampusHub.", blurb="Design whole systems and handle the problems that only appear at scale.", modules=["m16", "m17"]),
]


def L(slug, title, covers, h=2.0):
    """One lesson: file slug, title, what it covers from the brief, estimated study hours (reading + hands-on)."""
    return dict(slug=slug, title=title, covers=covers, hours=h)


MODULES = [
    dict(
        id="m01", num=1, slug="fundamentals", color="blue", needs=[],
        title="Computer Science & Backend Fundamentals", short="Fundamentals",
        summary="What actually happens when a computer runs your code: CPU, memory, the operating system, the runtime, and how a server does many things at once.",
        outcomes=["Explain why a program is slow in terms of CPU, memory and I/O instead of guessing",
                  "Predict what a thread pool, a heap, or a garbage collector will do under load",
                  "Choose between blocking, threaded and asynchronous designs for a given workload"],
        stage=("Stage 0: The seed", "CampusHub starts as a tiny Java program. You measure it, make it fail on purpose, and learn to read what the machine is doing. The login rush at 8:00 on Monday morning is the first problem you model."),
        lessons=[
            L("cpu-memory-storage", "CPU, memory & storage: how a computer runs a program", "How computers execute programs; CPU, RAM, storage; caches and the memory hierarchy", 2.5),
            L("os-processes-syscalls", "The operating system, processes & system calls", "Operating systems; processes; system calls; how applications communicate with the OS"),
            L("compilation-runtimes", "From source code to running program: compilers, interpreters & runtimes", "Compilation, interpretation and runtime environments; the JVM and CPython"),
            L("stack-heap-gc", "Stack, heap & garbage collection", "Stack vs heap; memory management; garbage collection"),
            L("threads-concurrency", "Threads, concurrency & parallelism", "Threads; concurrency vs parallelism; multithreading; race conditions; the GIL", 2.5),
            L("thread-pools", "Thread pools: how a server handles many requests", "Thread pools; thread-per-request servers; queues, sizing and back-pressure", 2.5),
            L("sync-vs-async", "Synchronous vs asynchronous programming", "Synchronous vs asynchronous; blocking vs non-blocking; event loops; virtual threads", 2.5),
        ]),
    dict(
        id="m02", num=2, slug="networking", color="teal", needs=["m01"],
        title="Networking & Web Fundamentals", short="Networking",
        summary="Follow a request from the browser to your server and back: DNS, TCP, TLS, HTTP, proxies, load balancers, and the design of APIs that survive real clients.",
        outcomes=["Trace any web request hop by hop and say where time and failures can occur",
                  "Read HTTP and TLS traffic and diagnose connection problems with real tools",
                  "Design REST APIs with sensible versioning, pagination and rate limits"],
        stage=("Stage 1: Talking HTTP", "CampusHub gets a public hostname, TLS, and a reverse proxy in front. The first REST API (students and classes) is designed on paper before a line of code."),
        lessons=[
            L("internet-client-server", "How the internet works: clients, servers, IP addresses, ports & sockets", "How the internet works; client-server architecture; IP addresses, ports and sockets"),
            L("dns", "DNS: how names become addresses", "DNS and domain resolution"),
            L("tcp-udp", "TCP vs UDP: reliable and unreliable delivery", "TCP vs UDP; the TCP handshake; connection lifecycle"),
            L("http", "HTTP in depth: the request-response lifecycle", "HTTP request-response lifecycle; methods; status codes; headers", 2.5),
            L("https-tls", "HTTPS, TLS & certificates", "HTTP vs HTTPS; TLS and SSL; certificate chains"),
            L("cookies-sessions-cors", "Cookies, sessions & CORS", "Headers, cookies and sessions; CORS"),
            L("proxies-load-balancers", "Reverse proxies, forward proxies & load balancers", "Reverse and forward proxies; load balancers; balancing algorithms"),
            L("rest-api-design", "REST API design: resources, versioning & pagination", "REST and its design principles; API versioning; pagination; idempotency", 3.0),
            L("rate-limiting-websockets", "Rate limiting & WebSockets", "Rate limiting; WebSockets and real-time communication"),
        ]),
    dict(
        id="m03", num=3, slug="backend-architecture", color="green", needs=["m01", "m02"],
        title="Backend Architecture & Application Design", short="Architecture",
        summary="What a backend application is made of, why it is layered, how requests move through it, and how to keep it changeable as it grows.",
        outcomes=["Structure a backend so that business rules are separate from web and database details",
                  "Explain dependency injection, middleware and exception handling from first principles",
                  "Judge when a monolith, a modular monolith or microservices is the right call"],
        stage=("Stage 2: Structure", "The CampusHub monolith takes shape as a layered Spring Boot application with clear module boundaries (students, academics, billing) so it can be split later if needed."),
        lessons=[
            L("request-lifecycle", "What happens inside a backend application: the request lifecycle", "What exactly happens inside a backend application; request lifecycle"),
            L("layered-architecture", "Layered architecture: controllers, services, repositories, DTOs & validation", "Controller, Service and Repository; layered architecture; DTOs and entity models; validation", 3.0),
            L("dependency-injection", "Dependency injection & inversion of control", "Dependency injection; inversion of control"),
            L("middleware-errors", "Middleware, filters & exception handling", "Middleware and filters; exception handling"),
            L("config-logging", "Configuration management & logging", "Configuration management; logging"),
            L("solid-patterns", "SOLID & the design patterns backend engineers actually use", "SOLID principles; design patterns commonly used in backend development", 3.0),
            L("monolith-vs-microservices", "Monolith, modular monolith & microservices", "Monolithic vs microservices; modular monolith"),
            L("clean-hexagonal-events", "Clean architecture, hexagonal architecture & event-driven design", "Clean architecture; hexagonal architecture; event-driven architecture"),
        ]),
    dict(
        id="m04", num=4, slug="databases", color="amber", needs=["m01", "m03"],
        title="Database Engineering", short="Databases",
        summary="How databases store, find and protect data: schemas, indexes, transactions, isolation, locking, and the techniques that let them scale.",
        outcomes=["Design a schema that enforces its own rules and read an execution plan to fix a slow query",
                  "Choose an isolation level and locking strategy by reasoning about the anomalies they allow",
                  "Explain when replication, partitioning or sharding is justified and what it costs"],
        stage=("Stage 3: Persistence", "CampusHub moves from in-memory lists to PostgreSQL. Enrolling a student into a class with limited seats becomes the running example for transactions, locks and race conditions."),
        lessons=[
            L("why-databases", "Why databases exist: relational vs NoSQL", "What databases are and why we need them; relational vs NoSQL"),
            L("sql-fundamentals", "SQL fundamentals with PostgreSQL & MySQL", "SQL fundamentals; PostgreSQL and MySQL", 3.0),
            L("schema-design", "Schema design: keys, relationships, constraints & normalization", "Tables, relationships and constraints; primary and foreign keys; normalization", 3.0),
            L("indexes", "Indexes and how they work internally", "Indexes and how they work internally"),
            L("query-plans", "Query execution plans & query optimization", "Query execution plans; database performance optimization", 2.5),
            L("transactions-acid", "Transactions & ACID", "Transactions and ACID properties"),
            L("isolation-levels", "Isolation levels & concurrency anomalies", "Isolation levels; dirty reads, non-repeatable reads, phantom reads", 2.5),
            L("locks-deadlocks", "Locks, deadlocks & optimistic vs pessimistic locking", "Locks and deadlocks; optimistic vs pessimistic locking", 2.5),
            L("pooling-migrations", "Connection pooling & database migrations", "Connection pooling; database migrations"),
            L("replication-sharding", "Replication, partitioning & sharding", "Read replicas and replication; partitioning and sharding", 2.5),
        ]),
    dict(
        id="m05", num=5, slug="security", color="red", needs=["m02", "m03", "m04"],
        title="Authentication & Security", short="Security",
        summary="Who is calling, what are they allowed to do, and how attackers will try to abuse you: passwords, sessions, JWT, OAuth 2.0, RBAC, and the classic web vulnerabilities.",
        outcomes=["Implement login, token issuing, validation, refresh and logout and say where each step can be attacked",
                  "Pick the right flow for browser apps, mobile apps and service-to-service calls",
                  "Recognise and prevent injection, XSS, CSRF and broken access control"],
        stage=("Stage 4: Identity", "CampusHub gets registration and login, JWT access and refresh tokens, and role-based access for administrators, teachers, students and parents, plus the first security review."),
        lessons=[
            L("authn-vs-authz", "Authentication vs authorization & thinking like an attacker", "Authentication vs authorization; threat modelling basics"),
            L("passwords-crypto", "Passwords & cryptography fundamentals", "Password hashing and salting; hashing algorithms; AES; RSA; encryption fundamentals", 3.0),
            L("sessions", "Session-based authentication", "Session-based authentication"),
            L("tokens-jwt", "Token-based authentication & the JWT lifecycle", "Token-based authentication; JWT architecture and lifecycle; access and refresh tokens", 3.0),
            L("oauth-oidc-pkce", "OAuth 2.0, OpenID Connect & PKCE", "OAuth 2.0; OpenID Connect; PKCE", 3.0),
            L("rbac-abac", "Access control: RBAC & ABAC", "RBAC and ABAC"),
            L("owasp-web-vulns", "Web vulnerabilities: OWASP Top 10, SQL injection, XSS & CSRF", "CSRF, XSS and SQL injection; OWASP Top 10", 3.0),
            L("api-security-secrets", "API security, secrets management & secure coding", "API security; secrets management; secure coding practices"),
        ]),
    dict(
        id="m06", num=6, slug="java-spring", color="violet", needs=["m01", "m03", "m04", "m05"],
        title="Java & Spring Boot Backend Engineering", short="Java & Spring",
        summary="What Spring is doing for you behind every annotation: the JVM, the container, auto-configuration, the MVC pipeline, JPA and Hibernate, transactions and security.",
        outcomes=["Debug a Spring application by reasoning about the container, proxies and the request pipeline",
                  "Explain what Hibernate sends to the database and avoid N+1 queries and lazy-loading traps",
                  "Write asynchronous, transactional, secure Spring code with confidence"],
        stage=("Stage 5: Spring in depth", "The CampusHub monolith is hardened: JPA mappings reviewed, transactions defined at the right boundaries, Spring Security wired to the JWT design, async work separated from request threads."),
        lessons=[
            L("jvm-memory-model", "JVM architecture & the Java memory model", "JVM architecture; Java memory model", 3.0),
            L("collections-generics-exceptions", "Collections, generics & exception handling", "Collections and generics; exception handling"),
            L("streams-functional", "Streams & functional programming", "Streams and functional programming"),
            L("java-concurrency", "Concurrency in Java: executors, CompletableFuture & virtual threads", "Multithreading and concurrency; CompletableFuture; executors and thread pools", 3.0),
            L("spring-core-ioc", "Spring Core: the IoC container & dependency injection", "Spring Core; dependency injection and IoC", 3.0),
            L("spring-boot-autoconfig", "Spring Boot: auto-configuration, profiles & properties", "Spring Boot auto-configuration; Spring configuration; profiles and environment properties", 2.5),
            L("spring-mvc-lifecycle", "Spring MVC request lifecycle, filters & interceptors", "Spring MVC request lifecycle; filters and interceptors", 2.5),
            L("spring-data-jpa-hibernate", "Spring Data JPA & Hibernate internals", "Spring Data JPA; Hibernate internals", 3.5),
            L("spring-transactions", "Transaction management in Spring", "Transaction management", 2.5),
            L("spring-security", "Spring Security", "Spring Security", 3.0),
            L("spring-async-retry", "Async processing, scheduling & Spring Retry", "Async processing; Spring Retry"),
            L("testing-spring", "Testing Spring applications", "Testing Spring applications", 2.5),
        ]),
    dict(
        id="m07", num=7, slug="python-fastapi", color="pink", needs=["m01", "m03", "m04", "m05"],
        title="Python & FastAPI Backend Engineering", short="Python & FastAPI",
        summary="The same backend ideas in Python: ASGI, async/await, Pydantic validation, dependency injection, SQLAlchemy, and how FastAPI turns type hints into an API.",
        outcomes=["Explain how a FastAPI request travels from Uvicorn to your function and back",
                  "Use async correctly and avoid blocking the event loop",
                  "Build validated, authenticated, tested APIs with Pydantic and SQLAlchemy"],
        stage=("Stage 5b: A reporting service", "Report-card generation and analytics move into a separate FastAPI service. This is CampusHub's first service boundary, and your first real cross-service contract."),
        lessons=[
            L("python-for-backend", "Python for backend engineers: runtime, typing & packaging", "Python backend fundamentals"),
            L("asgi-fastapi-lifecycle", "ASGI, Uvicorn & the FastAPI request lifecycle", "FastAPI architecture; ASGI and Uvicorn; request lifecycle", 2.5),
            L("python-async", "Async and await in Python", "Async and await", 2.5),
            L("pydantic", "Pydantic: validation & serialization", "Pydantic"),
            L("fastapi-dependencies", "Dependency injection in FastAPI", "Dependency injection"),
            L("sqlalchemy-async", "SQLAlchemy & async database operations", "SQLAlchemy; async database operations", 3.0),
            L("middleware-background-errors", "Middleware, background tasks & exception handling", "Middleware; background tasks; exception handling"),
            L("fastapi-auth", "Authentication & authorization in FastAPI", "Authentication and authorization"),
            L("testing-fastapi", "Testing FastAPI applications", "Testing FastAPI applications"),
        ]),
    dict(
        id="m08", num=8, slug="messaging", color="teal", needs=["m03", "m04", "m06"],
        title="Messaging & Event-Driven Systems", short="Messaging",
        summary="Why systems talk through messages instead of calls, how Kafka really works, and the hard parts: delivery guarantees, duplicates, retries, ordering and consistency.",
        outcomes=["Explain partitions, consumer groups and offsets well enough to size and debug a Kafka topic",
                  "Design consumers that are safe under retries and duplicate delivery",
                  "Use the transactional outbox to publish events without losing or inventing them"],
        stage=("Stage 8: Events", "Publishing a grade now emits an event. Notifications, audit logging and report generation each react independently, and failures in one no longer slow down the others."),
        lessons=[
            L("why-async-messaging", "Why asynchronous communication: queues & brokers", "Why asynchronous communication is needed; message queues; message brokers"),
            L("kafka-architecture", "Kafka architecture: brokers, topics & partitions", "Kafka architecture; topics and partitions", 2.5),
            L("producers-consumers", "Producers, consumers & consumer groups", "Producers and consumers; consumer groups", 2.5),
            L("offsets-delivery-guarantees", "Offsets & delivery guarantees", "Offset management; at-most-once, at-least-once and exactly-once semantics", 2.5),
            L("retries-dlq", "Retries & dead letter queues", "Retry mechanisms; Dead Letter Queues"),
            L("idempotency-consistency", "Idempotency & eventual consistency", "Idempotency; eventual consistency"),
            L("transactional-outbox", "The transactional outbox pattern", "Transactional outbox pattern", 2.5),
            L("event-driven-in-practice", "Event-driven architecture in practice", "Event-driven architecture; event design and schemas"),
        ]),
    dict(
        id="m09", num=9, slug="caching", color="amber", needs=["m02", "m04", "m06"],
        title="Caching & Performance Engineering", short="Caching & performance",
        summary="Why caches work, where they bite, and how to find out what is actually slow: Redis, invalidation, CDNs, profiling and honest benchmarks.",
        outcomes=["Decide what to cache, for how long, and how it will be invalidated before writing any code",
                  "Prevent stampedes and stale-data bugs in a distributed cache",
                  "Find a real bottleneck with profiling and measure the effect of a fix"],
        stage=("Stage 7: Speed", "Timetable and report-card reads dominate CampusHub traffic. You baseline them, add Redis cache-aside, measure the result, and write down how each cached value is invalidated."),
        lessons=[
            L("caching-fundamentals", "Caching fundamentals: why it works and the cache-aside pattern", "What caching is and why it matters; cache-aside; TTL"),
            L("redis-fundamentals", "Redis fundamentals", "Redis fundamentals", 2.5),
            L("write-strategies-invalidation", "Write-through, write-behind & cache invalidation", "Write-through and write-behind; cache invalidation"),
            L("distributed-caching", "Distributed caching, consistency & stampedes", "Distributed caching; cache consistency"),
            L("cdn-http-caching", "CDNs & HTTP caching", "CDN"),
            L("latency-throughput", "Latency vs throughput & application performance", "Latency vs throughput; application performance optimization; database bottlenecks"),
            L("profiling-benchmarking", "Profiling & benchmarking", "Memory and CPU profiling; benchmarking", 2.5),
        ]),
    dict(
        id="m10", num=10, slug="docker", color="blue", needs=["m01", "m02", "m11"],
        title="Docker & Containerization", short="Docker",
        summary="What a container really is (a Linux process with boundaries), what Docker adds, and how to build small, secure, debuggable images for real applications.",
        outcomes=["Explain containers in terms of namespaces, cgroups and layered filesystems",
                  "Write efficient, secure multi-stage Dockerfiles",
                  "Run and debug a full multi-service stack with Docker Compose"],
        stage=("Stage 10: Containers", "CampusHub, its FastAPI service, PostgreSQL, Redis and Kafka run together from one docker compose command, and the pipeline starts publishing images."),
        lessons=[
            L("virtualization-containers", "Virtualization, virtual machines & containers", "What virtualization is; virtual machines vs containers; what Docker actually solves"),
            L("docker-architecture", "Docker architecture: images, containers & registries", "Docker architecture; images vs containers; container registries"),
            L("dockerfile-layers", "Dockerfiles, layers, caching & multi-stage builds", "Dockerfile; Docker layers and caching; multi-stage builds", 3.0),
            L("volumes-networking-env", "Volumes, networking & environment variables", "Volumes; networking; environment variables"),
            L("docker-compose", "Docker Compose", "Docker Compose", 2.5),
            L("container-security", "Container security", "Container security"),
            L("containerizing-debugging", "Containerizing a real application & debugging containers", "Debugging containers; real-world application containerization", 3.0),
        ]),
    dict(
        id="m11", num=11, slug="linux-devops", color="green", needs=["m01", "m02"],
        title="Linux & DevOps Fundamentals", short="Linux & DevOps",
        summary="The operating environment of every production backend: Linux, the shell, Git, build tools, CI/CD pipelines, deployment strategies, Terraform and first monitoring.",
        outcomes=["Work confidently on a Linux server: files, permissions, processes, signals, SSH",
                  "Build a CI/CD pipeline that tests, packages and deploys with a rollback path",
                  "Describe infrastructure as code and choose a safe deployment strategy"],
        stage=("Stage 9: The pipeline", "Every push to CampusHub is built and tested automatically, versioned artifacts are stored, and a deployment can be rolled back in minutes. Infrastructure is described in Terraform."),
        lessons=[
            L("linux-architecture-filesystem", "Linux architecture, filesystem & permissions", "Linux architecture; filesystem; permissions"),
            L("shell-processes-signals-ssh", "The shell, processes, signals, environment variables & SSH", "Processes and signals; shell commands; environment variables; SSH", 3.0),
            L("git-internals-branching", "Git internals & branching strategies", "Git internals and branching strategies", 2.5),
            L("build-tools", "Build tools: Maven & Gradle", "Build tools such as Maven and Gradle"),
            L("cicd-github-actions", "CI/CD fundamentals & GitHub Actions", "CI/CD fundamentals; GitHub Actions; build pipelines; automated testing pipelines", 3.0),
            L("jenkins-artifacts", "Jenkins & artifact management", "Jenkins; artifact management"),
            L("deployment-strategies", "Deployment strategies: rolling, blue-green, canary & rollbacks", "Deployment strategies; blue-green deployment; canary deployment; rollbacks", 2.5),
            L("terraform-iac", "Infrastructure as Code & Terraform", "Infrastructure as Code; Terraform fundamentals", 3.0),
            L("monitoring-alerting-basics", "Monitoring & alerting fundamentals", "Monitoring and alerting"),
        ]),
    dict(
        id="m12", num=12, slug="kubernetes", color="violet", needs=["m02", "m10"],
        title="Kubernetes & Container Orchestration", short="Kubernetes",
        summary="Why running containers by hand stops working, how the control loop at the heart of Kubernetes fixes it, and how to deploy, expose, configure, scale and debug real workloads.",
        outcomes=["Explain what happens between kubectl apply and a running, load-balanced pod",
                  "Configure probes, resources and autoscaling so a service survives load and failure",
                  "Diagnose a broken deployment systematically instead of by trial and error"],
        stage=("Stage 11: The cluster", "CampusHub runs as Deployments behind an Ingress, with config in ConfigMaps and Secrets, PostgreSQL as a StatefulSet, autoscaling on load, and a Helm chart for repeatable releases."),
        lessons=[
            L("why-k8s-architecture", "Why Kubernetes exists & how it is built", "Why Kubernetes exists; Kubernetes architecture; control plane and worker nodes", 2.5),
            L("pods", "Pods", "Pods"),
            L("deployments-replicasets", "Deployments & ReplicaSets", "Deployments; ReplicaSets", 2.5),
            L("services-ingress", "Services & Ingress", "Services; Ingress", 3.0),
            L("config-secrets-namespaces", "ConfigMaps, Secrets & namespaces", "ConfigMaps; Secrets; namespaces"),
            L("storage-statefulsets", "Persistent volumes & StatefulSets", "Persistent Volumes; StatefulSets"),
            L("daemonsets-jobs-cronjobs", "DaemonSets, Jobs & CronJobs", "DaemonSets; Jobs and CronJobs"),
            L("probes-resources-autoscaling", "Probes, resource requests & limits, and autoscaling", "Liveness, readiness and startup probes; resource requests and limits; autoscaling", 3.0),
            L("helm", "Helm & the deployment lifecycle", "Helm; Helm charts; Kubernetes deployment lifecycle", 2.5),
            L("k8s-troubleshooting", "Troubleshooting production deployments", "Troubleshooting production deployments", 3.0),
        ]),
    dict(
        id="m13", num=13, slug="cloud", color="teal", needs=["m02", "m04", "m08", "m12"],
        title="Cloud & Distributed Systems", short="Cloud & distributed",
        summary="Cloud building blocks on AWS, then the theory and patterns that make many machines behave like one reliable system: CAP, consistency, sagas, circuit breakers, HA and disaster recovery.",
        outcomes=["Lay out a VPC with public and private subnets and place each component deliberately",
                  "Reason about consistency, availability and partitions with the CAP theorem and consistency models",
                  "Apply timeouts, retries, circuit breakers and bulkheads without making outages worse"],
        stage=("Stage 12: Cloud & resilience", "CampusHub moves to AWS across multiple availability zones. A failing notification provider is simulated, and the system degrades gracefully instead of falling over."),
        lessons=[
            L("cloud-fundamentals", "Cloud computing fundamentals", "Cloud computing fundamentals; IaaS, PaaS and SaaS; regions and availability zones"),
            L("aws-networking", "AWS networking: VPC, subnets & security groups", "AWS fundamentals; VPC, subnets and networking", 3.0),
            L("aws-compute-storage-db", "AWS compute, storage & managed databases", "Compute and storage; managed databases; object storage", 3.0),
            L("scaling", "Horizontal vs vertical scaling", "Horizontal vs vertical scaling"),
            L("distributed-fundamentals-cap", "Distributed systems fundamentals, CAP & consistency models", "Distributed systems fundamentals; CAP theorem; consistency models", 3.0),
            L("distributed-transactions-sagas", "Distributed transactions & sagas", "Distributed transactions", 2.5),
            L("service-discovery", "Service discovery", "Service discovery"),
            L("resilience-patterns", "Resilience patterns: timeouts, retries, circuit breakers & bulkheads", "Circuit breakers; retry and timeout strategies; bulkheads", 3.0),
            L("ha-fault-tolerance-dr", "High availability, fault tolerance & disaster recovery", "Fault tolerance; high availability; disaster recovery"),
        ]),
    dict(
        id="m14", num=14, slug="observability", color="pink", needs=["m03", "m12"],
        title="Observability & Production Engineering", short="Observability",
        summary="How to see inside a running system: logs, metrics and traces, dashboards and alerts, service-level objectives, and a disciplined way to investigate incidents.",
        outcomes=["Instrument a service so that any request can be followed across every component",
                  "Define SLIs, SLOs and alerts that wake people up only for real problems",
                  "Investigate an incident from symptom to root cause and write a useful postmortem"],
        stage=("Stage 13: Seeing inside", "CampusHub emits structured logs, Prometheus metrics and OpenTelemetry traces. You define SLOs, then run a staged incident and find the cause using only your dashboards."),
        lessons=[
            L("logging", "Application logging", "Application logging"),
            L("metrics-prometheus-grafana", "Metrics, Prometheus & Grafana", "Metrics; Prometheus; Grafana", 3.0),
            L("tracing-opentelemetry", "Distributed tracing & OpenTelemetry", "Distributed tracing; OpenTelemetry", 3.0),
            L("elk-newrelic", "The ELK stack & New Relic", "ELK stack; New Relic fundamentals"),
            L("health-alerting-slo", "Health checks, alerting, SLI, SLO, SLA & error budgets", "Health checks; alerting; SLI, SLO and SLA; error budgets", 2.5),
            L("debugging-production", "Debugging production issues", "Production incident investigation; debugging production issues", 3.0),
            L("rca-postmortems", "Root cause analysis & postmortems", "Root cause analysis"),
        ]),
    dict(
        id="m15", num=15, slug="testing", color="green", needs=["m03", "m06"],
        title="Testing & Quality Engineering", short="Testing",
        summary="How to build confidence in code: the right mix of unit, integration, API, contract and end-to-end tests, and how to automate them without creating a maintenance burden.",
        outcomes=["Choose the cheapest test that gives real confidence for each kind of risk",
                  "Test against real databases and brokers with Testcontainers",
                  "Keep a suite fast, reliable and meaningful, not just high in coverage"],
        stage=("Stage 6: The quality gate", "CampusHub gets a layered test suite that runs in the pipeline, including Testcontainers for PostgreSQL and a contract test guarding the boundary with the reporting service."),
        lessons=[
            L("testing-strategy", "Testing strategy & the test pyramid", "Unit, integration, regression and end-to-end testing; test automation strategies"),
            L("unit-testing-mocking", "Unit testing, mocking & stubbing with JUnit and Mockito", "Unit testing; JUnit; Mockito; mocking and stubbing", 3.0),
            L("integration-testcontainers", "Integration testing & Testcontainers", "Integration testing; Testcontainers", 3.0),
            L("api-testing-rest-assured", "API testing with Rest Assured", "API testing; Rest Assured"),
            L("contract-testing", "Contract testing", "Contract testing"),
            L("e2e-regression", "End-to-end & regression testing", "End-to-end testing; regression testing"),
            L("coverage-sonarqube", "Coverage, code quality & SonarQube", "Test coverage; code quality; SonarQube"),
        ]),
    dict(
        id="m16", num=16, slug="system-design", color="amber", needs=["m02", "m04", "m08", "m09", "m13"],
        title="System Design & Scalability", short="System design",
        summary="A repeatable method for turning vague requirements into a defensible architecture, practised on the classic problems: URL shortener, notifications, chat, file storage and auth.",
        outcomes=["Run a design discussion: clarify requirements, estimate capacity, sketch, then go deep where it matters",
                  "Justify every component with the requirement it serves and the trade-off it creates",
                  "Design five classic systems end to end and compare their bottlenecks"],
        stage=("Stage 14: Scale design", "What if CampusHub had 5,000 schools and 4 million users? You size it with back-of-envelope maths, find the first three bottlenecks and design around them."),
        lessons=[
            L("design-approach", "How to approach a system design problem", "How to approach system design problems; functional and non-functional requirements"),
            L("capacity-estimation", "Requirements & capacity estimation", "Capacity estimation"),
            L("api-data-hld-lld", "API design, database design, high-level & low-level design", "API design; database design; component diagrams; high-level design; low-level design", 3.0),
            L("scaling-building-blocks", "Scaling building blocks: load balancing, caching & database scaling", "Load balancing; caching; database scaling; scalability and availability", 3.0),
            L("service-communication", "Microservice communication & distributed transactions", "Microservices communication; distributed transactions", 3.0),
            L("design-url-shortener", "Design: a URL shortener", "Designing URL shorteners", 3.0),
            L("design-notifications", "Design: a notification system", "Designing notification systems", 3.0),
            L("design-chat", "Design: a chat application", "Designing chat applications", 3.0),
            L("design-file-storage", "Design: a file storage system", "Designing file storage systems", 3.0),
            L("design-auth-system", "Design: large-scale authentication", "Designing large-scale authentication systems", 3.0),
        ]),
    dict(
        id="m17", num=17, slug="advanced-backend", color="slate", needs=["m05", "m13", "m14", "m16"],
        title="Advanced Backend Engineering", short="Advanced",
        summary="Problems that only appear in mature, large systems: multi-tenancy, gateways and meshes, multiple regions, zero trust, safe evolution of schemas and APIs, and cost.",
        outcomes=["Isolate tenants safely in shared infrastructure, including at the database row level",
                  "Evolve schemas, APIs and data stores without downtime or breaking consumers",
                  "Run a production-readiness review and justify cost trade-offs"],
        stage=("Stage 15: The platform", "CampusHub becomes a true multi-tenant platform: each school is a tenant with isolated data, an API gateway fronts every service, and a second region provides recovery."),
        lessons=[
            L("multi-tenancy-rls", "Multi-tenancy & row-level security", "Multi-tenancy; row-level security", 3.0),
            L("gateways-service-mesh", "API gateways & service mesh", "API gateways; service mesh", 2.5),
            L("multi-region", "Multi-region architectures", "Multi-region architectures", 3.0),
            L("zero-trust-security-architecture", "Zero trust & security architecture", "Zero-trust architecture; security architecture", 2.5),
            L("feature-flags-compatibility", "Feature flags & backward compatibility", "Feature flags; backward compatibility"),
            L("schema-evolution-migrations", "Schema evolution & large-scale migrations", "Schema evolution; large-scale migrations", 3.0),
            L("resilience-engineering", "Resilience engineering", "Resilience engineering"),
            L("cost-production-readiness", "Cost optimization & production readiness", "Cost optimization; production readiness", 2.5),
        ]),
]

# Folders from the original brief that are not modules.
EXTRA_SECTIONS = ["projects", "diagrams", "exercises", "interview-preparation"]

# Hours reserved per module for applying the lessons to CampusHub (the capstone work).
PROJECT_HOURS_PER_MODULE = 4.0
