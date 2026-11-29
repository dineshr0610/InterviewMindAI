"""Synthetic, labelled resumes for Stage 1 evaluation.

All names, companies and projects are fictional. Labels use the role-skill vocabulary in
app/resume_processing/data/technical_roles.json:

* ``must_detect``      skills the resume clearly evidences (explicit or a specific instance)
* ``must_not_detect``  skills the resume does NOT evidence, chosen to catch false positives
                       (ordinary words, related-but-different technologies, skills-list padding)
* ``implied_only``     skills that may be reported only as partial (implied) evidence
* ``relevant_roles``   roles this resume should match well; ``unrelated_roles`` should score low
"""

from __future__ import annotations

CASES = [
    {
        "id": "strong_backend",
        "text": """Alex Rivera
Senior Backend Engineer

SUMMARY
Backend engineer building payment services in Go and TypeScript.

EXPERIENCE
Backend Engineer, Northwind Payments (2021 - 2024)
- Built REST APIs in Go and Node.js with Express serving 2M requests per day
- Designed the PostgreSQL schema and added Redis caching that cut p95 latency by 40%
- Introduced Kafka consumers for settlement events and JWT based authentication
- Implemented role-based access control for the admin API

PROJECTS
Ledger Service
- Containerised with Docker and deployed via GitHub Actions
- Used distributed locks to prevent double spending under concurrent writes

SKILLS
Go, TypeScript, Node.js, Express, PostgreSQL, Redis, Kafka, Docker, Git
""",
        "relevant_roles": ["Backend Developer"],
        "unrelated_roles": ["Data Analyst", "AI Engineer"],
        "must_detect": ["Go", "TypeScript", "Node.js", "Express.js", "PostgreSQL", "Redis", "Docker", "Git",
                        "REST API", "Caching", "Message Queues", "SQL", "Authentication", "Authorization",
                        "Concurrency", "Backend Development"],
        "must_not_detect": ["Java", "C#", "Spring Boot", "Django", ".NET", "MongoDB"],
        "implied_only": ["API Design"],
    },
    {
        "id": "strong_frontend",
        "text": """Priya Natarajan (fictional)
Frontend Developer

EXPERIENCE
Frontend Developer, Brightloom (2020 - 2024)
- Built a design-system of accessible React components with TypeScript and Tailwind CSS
- Managed client state with Redux and routing with React Router
- Improved Lighthouse accessibility score from 71 to 98 (WCAG 2.1 AA)
- Wrote unit tests with Jest and React Testing Library and end-to-end tests with Cypress

PROJECTS
Realtime Dashboard
- Next.js app consuming a REST API, using Promises and async/await for data fetching
- Bundled with Vite; profiled rendering in Chrome DevTools

SKILLS
JavaScript, TypeScript, HTML, CSS, React, Next.js, Redux, Tailwind CSS, Jest, Cypress, Git, npm
""",
        "relevant_roles": ["Frontend Developer", "Full Stack Developer"],
        "unrelated_roles": ["Database Developer", "ML Engineer"],
        "must_detect": ["JavaScript", "TypeScript", "HTML", "CSS", "React", "Next.js", "Redux", "React Router",
                        "Tailwind CSS", "Jest", "Cypress", "React Testing Library", "Git", "npm", "Vite",
                        "Chrome DevTools", "Promises"],
        "must_not_detect": ["Angular", "Vue", "Webpack"],
        "implied_only": [],
    },
    {
        "id": "full_stack",
        "text": """Jordan Lee
Full Stack Developer

EXPERIENCE
Software Engineer, Fictional Labs (2019 - 2024)
- Developed full stack features with React on the frontend and Node.js/Express on the backend
- Modelled data in MongoDB and PostgreSQL; implemented OAuth login
- Built responsive pages with HTML and CSS for mobile and desktop

PROJECTS
Team Planner
- Django REST backend with a React client, deployed with Docker

SKILLS
JavaScript, Python, React, Node.js, Express, Django, MongoDB, PostgreSQL, Docker, Git, HTML, CSS
""",
        "relevant_roles": ["Full Stack Developer", "Frontend Developer", "Backend Developer"],
        "unrelated_roles": ["Data Analyst"],
        "must_detect": ["JavaScript", "Python", "React", "Node.js", "Express.js", "Django", "MongoDB", "PostgreSQL",
                        "Docker", "Git", "HTML", "CSS", "Authentication"],
        "must_not_detect": ["Java", "Next.js", "Redis", "Webpack"],
        "implied_only": [],
    },
    {
        "id": "ml_engineer",
        "text": """Sam Okafor
Machine Learning Engineer

EXPERIENCE
ML Engineer, Datawise (2020 - 2024)
- Trained gradient boosted models with XGBoost and scikit-learn for churn classification
- Built feature engineering pipelines in Python and SQL over PostgreSQL
- Tuned hyperparameters with cross-validation and tracked experiments in MLflow
- Packaged models in Docker for batch scoring

PROJECTS
Demand Forecasting
- Regression models in PyTorch; evaluated with MAE and RMSE

SKILLS
Python, SQL, scikit-learn, XGBoost, PyTorch, MLflow, Docker, Git
""",
        "relevant_roles": ["ML Engineer", "AI Engineer"],
        "unrelated_roles": ["Frontend Developer"],
        "must_detect": ["Python", "SQL", "Scikit-Learn", "XGBoost", "PyTorch", "MLflow", "Docker", "Git",
                        "PostgreSQL", "Classification", "Regression", "Feature Engineering", "Cross-Validation"],
        "must_not_detect": ["TensorFlow", "C++", "Unsupervised Learning"],
        "implied_only": [],
    },
    {
        "id": "devops_cloud",
        "text": """Morgan Hale
DevOps Engineer

EXPERIENCE
DevOps Engineer, Cloudpeak (2018 - 2024)
- Provisioned AWS infrastructure with Terraform and configured hosts with Ansible
- Ran Kubernetes clusters and built CI/CD pipelines in Jenkins and GitHub Actions
- Set up Prometheus and Grafana dashboards for observability and on-call alerting
- Wrote Bash and Python automation scripts

SKILLS
AWS, Terraform, Ansible, Kubernetes, Docker, Jenkins, GitHub Actions, Prometheus, Grafana, Bash, Python, Git
""",
        "relevant_roles": ["DevOps / Cloud Engineer"],
        "unrelated_roles": ["Frontend Developer", "Data Analyst"],
        "must_detect": ["Terraform", "Ansible", "Kubernetes", "Docker", "Jenkins", "GitHub Actions", "Prometheus",
                        "Grafana", "Bash", "Python", "Git", "CI/CD", "Cloud Platforms", "Containerization", "Observability"],
        "must_not_detect": ["Go"],
        "implied_only": [],
    },
    {
        "id": "java_spring",
        "text": """Chen Wei
Java Developer

EXPERIENCE
Java Developer, Orbit Bank (2017 - 2024)
- Built Spring Boot microservices with Spring MVC and Hibernate on Oracle and MySQL
- Fixed multithreading bugs and tuned JVM garbage collection for low-latency trading APIs
- Wrote JUnit tests and managed builds with Maven and Gradle

SKILLS
Java, Spring Boot, Hibernate, Maven, Gradle, JUnit, Oracle, MySQL, Git
""",
        "relevant_roles": ["Java Developer", "Backend Developer"],
        "unrelated_roles": ["Data Analyst", "Frontend Developer"],
        "must_detect": ["Java", "Spring Boot", "Spring MVC", "Hibernate", "Maven", "Gradle", "JUnit", "Oracle",
                        "MySQL", "Git", "Multithreading", "Microservices", "Garbage Collection", "Concurrency"],
        "must_not_detect": ["Python", "Go", "Django"],
        "implied_only": [],
    },
    {
        "id": "python_backend",
        "text": """Ravi Kumar
Python Developer

EXPERIENCE
Python Developer, Fictional Health (2019 - 2024)
- Built async FastAPI services with asyncio and type hints, backed by PostgreSQL and Redis
- Wrote pytest suites and packaged internal libraries with Poetry
- Migrated a Flask monolith to FastAPI microservices running in Docker

SKILLS
Python, FastAPI, Flask, asyncio, PostgreSQL, Redis, pytest, Docker, Git
""",
        "relevant_roles": ["Python Developer", "Backend Developer"],
        "unrelated_roles": ["Frontend Developer"],
        "must_detect": ["Python", "FastAPI", "Flask", "Asyncio", "PostgreSQL", "Redis", "pytest", "Docker", "Git",
                        "Microservices"],
        "must_not_detect": ["Django", "Java", "Go"],
        "implied_only": [],
    },
    {
        "id": "alternative_names",
        "text": """Dana Cruz
Software Engineer

EXPERIENCE
Engineer, Fictional Retail (2020 - 2024)
- Wrote JS and TS services on NodeJS talking to Postgres and Mongo
- Ran workloads on k8s; trained sklearn models; built ReactJS screens
- Golang worker for image resizing

SKILLS
JS, TS, NodeJS, ReactJS, Postgres, Mongo, k8s, sklearn, Golang
""",
        "relevant_roles": ["Full Stack Developer", "Backend Developer"],
        "unrelated_roles": ["Data Analyst"],
        "must_detect": ["JavaScript", "TypeScript", "Node.js", "React", "PostgreSQL", "MongoDB", "Go"],
        "must_not_detect": ["Java", "Python"],
        "implied_only": [],
    },
    {
        "id": "weak_evidence",
        "text": """Taylor Brooks
Aspiring Developer

SUMMARY
Passionate, hard-working, fast learner. Ready to go live on day one and grow with the team.

SKILLS
Python, Java, React, Docker, Kubernetes, AWS, Machine Learning, SQL

EDUCATION
B.Sc. Computer Science, Fictional University (2024)
""",
        "relevant_roles": [],
        "unrelated_roles": ["Backend Developer", "ML Engineer", "DevOps / Cloud Engineer"],
        "must_detect": ["Python", "Java", "React", "Docker", "Kubernetes", "SQL"],
        "must_not_detect": ["Go", "Spring Boot", "Terraform"],
        "implied_only": [],
        "max_relevant_score": 45,  # listed-only skills must not produce a strong match
    },
    {
        "id": "unrelated_chef",
        "text": """Morgan Ellis
Head Chef

EXPERIENCE
Head Chef, Fictional Bistro (2015 - 2024)
- Ran a kitchen of 12 cooks, designed seasonal menus and managed food cost
- Go-to person for catering events; trained staff in R&D of new recipes

SKILLS
Menu design, inventory management, food safety, team leadership
""",
        "relevant_roles": [],
        "unrelated_roles": ["Backend Developer", "Data Analyst", "DevOps / Cloud Engineer", "Frontend Developer"],
        "must_detect": [],
        "must_not_detect": ["Go", "R", "Design Patterns", "Data Analysis", "Schema Design"],
        "implied_only": [],
    },
    {
        "id": "data_analyst",
        "text": """Lina Park
Data Analyst

EXPERIENCE
Data Analyst, Fictional Commerce (2020 - 2024)
- Cleaned and analysed sales data in Python with pandas and NumPy; ran A/B tests
- Built Tableau and Power BI dashboards tracking weekly KPIs and metrics
- Wrote SQL in BigQuery and Snowflake; statistical analysis in R with ggplot2

SKILLS
Python, R, SQL, pandas, NumPy, Tableau, Power BI, Excel, BigQuery, Snowflake
""",
        "relevant_roles": ["Data Analyst"],
        "unrelated_roles": ["Frontend Developer", "Java Developer"],
        "must_detect": ["Python", "R", "SQL", "Pandas", "NumPy", "Tableau", "Power BI", "Excel", "BigQuery",
                        "Snowflake", "A/B Testing", "Dashboards", "Statistical Analysis"],
        "must_not_detect": ["Seaborn", "Matplotlib"],
        "implied_only": [],
    },
    {
        "id": "cybersecurity",
        "text": """Avery Stone
Security Analyst

EXPERIENCE
SOC Analyst, Fictional Defense (2019 - 2024)
- Monitored SIEM alerts, performed threat detection and incident response
- Hardened network security with firewall rules and IDS signatures
- Automated triage scripts in Python

SKILLS
Threat detection, network security, SIEM, Python, Linux
""",
        "relevant_roles": [],
        "unrelated_roles": ["Frontend Developer", "Data Analyst", "Java Developer"],
        "must_detect": ["Threat Detection", "Network Security", "Python"],
        "must_not_detect": ["Kubernetes", "Terraform", "Docker"],
        "implied_only": [],
    },
    {
        "id": "mobile_android",
        "text": """Kai Morgan
Android Developer

EXPERIENCE
Mobile Developer, Fictional Apps (2019 - 2024)
- Built Android apps in Kotlin with Jetpack Compose; integrated a REST API with Retrofit
- Published 4 apps to the Play Store; wrote unit tests with JUnit

SKILLS
Kotlin, Android, Jetpack Compose, Retrofit, JUnit, Git
""",
        "relevant_roles": [],
        "unrelated_roles": ["Data Analyst", "DevOps / Cloud Engineer", "ML Engineer"],
        "must_detect": ["REST API", "JUnit", "Git"],
        "must_not_detect": ["Java", "React", "JavaScript"],
        "implied_only": [],
    },
    {
        "id": "poorly_formatted",
        "text": "john doe backend dev worked at fictional co 2021-2024 built rest apis with django and postgresql "
                "used docker and redis wrote pytest tests also some react on the side skills python django "
                "postgresql docker redis git",
        "relevant_roles": ["Python Developer", "Backend Developer"],
        "unrelated_roles": ["Data Analyst"],
        "must_detect": ["Python", "Django", "PostgreSQL", "Docker", "Redis", "Git", "pytest"],
        "must_not_detect": ["Java", "Go"],
        "implied_only": [],
    },
    # ---- Added 2026-11-28 (real-world debugging): shapes seen in real student resumes ----------
    {
        "id": "fresher_mern_projects_only",
        "text": """Arun Fictional
Computer Science Student — Final Year

Summary
Aspiring full stack developer who enjoys building web apps with the MERN stack and Vue.js.

Education
B.E. Computer Science, Fictional Institute of Technology (2021 - 2025)

Technical Skills
JavaScript, HTML, CSS, Python, SQL, MongoDB, Git

Projects
TaskPilot — Full Stack Task Manager with Realtime Notifications and Role Based Access
Built a full stack task manager where teams create boards, assign tasks and get live updates
through websockets. Deployed for a student club.
• React frontend with Redux Toolkit for state management
• Node.js and Express REST API with JWT authentication
• MongoDB database with Mongoose models
taskpilot.example.app
Recipe Finder — Responsive Vue.js Web App
• Built with Vue.js and Tailwind using reusable components
• Fetched recipes from a public REST API with async/await
github.com/fictional/recipe-finder

Volunteering & Leadership
Coding Club Lead — Fictional Institute
• Organised weekly Python workshops for 40 juniors
""",
        "relevant_roles": ["Full Stack Developer", "Frontend Developer"],
        "unrelated_roles": ["Data Analyst", "DevOps / Cloud Engineer", "Java Developer"],
        "must_detect": ["JavaScript", "HTML", "CSS", "React", "Redux", "Node.js", "Express.js", "MongoDB",
                        "REST API", "Authentication", "Vue", "Tailwind CSS", "State Management",
                        "Responsive Web Design", "Git"],
        "must_not_detect": ["TypeScript", "Angular", "Java", "Docker", "Kubernetes", "Go"],
        "implied_only": [],
    },
    {
        "id": "ambiguous_terms",
        "text": """Sam Fictional
Operations Analyst

EXPERIENCE
Operations Analyst, Fictional Logistics (2019 - 2024)
- The go-to person for vendor escalations; helped the team go live with a new courier
- Worked with the R&D team on a C-level dashboard proposal
- Coordinated a Spring sale campaign and trained pickers to react quickly to stock-outs

SKILLS
Excel, PowerPoint, stakeholder communication
""",
        "relevant_roles": [],
        "unrelated_roles": ["Backend Developer", "Data Analyst", "Java Developer", "Frontend Developer"],
        "must_detect": ["Excel"],
        "must_not_detect": ["Go", "R", "C++", "Java", "Spring Boot", "React"],
        "implied_only": [],
    },
    {
        "id": "equivalent_names",
        "text": """Mei Fictional
Platform Engineer

EXPERIENCE
Platform Engineer, Fictional Cloud (2020 - 2024)
- Wrote services in Golang backed by Postgres and deployed them on k8s with Helm
- Automated infrastructure with Terraform on AWS and pipelines in GitHub Actions
- Built Grafana dashboards on Prometheus metrics for on-call

SKILLS
Golang, Postgres, k8s, Terraform, AWS, Docker, Linux, Bash
""",
        "relevant_roles": ["DevOps / Cloud Engineer"],
        "unrelated_roles": ["Data Analyst", "Frontend Developer"],
        "must_detect": ["Go", "Kubernetes", "Terraform", "Docker", "Bash", "GitHub Actions", "Prometheus", "Grafana"],
        "must_not_detect": ["Python", "Java", "React"],
        "implied_only": [],
    },
    {
        "id": "python_developer",
        "text": """Ravi Fictional
Python Developer

EXPERIENCE
Python Developer, Fictional Analytics (2020 - 2024)
- Built Django and FastAPI services with pytest test suites and type hints checked by mypy
- Wrote asyncio workers for batch imports and packaged internal libraries with Poetry
- Optimised SQL queries in PostgreSQL and cached hot paths in Redis

SKILLS
Python, Django, FastAPI, Flask, pytest, PostgreSQL, Redis, Docker, Git
""",
        "relevant_roles": ["Python Developer"],
        "unrelated_roles": ["Frontend Developer", "Data Analyst"],
        "must_detect": ["Python", "Django", "FastAPI", "Flask", "pytest", "PostgreSQL", "Redis", "Docker", "Git"],
        "must_not_detect": ["Java", "React", "Go", "Angular"],
        "implied_only": [],
    },
    {
        "id": "ai_engineer",
        "text": """Noor Haddad
AI Engineer

EXPERIENCE
AI Engineer, Fictional Labs (2021 - 2024)
- Built a RAG assistant with LangChain and a Pinecone vector database over 40k support articles
- Fine-tuned a Hugging Face transformer for intent classification with PyTorch
- Designed prompt engineering templates and an evaluation harness measuring answer faithfulness

PROJECTS
Document QA Bot
- Generated embeddings for PDFs and served LLM answers with citations

SKILLS
Python, PyTorch, LangChain, Hugging Face, Pinecone, NLP, Docker, Git
""",
        "relevant_roles": ["AI Engineer"],
        "unrelated_roles": ["Frontend Developer", "Database Developer", "Java Developer"],
        "must_detect": ["Python", "PyTorch", "LangChain", "Hugging Face", "Pinecone", "RAG", "Embeddings",
                        "Prompt Engineering", "Fine-tuning", "Natural Language Processing", "Docker", "Git"],
        "must_not_detect": ["TensorFlow", "Milvus", "C++", "Java"],
        "implied_only": [],
    },
    {
        "id": "database_developer",
        "text": """Tomas Varga
Database Developer

EXPERIENCE
Database Developer, Fictional Bank (2018 - 2024)
- Wrote T-SQL stored procedures and triggers for the payments ledger in SQL Server
- Designed normalized schemas (3NF) and indexing strategies; tuned slow queries with execution plans
- Managed transactions and isolation levels; configured replication to a reporting replica
- Built a nightly data warehouse load with SSIS

SKILLS
SQL, T-SQL, SQL Server, SSMS, PostgreSQL, Git
""",
        "relevant_roles": ["Database Developer"],
        "unrelated_roles": ["Frontend Developer", "AI Engineer", "ML Engineer"],
        "must_detect": ["SQL", "T-SQL", "SQL Server", "SSMS", "PostgreSQL", "Stored Procedures", "Triggers",
                        "Indexing", "Transactions", "Replication", "Git"],
        "must_not_detect": ["MongoDB", "Oracle", "PL/SQL", "MySQL"],
        "implied_only": [],
    },
]

ALL_ROLES = [
    "Python Developer", "Frontend Developer", "Java Developer", "Database Developer", "DevOps / Cloud Engineer",
    "Backend Developer", "Data Analyst", "AI Engineer", "ML Engineer", "Full Stack Developer",
]
