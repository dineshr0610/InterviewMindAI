"""Source of truth for the learning-resource dataset used by Stage 4 training plans.

Writes ``data/sources/training/learning_resources.json`` (an import source). Every resource is an official
documentation or well-known open learning page; ``--check-links`` verifies each
URL responds (records the date checked). Practice tasks are written for this
project and are suggestions, not validated curricula.

    python scripts/build_training_dataset.py --check-links
"""

from __future__ import annotations

import argparse
import datetime as dt
import json
from pathlib import Path

OUT = Path(__file__).resolve().parent.parent / "data" / "sources" / "training" / "learning_resources.json"


def t(tid, aliases, category, resources, practice):
    return {"id": tid, "aliases": aliases, "category": category,
            "resources": [{"title": a, "url": b, "type": "official_docs"} for a, b in resources],
            "practice": practice}


TOPICS = [
    t("python", ["python", "python fundamentals", "generators", "decorators", "asyncio", "gil", "metaclasses"], "language",
      [("Python Tutorial", "https://docs.python.org/3/tutorial/"), ("Python Standard Library", "https://docs.python.org/3/library/")],
      ["Implement a CLI tool using argparse and dataclasses", "Explain generators vs lists with a memory benchmark"]),
    t("javascript", ["javascript", "js", "event loop", "closures", "promises", "async/await"], "language",
      [("MDN JavaScript Guide", "https://developer.mozilla.org/en-US/docs/Web/JavaScript/Guide")],
      ["Write a promise-based retry helper with exponential backoff", "Explain the event loop using a setTimeout/Promise ordering example"]),
    t("typescript", ["typescript", "ts", "generics", "type narrowing"], "language",
      [("TypeScript Handbook", "https://www.typescriptlang.org/docs/handbook/intro.html")],
      ["Type an API client with generics and discriminated unions"]),
    t("java", ["java", "jvm", "garbage collection", "collections framework", "concurrency"], "language",
      [("Learn Java (dev.java)", "https://dev.java/learn/")],
      ["Implement a thread-safe bounded queue and explain its locking"]),
    t("react", ["react", "hooks", "useeffect", "state management", "virtual dom", "components"], "frontend",
      [("React: Learn", "https://react.dev/learn")],
      ["Build a data-fetching component handling loading, error and race conditions", "Profile and remove an unnecessary re-render"]),
    t("html_css", ["html", "css", "accessibility", "responsive design", "dom"], "frontend",
      [("MDN Learn Web Development", "https://developer.mozilla.org/en-US/docs/Learn")],
      ["Build an accessible form and check it with a screen reader"]),
    t("nodejs", ["node", "node.js", "express"], "backend",
      [("Node.js Learn", "https://nodejs.org/en/learn")],
      ["Build a REST endpoint with input validation and structured error responses"]),
    t("fastapi", ["fastapi", "pydantic", "uvicorn"], "backend",
      [("FastAPI Tutorial", "https://fastapi.tiangolo.com/tutorial/")],
      ["Add dependency-injected DB sessions and request validation to an API"]),
    t("django", ["django"], "backend",
      [("Django Getting Started", "https://docs.djangoproject.com/en/stable/intro/")],
      ["Model a one-to-many relationship and optimise its queries with select_related"]),
    t("spring", ["spring", "spring boot"], "backend",
      [("Spring Guides", "https://spring.io/guides")],
      ["Build a Spring Boot REST service with validation and tests"]),
    t("http_api", ["rest", "api", "api design", "http", "status codes", "idempotency"], "backend",
      [("MDN HTTP", "https://developer.mozilla.org/en-US/docs/Web/HTTP")],
      ["Design idempotent PUT/DELETE endpoints and document their status codes"]),
    t("sql", ["sql", "postgresql", "postgres", "mysql", "joins", "transactions", "query optimization", "database"], "data",
      [("PostgreSQL Tutorial", "https://www.postgresql.org/docs/current/tutorial.html"),
       ("PostgreSQL Indexes", "https://www.postgresql.org/docs/current/indexes.html")],
      ["Use EXPLAIN ANALYZE to fix a slow query with the right index", "Explain isolation levels with a concurrent-update example"]),
    t("nosql", ["mongodb", "nosql", "redis", "caching"], "data",
      [("MongoDB Manual", "https://www.mongodb.com/docs/manual/"), ("Redis Docs", "https://redis.io/docs/latest/")],
      ["Add a read-through cache with a clear invalidation rule"]),
    t("dsa", ["algorithms", "data structures", "hash maps", "stacks", "sorting", "sliding window", "recursion", "complexity", "big o", "dynamic programming"], "fundamentals",
      [("CP-Algorithms", "https://cp-algorithms.com/"), ("Python collections module", "https://docs.python.org/3/library/collections.html")],
      ["Solve 2 sliding-window and 2 hash-map problems, stating time/space complexity before coding"]),
    t("system_design", ["system design", "scalability", "microservices", "load balancing", "distributed systems", "architecture"], "design",
      [("System Design Primer", "https://github.com/donnemartin/system-design-primer")],
      ["Design a URL shortener and justify storage, caching and scaling choices"]),
    t("security", ["security", "authentication", "authorization", "jwt", "oauth", "csrf", "xss", "sql injection", "owasp"], "security",
      [("OWASP Top 10", "https://owasp.org/www-project-top-ten/"), ("OWASP Cheat Sheet Series", "https://cheatsheetseries.owasp.org/")],
      ["Threat-model one of your projects against the OWASP Top 10"]),
    t("testing", ["testing", "unit tests", "pytest", "tdd", "integration tests"], "engineering",
      [("pytest Getting Started", "https://docs.pytest.org/en/stable/getting-started.html")],
      ["Add unit and integration tests for one service, including a failure path"]),
    t("git", ["git", "version control"], "engineering",
      [("Pro Git book", "https://git-scm.com/book/en/v2")],
      ["Practise an interactive history clean-up on a feature branch"]),
    t("docker", ["docker", "containers", "dockerfile", "container"], "devops",
      [("Docker Get Started", "https://docs.docker.com/get-started/")],
      ["Write a multi-stage Dockerfile and explain the image layers"]),
    t("kubernetes", ["kubernetes", "k8s", "helm", "orchestration"], "devops",
      [("Kubernetes Tutorials", "https://kubernetes.io/docs/tutorials/")],
      ["Deploy an app with a readiness probe and perform a rolling update and rollback"]),
    t("cicd", ["ci/cd", "ci", "cd", "github actions", "pipelines", "jenkins"], "devops",
      [("GitHub Actions Docs", "https://docs.github.com/en/actions")],
      ["Create a pipeline that runs tests and blocks merges on failure"]),
    t("cloud", ["aws", "azure", "gcp", "cloud", "terraform", "infrastructure as code"], "devops",
      [("AWS Documentation", "https://docs.aws.amazon.com/"), ("Terraform Tutorials", "https://developer.hashicorp.com/terraform/tutorials")],
      ["Provision a small environment with Terraform and destroy it cleanly"]),
    t("linux", ["linux", "bash", "shell", "networking", "logs"], "devops",
      [("GNU Bash Manual", "https://www.gnu.org/software/bash/manual/")],
      ["Write a log-parsing shell script and explain each pipeline stage"]),
    t("data_analysis", ["pandas", "numpy", "data analysis", "data cleaning", "excel", "visualization", "power bi", "tableau"], "data",
      [("pandas Getting Started", "https://pandas.pydata.org/docs/getting_started/index.html"),
       ("NumPy for Beginners", "https://numpy.org/doc/stable/user/absolute_beginners.html")],
      ["Clean a messy CSV, document each step and summarise findings in a chart"]),
    t("statistics", ["statistics", "probability", "hypothesis testing", "a/b testing", "regression"], "data",
      [("Khan Academy Statistics", "https://www.khanacademy.org/math/statistics-probability")],
      ["Explain a confidence interval and run a two-sample test on real data"]),
    t("machine_learning", ["machine learning", "ml", "scikit-learn", "model evaluation", "overfitting", "feature engineering", "precision", "recall"], "ml",
      [("scikit-learn Getting Started", "https://scikit-learn.org/stable/getting_started.html")],
      ["Train a baseline model with cross-validation and justify the evaluation metric"]),
    t("deep_learning", ["deep learning", "pytorch", "tensorflow", "neural networks", "transformers"], "ml",
      [("PyTorch Tutorials", "https://docs.pytorch.org/tutorials/")],
      ["Train a small network and diagnose under/overfitting from learning curves"]),
    t("llm_rag", ["llm", "rag", "embeddings", "prompt engineering", "langchain", "vector database", "generative ai", "genai"], "ai",
      [("Hugging Face Learn", "https://huggingface.co/learn"), ("Ollama Docs", "https://docs.ollama.com/")],
      ["Build a small RAG pipeline and measure retrieval quality on 20 labelled queries"]),
    t("communication", ["communication", "clarity", "structure", "confidence", "filler words", "conciseness"], "soft_skills",
      [],
      ["Answer 5 technical questions aloud using a definition -> mechanism -> example -> trade-off structure",
       "Record a 2-minute project walkthrough and remove filler words"]),
]


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--check-links", action="store_true")
    args = parser.parse_args()
    checked = None
    if args.check_links:
        import httpx

        failures = []
        with httpx.Client(follow_redirects=True, timeout=20, headers={"User-Agent": "InterviewMind-link-check"}) as client:
            for topic in TOPICS:
                for res in topic["resources"]:
                    try:
                        code = client.get(res["url"]).status_code
                    except httpx.HTTPError as exc:
                        code = type(exc).__name__
                    res["link_status"] = code
                    if code != 200:
                        failures.append((res["url"], code))
        checked = dt.date.today().isoformat()
        print("link failures:", failures or "none")
    doc = {
        "dataset": "InterviewMind learning resources",
        "version": "1.0.0",
        "generated_by": "scripts/build_training_dataset.py",
        "links_checked_on": checked,
        "notes": "Official documentation entry points plus project-written practice tasks. Suggestions only; "
                 "not a validated curriculum.",
        "topics": TOPICS,
    }
    OUT.parent.mkdir(parents=True, exist_ok=True)
    OUT.write_text(json.dumps(doc, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(TOPICS)} topics to {OUT}")


if __name__ == "__main__":
    main()
