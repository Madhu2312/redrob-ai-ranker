"""
Configuration module for the Redrob AI Candidate Ranking Engine.

Encodes the deep understanding of the job description requirements,
skill taxonomies, scoring weights, and domain knowledge that drives
intelligent candidate ranking beyond simple keyword matching.
"""

from typing import Dict, List, Set

# =============================================================================
# SCORING WEIGHTS — How each dimension contributes to the final score
# =============================================================================
SCORING_WEIGHTS = {
    'career_trajectory': 0.30,    # What they've actually DONE (most important)
    'skills_match': 0.18,         # Skill relevance with trust weighting
    'behavioral_signals': 0.22,   # Availability and engagement signals
    'experience_band': 0.10,      # Years of experience fit
    'location_fit': 0.05,         # Location/logistics alignment
    'education_fit': 0.05,        # Education relevance
    'bonus_factors': 0.10,        # Certifications, GitHub, consulting penalty
}

# =============================================================================
# TITLE TIERS — Relevance of current/past titles to the AI Engineer role
# =============================================================================
# Tier 1: Directly relevant AI/ML roles (score: 1.0)
# Tier 2: Adjacent technical roles that could transition (score: 0.7)
# Tier 3: Technical but distant roles (score: 0.35)
# Tier 4: Non-technical roles (score: 0.05)

TITLE_TIER_1 = {
    'ai engineer', 'ml engineer', 'machine learning engineer',
    'nlp engineer', 'data scientist', 'research engineer',
    'research scientist', 'applied scientist', 'senior ai engineer',
    'senior ml engineer', 'senior machine learning engineer',
    'lead ml engineer', 'lead ai engineer', 'principal ml engineer',
    'staff ml engineer', 'senior data scientist', 'lead data scientist',
    'senior nlp engineer', 'junior ml engineer', 'junior ai engineer',
    'deep learning engineer', 'computer vision engineer',
    'senior research engineer', 'mlops engineer',
}

TITLE_TIER_2 = {
    'data engineer', 'backend engineer', 'software engineer',
    'senior software engineer', 'senior data engineer',
    'platform engineer', 'infrastructure engineer',
    'full stack engineer', 'senior backend engineer',
    'analytics engineer', 'lead software engineer',
    'staff engineer', 'principal engineer',
    'senior platform engineer', 'site reliability engineer',
    'devops engineer', 'cloud engineer',
}

TITLE_TIER_3 = {
    'qa engineer', 'test engineer', 'product manager',
    'technical product manager', 'engineering manager',
    'technical lead', 'tech lead', 'solutions architect',
    'system architect', 'database administrator',
    'business intelligence analyst', 'bi analyst',
    'frontend engineer', 'senior frontend engineer',
    'mobile developer', 'ios developer', 'android developer',
}

# Everything else is Tier 4 (non-technical: Marketing Manager, HR, Accountant, etc.)

TITLE_TIER_SCORES = {
    1: 1.0,
    2: 0.70,
    3: 0.35,
    4: 0.05,
}


def get_title_tier(title: str) -> int:
    """Determine the relevance tier of a job title."""
    title_lower = title.strip().lower()
    if title_lower in TITLE_TIER_1:
        return 1
    if title_lower in TITLE_TIER_2:
        return 2
    if title_lower in TITLE_TIER_3:
        return 3
    # Fuzzy matching for variants
    for t1 in TITLE_TIER_1:
        if t1 in title_lower or title_lower in t1:
            return 1
    for t2 in TITLE_TIER_2:
        if t2 in title_lower or title_lower in t2:
            return 2
    for t3 in TITLE_TIER_3:
        if t3 in title_lower or title_lower in t3:
            return 3
    return 4


# =============================================================================
# CAREER DESCRIPTION CONCEPT MATCHING
# Semantic categories of JD-relevant terms found in career descriptions
# =============================================================================

POSITIVE_CAREER_CONCEPTS = {
    'ranking_retrieval': {
        'terms': [
            'ranking', 'retrieval', 'search', 'recommendation',
            'matching', 'information retrieval', 'relevance',
            'bm25', 'inverted index', 'query', 'reranking',
            're-ranking', 'candidate retrieval', 'search engine',
            'search quality', 'learning to rank', 'learning-to-rank',
            'search relevance', 'personalization', 'collaborative filtering',
        ],
        'weight': 5.0,
    },
    'embeddings_vectors': {
        'terms': [
            'embedding', 'vector', 'semantic similarity',
            'sentence-transformer', 'sentence transformer',
            'faiss', 'milvus', 'pinecone', 'weaviate', 'qdrant',
            'dense retrieval', 'cosine similarity', 'vector database',
            'vector search', 'ann', 'approximate nearest',
            'similarity search', 'vector index', 'hnsw',
            'semantic search', 'dense vector',
        ],
        'weight': 5.0,
    },
    'nlp_text': {
        'terms': [
            'nlp', 'natural language', 'language model', 'llm',
            'transformer', 'bert', 'gpt', 'tokeniz', 'corpus',
            'sentiment', 'named entity', 'ner', 'text classification',
            'text processing', 'text mining', 'hugging face',
            'huggingface', 'spacy', 'nltk', 'word2vec',
            'attention mechanism', 'seq2seq', 'sequence to sequence',
            'text generation', 'summarization', 'question answering',
            'rag', 'retrieval augmented', 'prompt engineering',
            'prompt tuning', 'instruction tuning',
        ],
        'weight': 4.0,
    },
    'ml_production': {
        'terms': [
            'production', 'deployed', 'serving', 'inference',
            'real users', 'scale', 'latency', 'throughput',
            'model serving', 'mlops', 'ci/cd', 'monitoring',
            'real-time', 'api endpoint', 'microservice',
            'model deployment', 'production system',
            'production environment', 'shipped',
            'user-facing', 'end-to-end',
        ],
        'weight': 4.0,
    },
    'evaluation_metrics': {
        'terms': [
            'ndcg', 'mrr', 'map', 'precision', 'recall', 'f1',
            'a/b test', 'a/b testing', 'evaluation', 'metrics',
            'benchmark', 'offline evaluation', 'online evaluation',
            'accuracy', 'auc', 'roc', 'confusion matrix',
            'cross-validation', 'holdout', 'test set',
        ],
        'weight': 4.0,
    },
    'ml_training': {
        'terms': [
            'training', 'fine-tuning', 'fine-tune', 'model training',
            'neural network', 'deep learning', 'machine learning',
            'supervised', 'unsupervised', 'gradient',
            'loss function', 'backprop', 'hyperparameter',
            'epoch', 'batch size', 'learning rate', 'optimizer',
            'regularization', 'dropout', 'convolution', 'cnn',
            'rnn', 'lstm', 'gru', 'attention',
            'lora', 'qlora', 'peft', 'adapter',
        ],
        'weight': 3.5,
    },
    'data_engineering': {
        'terms': [
            'data pipeline', 'etl', 'spark', 'airflow', 'kafka',
            'streaming', 'batch processing', 'data warehouse',
            'feature engineering', 'feature store', 'dbt',
            'snowflake', 'redshift', 'bigquery', 'data lake',
            'pyspark', 'hadoop', 'data quality',
        ],
        'weight': 2.5,
    },
    'python_engineering': {
        'terms': [
            'python', 'pytorch', 'tensorflow', 'scikit-learn',
            'sklearn', 'numpy', 'pandas', 'scipy',
            'xgboost', 'lightgbm', 'catboost',
            'flask', 'fastapi', 'django',
            'jupyter', 'notebook', 'conda',
        ],
        'weight': 2.0,
    },
    'cloud_infra': {
        'terms': [
            'aws', 'gcp', 'azure', 'cloud', 'kubernetes',
            'docker', 'distributed', 'container',
            'sagemaker', 'vertex ai', 'ec2', 's3',
            'lambda', 'api gateway',
        ],
        'weight': 1.5,
    },
}

NEGATIVE_CAREER_CONCEPTS = {
    'accounting_finance': {
        'terms': [
            'accounting', 'financial reporting', 'tax filing',
            'audit', 'gaap', 'ind-as', 'general ledger', 'gl',
            'month-end close', 'statutory compliance',
            'fixed-asset register', 'accounts payable',
            'accounts receivable', 'bookkeeping', 'invoice',
            'balance sheet', 'profit and loss',
        ],
        'penalty': -3.0,
    },
    'mechanical_engineering': {
        'terms': [
            'mechanical engineering', 'cad', 'solidworks', 'creo',
            'fea', 'ansys', 'dfm', 'dfma', 'tooling',
            'production tooling', 'cnc', 'machining',
            'thermodynamics', 'fluid mechanics',
        ],
        'penalty': -3.0,
    },
    'civil_engineering': {
        'terms': [
            'civil engineer', 'construction', 'structural',
            'concrete', 'geotechnical', 'surveying',
            'building design', 'site inspection',
        ],
        'penalty': -3.0,
    },
    'marketing_content': {
        'terms': [
            'seo strategy', 'content writing', 'editorial',
            'editorial calendar', 'social media', 'brand identity',
            'brand design', 'copywriting', 'freelance writer',
            'packaging design', 'creative direction',
            'blog post', 'keyword research',
        ],
        'penalty': -2.5,
    },
    'customer_support': {
        'terms': [
            'customer support', 'support ticket', 'escalation',
            'tier-1', 'tier-2', 'knowledge base',
            'support agent', 'help desk', 'call center',
        ],
        'penalty': -2.5,
    },
    'hr_operations': {
        'terms': [
            'human resources', 'talent acquisition', 'onboarding',
            'employee engagement', 'performance review',
            'payroll', 'benefits administration',
        ],
        'penalty': -2.5,
    },
    'sales': {
        'terms': [
            'sales executive', 'lead generation', 'quota',
            'territory', 'cold call', 'sales pipeline',
            'business development', 'client acquisition',
        ],
        'penalty': -2.0,
    },
    'operations_logistics': {
        'terms': [
            'fulfillment', 'warehouse', 'picking', 'packing',
            'outbound', 'logistics', 'supply chain', 'inventory',
            'procurement', 'vendor management',
        ],
        'penalty': -2.0,
    },
}

# =============================================================================
# CONSULTING / SERVICES COMPANIES
# JD explicitly warns against pure consulting careers
# =============================================================================
CONSULTING_COMPANIES = {
    'tcs', 'infosys', 'wipro', 'accenture', 'cognizant', 'capgemini',
    'hcl', 'hcl technologies', 'tech mahindra', 'mindtree',
    'mphasis', 'l&t infotech', 'lti', 'ltimindtree',
    'hexaware', 'cyient', 'zensar', 'persistent systems',
    'sonata software', 'niit technologies', 'coforge',
    'birlasoft', 'mastek', 'happiest minds',
    'tata consultancy services', 'tata consultancy',
}

# =============================================================================
# SKILL CATEGORIES — Grouped by relevance to the JD
# =============================================================================
CORE_REQUIRED_SKILLS = {
    'nlp', 'natural language processing', 'information retrieval',
    'embeddings', 'sentence transformers', 'faiss', 'milvus',
    'pinecone', 'weaviate', 'qdrant', 'elasticsearch', 'opensearch',
    'python', 'ranking systems', 'search systems',
    'vector databases', 'semantic search', 'text mining',
}

STRONG_SIGNAL_SKILLS = {
    'lora', 'qlora', 'peft', 'fine-tuning llms', 'fine-tuning',
    'xgboost', 'lightgbm', 'learning to rank', 'pytorch',
    'tensorflow', 'huggingface', 'transformers', 'bert',
    'scikit-learn', 'sklearn', 'deep learning',
    'machine learning', 'neural networks', 'mlops',
    'model deployment', 'model serving',
    'rag', 'retrieval augmented generation',
    'langchain', 'llamaindex',
    'prompt engineering',
}

RELEVANT_SKILLS = {
    'statistical modeling', 'feature engineering',
    'data engineering', 'spark', 'airflow', 'kafka',
    'docker', 'kubernetes', 'aws', 'gcp', 'azure',
    'sql', 'pandas', 'numpy', 'scipy',
    'data analysis', 'data visualization',
    'apache beam', 'apache flink', 'databricks',
    'snowflake', 'bigquery', 'redshift',
    'git', 'linux', 'bash',
    'flask', 'fastapi', 'django',
    'object detection', 'image classification',
    'computer vision', 'cnn', 'gan', 'gans',
    'speech recognition', 'tts',
    'weights & biases', 'wandb', 'mlflow',
    'bentoml', 'seldon', 'triton',
}

WEAK_NOISE_SKILLS = {
    'react', 'angular', 'vue', 'javascript', 'typescript',
    'html', 'css', 'tailwind', 'bootstrap',
    'photoshop', 'illustrator', 'figma', 'canva',
    'seo', 'content writing', 'copywriting',
    'excel', 'powerpoint', 'word',
    'marketing', 'sales', 'accounting',
    'six sigma', 'lean', 'pmp',
    'sap', 'oracle erp', 'salesforce',
    'redux', 'webpack', 'node.js', 'express',
    'graphql', 'rest api', 'swagger',
    'project management', 'agile', 'scrum',
    'jira', 'confluence',
}

SKILL_CATEGORY_WEIGHTS = {
    'core_required': 3.0,
    'strong_signal': 2.0,
    'relevant': 1.0,
    'weak_noise': 0.05,
}


def categorize_skill(skill_name: str) -> str:
    """Categorize a skill by its relevance to the JD."""
    name_lower = skill_name.strip().lower()
    if name_lower in CORE_REQUIRED_SKILLS:
        return 'core_required'
    if name_lower in STRONG_SIGNAL_SKILLS:
        return 'strong_signal'
    if name_lower in RELEVANT_SKILLS:
        return 'relevant'
    # Fuzzy matching
    for skill in CORE_REQUIRED_SKILLS:
        if skill in name_lower or name_lower in skill:
            return 'core_required'
    for skill in STRONG_SIGNAL_SKILLS:
        if skill in name_lower or name_lower in skill:
            return 'strong_signal'
    for skill in RELEVANT_SKILLS:
        if skill in name_lower or name_lower in skill:
            return 'relevant'
    return 'weak_noise'


# =============================================================================
# EXPERIENCE BAND SCORING
# JD says 5-9 years is the sweet spot
# =============================================================================
def get_experience_score(years: float) -> float:
    """Score experience years based on JD's stated 5-9 year preference."""
    if 5.0 <= years <= 9.0:
        return 1.0
    elif 4.0 <= years < 5.0 or 9.0 < years <= 12.0:
        return 0.80
    elif 3.0 <= years < 4.0 or 12.0 < years <= 15.0:
        return 0.55
    elif 2.0 <= years < 3.0 or 15.0 < years <= 20.0:
        return 0.30
    else:
        return 0.10


# =============================================================================
# LOCATION SCORING
# JD: Pune/Noida preferred, India cities welcome, outside India case-by-case
# =============================================================================
PREFERRED_CITIES = {'pune', 'noida'}
GOOD_CITIES = {
    'hyderabad', 'mumbai', 'delhi', 'new delhi', 'delhi ncr',
    'gurgaon', 'gurugram', 'bangalore', 'bengaluru',
    'chennai', 'kolkata',
}


def get_location_score(location: str, country: str, willing_to_relocate: bool) -> float:
    """Score based on location fit with the JD's preferences."""
    loc_lower = location.strip().lower()
    country_lower = country.strip().lower()

    # Check preferred cities
    for city in PREFERRED_CITIES:
        if city in loc_lower:
            return 1.0

    # Check good Indian cities
    for city in GOOD_CITIES:
        if city in loc_lower:
            return 0.90

    # Other India
    if country_lower == 'india':
        return 0.80

    # Outside India but willing to relocate
    if willing_to_relocate:
        return 0.55

    # Outside India, not willing
    return 0.30


# =============================================================================
# EDUCATION SCORING
# =============================================================================
AI_ML_FIELDS = {
    'computer science', 'artificial intelligence', 'machine learning',
    'data science', 'information technology', 'computer engineering',
    'electrical engineering', 'electronics', 'ece',
    'computational linguistics', 'statistics', 'mathematics',
    'applied mathematics', 'operations research',
}

TIER_SCORES = {
    'tier_1': 1.0,
    'tier_2': 0.75,
    'tier_3': 0.45,
    'tier_4': 0.25,
    'unknown': 0.35,
}

DEGREE_SCORES = {
    'ph.d': 1.0, 'phd': 1.0,
    'm.tech': 0.90, 'mtech': 0.90, 'm.s.': 0.85, 'ms': 0.85,
    'm.e.': 0.85, 'me': 0.85, 'm.sc': 0.80, 'msc': 0.80,
    'mba': 0.50,
    'b.tech': 0.70, 'btech': 0.70, 'b.e.': 0.70, 'be': 0.70,
    'b.sc': 0.55, 'bsc': 0.55, 'b.s.': 0.55,
    'b.com': 0.20, 'bcom': 0.20, 'b.a.': 0.30, 'ba': 0.30,
}


def get_education_score(education: list) -> float:
    """Score education based on field relevance, institution tier, and degree level."""
    if not education:
        return 0.20

    best_score = 0.0
    for edu in education:
        field = edu.get('field_of_study', '').lower()
        tier = edu.get('tier', 'unknown')
        degree = edu.get('degree', '').lower().strip('.')

        field_relevant = any(f in field for f in AI_ML_FIELDS)
        field_mult = 1.0 if field_relevant else 0.40

        tier_score = TIER_SCORES.get(tier, 0.35)
        degree_score = DEGREE_SCORES.get(degree, 0.40)

        score = (0.35 * field_mult + 0.35 * tier_score + 0.30 * degree_score)
        best_score = max(best_score, score)

    return best_score


# =============================================================================
# PROFICIENCY TRUST LEVELS
# =============================================================================
PROFICIENCY_WEIGHTS = {
    'expert': 1.0,
    'advanced': 0.80,
    'intermediate': 0.50,
    'beginner': 0.20,
}
