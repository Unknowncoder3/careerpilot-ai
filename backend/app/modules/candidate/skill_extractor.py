import re

# Transparent baseline dictionary. Expand this list or replace with a validated NLP model later.
SKILL_TERMS = {
    "Python": ["python"],
    "SQL": ["sql", "structured query language"],
    "Excel": ["excel", "microsoft excel"],
    "Power BI": ["power bi"],
    "Tableau": ["tableau"],
    "Pandas": ["pandas"],
    "NumPy": ["numpy"],
    "Matplotlib": ["matplotlib"],
    "Scikit-learn": ["scikit-learn", "sklearn"],
    "TensorFlow": ["tensorflow"],
    "PyTorch": ["pytorch"],
    "Machine Learning": ["machine learning"],
    "Deep Learning": ["deep learning"],
    "Natural Language Processing": ["natural language processing", "nlp"],
    "Generative AI": ["generative ai", "genai"],
    "Large Language Models": ["large language model", "llm", "llms"],
    "RAG": ["retrieval augmented generation", "rag"],
    "Data Analysis": ["data analysis", "data analytics"],
    "Data Visualization": ["data visualization", "data visualisation"],
    "Statistics": ["statistics", "statistical analysis"],
    "C": ["c programming", "language c"],
    "C++": ["c++"],
    "Java": ["java"],
    "JavaScript": ["javascript"],
    "React": ["react", "react.js"],
    "Node.js": ["node.js", "nodejs"],
    "FastAPI": ["fastapi"],
    "Flask": ["flask"],
    "Django": ["django"],
    "PostgreSQL": ["postgresql", "postgres"],
    "MongoDB": ["mongodb"],
    "Docker": ["docker"],
    "Git": ["git", "github"],
    "Linux": ["linux"],
    "ETL": ["etl"],
    "Airflow": ["airflow", "apache airflow"],
    "AWS": ["amazon web services", "aws"],
    "Azure": ["microsoft azure", "azure"],
}


def extract_skills(text: str) -> list[str]:
    normalized = text.lower()
    found = []
    for skill, aliases in SKILL_TERMS.items():
        if any(re.search(r"(?<![a-z0-9])" + re.escape(alias) + r"(?![a-z0-9])", normalized) for alias in aliases):
            found.append(skill)
    return sorted(found)
