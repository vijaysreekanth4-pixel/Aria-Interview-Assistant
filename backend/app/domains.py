"""Job domains the interviewer supports. Each has default skills and its own evaluation rubric."""

DOMAINS: dict[str, dict] = {
    "Software Engineering": {
        "skills": ["Python", "Data Structures and Algorithms", "REST APIs", "SQL", "Git", "Problem solving"],
        "rubric": ["Technical accuracy", "Depth of understanding", "Code / design quality", "Problem-solving approach", "Communication"],
    },
    "Data Science": {
        "skills": ["Python", "Statistics", "Machine Learning", "SQL", "Data visualization"],
        "rubric": ["Statistical reasoning", "Modelling choices", "Data handling", "Business impact", "Communication"],
    },
    "Machine Learning / AI": {
        "skills": ["Machine Learning", "Deep Learning", "LLM / RAG", "Python", "Model evaluation"],
        "rubric": ["Technical accuracy", "Model and data reasoning", "Evaluation and metrics", "Production awareness", "Communication"],
    },
    "Product Management": {
        "skills": ["Product strategy", "User research", "Prioritization", "Metrics", "Stakeholder management"],
        "rubric": ["Customer focus", "Structured thinking", "Prioritization and trade-offs", "Data-driven decisions", "Communication"],
    },
    "DevOps / Cloud": {
        "skills": ["Cloud and DevOps", "Docker", "CI/CD", "Linux", "Monitoring"],
        "rubric": ["Technical accuracy", "Reliability mindset", "Automation", "Security awareness", "Communication"],
    },
    "QA / Software Testing": {
        "skills": ["Test design", "Automation testing", "API testing", "Bug reporting", "SQL"],
        "rubric": ["Test coverage thinking", "Tool knowledge", "Attention to detail", "Defect analysis", "Communication"],
    },
    "Cybersecurity": {
        "skills": ["Network security", "Web application security", "Threat analysis", "Incident response", "Linux"],
        "rubric": ["Technical accuracy", "Threat modelling", "Practical defence", "Ethics and compliance", "Communication"],
    },
    "Data Analytics": {
        "skills": ["SQL", "Excel", "Data visualization", "Statistics", "Business understanding"],
        "rubric": ["Analytical accuracy", "Tool proficiency", "Insight generation", "Business impact", "Communication"],
    },
    "Frontend / Web Development": {
        "skills": ["JavaScript", "React", "HTML/CSS", "REST APIs", "Performance"],
        "rubric": ["Technical accuracy", "UI / UX sense", "Code quality", "Debugging approach", "Communication"],
    },
    "Mobile Development": {
        "skills": ["Mobile development", "UI design", "REST APIs", "App performance", "Testing"],
        "rubric": ["Technical accuracy", "Platform knowledge", "User experience", "Code quality", "Communication"],
    },
    "UI / UX Design": {
        "skills": ["User research", "Wireframing and prototyping", "Visual design", "Usability testing", "Design systems"],
        "rubric": ["User empathy", "Design process", "Visual and interaction quality", "Handling feedback", "Communication"],
    },
    "SAP / ERP": {
        "skills": ["SAP ABAP", "SAP RAP and CDS", "Debugging", "Integration", "Problem solving"],
        "rubric": ["Technical accuracy", "SAP module knowledge", "Performance awareness", "Problem-solving approach", "Communication"],
    },
    "Human Resources": {
        "skills": ["Recruitment", "Employee relations", "HR policies", "Communication", "Behavioral"],
        "rubric": ["People judgement", "Policy knowledge", "Conflict handling", "Professionalism", "Communication"],
    },
    "Sales and Marketing": {
        "skills": ["Customer communication", "Negotiation", "Digital marketing", "Market research", "Behavioral"],
        "rubric": ["Persuasion", "Customer understanding", "Results orientation", "Creativity", "Communication"],
    },
}

DEFAULT_DOMAIN = "Software Engineering"


def rubric_for(domain: str) -> list[str]:
    return DOMAINS.get(domain, DOMAINS[DEFAULT_DOMAIN])["rubric"]
