# Interview knowledge base

Aria retrieves from this file (through FAISS) when writing questions, model answers and grades.
Add a `## Skill name` section for any skill your roles use. The more specific, the better the questions.

## Python
Good questions: lists vs tuples vs sets; dictionaries and hashing; list comprehensions and generators; decorators; context managers (`with`); exceptions; virtual environments; the GIL and when to use threads, processes or asyncio; typing hints; writing tests with pytest.
Strong answers mention: mutability, time complexity (dict lookup O(1) average), memory benefit of generators, clean error handling, and real usage from their own projects.
Red flags: cannot explain code they claim to have written; confuses `is` with `==`; no idea how to debug.

## SQL
Good questions: INNER vs LEFT JOIN; GROUP BY with HAVING; indexes and when they slow writes; normalization (1NF–3NF); transactions and ACID; finding duplicates; second-highest salary; window functions (ROW_NUMBER, RANK).
Strong answers mention: choosing indexes from query patterns, EXPLAIN plans, avoiding SELECT *, parameterized queries to prevent SQL injection.

## MySQL
Good questions: InnoDB vs MyISAM; primary vs unique keys; composite indexes and the leftmost-prefix rule; slow query log; replication basics; connection pooling.
Strong answers mention: InnoDB row-level locking and transactions, utf8mb4 for full Unicode, backups (mysqldump, point-in-time recovery).

## REST APIs
Good questions: designing endpoints for a resource; HTTP verbs and status codes; idempotency; pagination; versioning; authentication (JWT, OAuth2); rate limiting; error format.
Strong answers mention: nouns for resources, 201 for create, 400 vs 401 vs 403 vs 404, PUT vs PATCH, validation, consistent error bodies, HTTPS.

## FastAPI
Good questions: dependency injection with Depends; Pydantic models for validation; async endpoints; background tasks; middleware; OpenAPI docs.
Strong answers mention: request/response models, status codes, separating routers, testing with TestClient.

## JavaScript
Good questions: var/let/const; closures; the event loop; promises vs async/await; `this`; equality (== vs ===); array methods (map, filter, reduce).
Strong answers mention: block scope, microtasks vs macrotasks, error handling with try/catch around await.

## React
Good questions: state vs props; useEffect dependencies; keys in lists; lifting state up; controlled inputs; performance (memo, useMemo, useCallback); fetching data; routing.
Strong answers mention: avoiding unnecessary re-renders, cleanup in effects, component composition, accessibility.

## HTML/CSS
Good questions: semantic HTML; box model; flexbox vs grid; responsive design with media queries; specificity; accessibility (labels, alt text, contrast).
Strong answers mention: mobile-first layouts, relative units, keyboard focus states.

## Machine Learning
Good questions: overfitting and how to prevent it; train/validation/test split; precision vs recall vs F1; bias–variance trade-off; feature scaling; handling imbalanced data; choosing a model.
Strong answers mention: cross-validation, regularization, the right metric for the business problem, data leakage.

## LLM / RAG
Good questions: what RAG is and why use it; chunking strategy; embeddings and vector databases (FAISS, Chroma, Pinecone); prompt design; hallucination reduction; evaluating answers; LangChain and LangGraph basics.
Strong answers mention: chunk size and overlap trade-offs, top-k retrieval, grounding answers in retrieved context with citations, guarding against prompt injection, measuring quality with test sets.

## Java
Good questions: OOP pillars; interfaces vs abstract classes; collections (ArrayList vs LinkedList, HashMap internals); exceptions (checked vs unchecked); multithreading basics; Spring Boot structure.
Strong answers mention: hashCode/equals contract, immutability, dependency injection.

## Data Structures and Algorithms
Good questions: arrays vs linked lists; stacks and queues; hash tables; trees and BST; graphs (BFS/DFS); sorting; Big-O; two-pointer and sliding-window techniques.
Strong answers mention: time and space complexity, edge cases, testing with small examples.

## Git
Good questions: merge vs rebase; resolving conflicts; branching strategy; reverting a bad commit; pull requests and code review.

## Cloud and DevOps
Good questions: Docker images vs containers; docker-compose; CI/CD pipeline steps; environment variables and secrets; basic AWS/Azure/GCP services; monitoring and logs.

## SAP ABAP
Good questions: internal tables and work areas; SELECT performance (FOR ALL ENTRIES, avoiding nested selects); classical vs ALV reports; BAPIs and RFCs; enhancements (user exits, BADIs); debugging; RAP (RESTful ABAP Programming) basics: CDS views, behavior definitions, managed vs unmanaged.

## Problem solving
Good questions: describe a hard bug and how you found it; how you break down an unclear task; a time you had to learn something fast.
Strong answers use STAR: Situation, Task, Action, Result, with a measurable result and what they learned.

## Communication
Assess clarity, structure, and whether the candidate answers the question asked. Good answers are concise, ordered (first, then, finally), and use examples. Note frequent filler words, very short answers, or rambling.

## Behavioral
Good questions: teamwork conflict; handling feedback; missing a deadline; why this role; strengths and weaknesses; where you see yourself in two years.
Strong answers are honest, specific, and show ownership and learning.

## Domain: Software Engineering
Cover fundamentals (data structures, complexity), one backend or full-stack project in depth, API and database design, testing, Git workflow and debugging. Strong candidates explain trade-offs, mention tests and edge cases, and describe their own contribution in team projects.

## Domain: Data Science
Cover the end-to-end workflow: problem framing, data cleaning, exploratory analysis, feature engineering, model choice, validation, and communicating results. Ask about a real dataset they worked with, how they handled missing values and imbalance, and which metric they chose and why.

## Domain: Machine Learning / AI
Cover model selection, training and evaluation, overfitting, metrics, and deployment. For LLM roles ask about RAG (chunking, embeddings, vector stores such as FAISS, top-k retrieval), prompt design, hallucination control, LangChain / LangGraph agents, and evaluating LLM output. Strong answers connect choices to data and to production constraints (latency, cost).

## Domain: Product Management
Cover product sense (design or improve a product for a user group), prioritization (RICE, MoSCoW, impact vs effort), metrics (north-star, funnel, retention), working with engineering and design, and handling a failed launch. Strong answers start from the user problem, state assumptions, and define success metrics.

## Domain: DevOps / Cloud
Cover Linux basics, Docker and container orchestration, CI/CD pipelines, infrastructure as code, cloud services, monitoring and alerting, incident handling, and secrets management. Strong answers talk about automation, rollback, least privilege and observability.

## Domain: QA / Software Testing
Cover test design techniques (boundary values, equivalence partitioning), test levels (unit, integration, system, regression), automation tools (Selenium, Playwright, pytest), API testing with Postman, writing clear bug reports, and severity vs priority.

## Domain: Cybersecurity
Cover the CIA triad, OWASP Top 10 (SQL injection, XSS, broken authentication), network security (firewalls, TLS, VPN), threat modelling, incident response steps, vulnerability scanning, and responsible disclosure. Strong answers balance attack knowledge with practical defence and ethics.

## Domain: Data Analytics
Cover SQL (joins, aggregation, window functions), Excel (pivot tables, lookups), dashboards (Power BI, Tableau), basic statistics, and turning data into business recommendations. Ask for an example where their analysis changed a decision.

## Domain: Frontend / Web Development
Cover HTML semantics, CSS layout (flexbox, grid, responsive design), JavaScript fundamentals, React state and effects, API integration, performance (bundle size, lazy loading), and accessibility.

## Domain: Mobile Development
Cover the app lifecycle, UI layouts, state management, offline storage, calling REST APIs, push notifications, performance and battery use, and publishing to the app stores (Android / iOS, Flutter or React Native).

## Domain: UI / UX Design
Cover the design process (research, personas, journeys, wireframes, prototypes, usability tests), visual hierarchy, accessibility, design systems, and handling stakeholder feedback. Ask them to walk through one case study.

## Domain: SAP / ERP
Cover ABAP fundamentals (internal tables, SELECT performance, modularization), reports and ALV, enhancements (BADIs, user exits), BAPIs and RFCs, debugging, CDS views and RAP (behavior definitions, managed vs unmanaged), Fiori basics, and working on support incidents with functional consultants.

## Domain: Human Resources
Cover recruitment and screening, onboarding, employee relations and conflict handling, performance management, HR policies and labour law basics, confidentiality, and HR metrics (attrition, time to hire).

## Domain: Sales and Marketing
Cover understanding customer needs, handling objections, negotiation, the sales funnel and CRM, digital marketing channels (SEO, social, email), campaign metrics (CTR, conversion, CAC), and a target they achieved.
