# 🧠 NeuralRank — Intelligent AI Candidate Ranking Engine

> **Redrob Hackathon: Intelligent Candidate Discovery & Ranking Challenge**
> 
> An AI system that ranks candidates the way a great recruiter would — not by matching keywords, but by actually understanding who fits the role.

## Overview

NeuralRank is a deterministic AI candidate ranking system designed for the Redrob Intelligent Candidate Discovery Challenge.

Instead of relying on keyword matching, it evaluates candidates using career trajectory, trusted skill validation, behavioral platform signals, experience, education, location fit, and honeypot detection to generate a recruiter-style shortlist.

The ranking engine runs completely offline without any external APIs or hosted LLMs and produces reproducible results from the provided candidate dataset.

## ✨ Key Features

- 🧠 **Semantic Career Understanding** – Evaluates actual work experience and career progression instead of relying only on keyword matching.
- 🎯 **Trust-Weighted Skill Validation** – Validates claimed skills using proficiency, endorsements, assessment scores, and duration to reduce keyword stuffing.
- 📈 **Behavioral Signal Ranking** – Incorporates recruiter response rate, profile activity, notice period, GitHub activity, and other hiring signals.
- 🛡️ **Honeypot Detection** – Detects misleading candidate profiles using multiple rule-based consistency checks.
- ⚡ **Efficient Processing** – Streams the dataset using a memory-efficient JSONL loader for large candidate collections.
- 💬 **Explainable Rankings** – Generates candidate-specific reasoning explaining why each candidate was ranked.
- 🌐 **Interactive Dashboard** – Includes an optional FastAPI dashboard for exploring the ranked candidates.

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                    5-LAYER SCORING PIPELINE                      │
├─────────────────────────────────────────────────────────────────┤
│                                                                  │
│  Layer 1: Fast Pre-Filter ──────────────────────────────────▶   │
│  Layer 2: Career Trajectory Analyzer (semantic matching)   30%  │
│  Layer 3: Trust-Weighted Skill Matcher (anti-stuffing)     18%  │
│  Layer 4: Behavioral Signal Scorer (22 platform signals)   22%  │
│  Layer 5: Honeypot Detector (5 trap patterns)              ×    │
│                                                                  │
│  + Experience Band (10%) + Location (5%) + Education (5%)       │
│  + Bonus Factors (10%: certs, GitHub, company quality)          │
│                                                                  │
│  Final Score = Weighted Sum × Honeypot Multiplier               │
└─────────────────────────────────────────────────────────────────┘

```
The ranking pipeline is designed to emulate the reasoning process of an experienced recruiter rather than a keyword search engine.

Each candidate passes through multiple independent evaluation layers. Career trajectory, trusted skill validation, behavioral platform signals, experience, education, and location are combined into a weighted composite score. Finally, a honeypot detection layer identifies misleading profiles and applies a penalty before generating the final ranking and reasoning.


## 🚀 Quick Start

### Prerequisites

- Python 3.9+
- Install the required packages:

```bash
pip install -r requirements.txt
```

> **Note:** The core ranking engine runs entirely on Python's standard library. FastAPI and Uvicorn are only required for the optional dashboard.

### Dataset

Download the official challenge dataset from the Redrob challenge bundle and place the dataset in the following location:

```text
[PUB] India_runs_data_and_ai_challenge/
└── India_runs_data_and_ai_challenge/
    └── candidates.jsonl
```

### Run the Ranking

```bash
python rank.py --candidates "[PUB] India_runs_data_and_ai_challenge/India_runs_data_and_ai_challenge/candidates.jsonl" --out submission.csv
```

### Validate Output
```bash
python validate_submission.py submission.csv
```

## 📁 Project Structure

```text
├── app.py                      # FastAPI dashboard
├── extract_top_100.py          # Creates dashboard dataset
├── rank.py                     # Main ranking engine
├── README.md
├── requirements.txt
├── submission_metadata.yaml
├── presentation.md
├── submission.csv
├── top_100.json
│
├── src/
│   ├── config.py
│   ├── candidate_loader.py
│   ├── career_analyzer.py
│   ├── skill_matcher.py
│   ├── behavioral_scorer.py
│   ├── honeypot_detector.py
│   ├── composite_ranker.py
│   └── reasoning_generator.py
│
├── static/
│   ├── index.html
│   ├── styles.css
│   └── script.js
```
## 🔄 Workflow

```text
Official Dataset (candidates.jsonl)
            │
            ▼
Memory Efficient Loader
            │
            ▼
Career Analyzer
            │
            ▼
Skill Matcher
            │
            ▼
Behavioral Signal Scorer
            │
            ▼
Honeypot Detector
            │
            ▼
Composite Ranking Engine
            │
            ▼
Reasoning Generator
            │
            ▼
submission.csv
            │
            ▼
extract_top_100.py
            │
            ▼
top_100.json
            │
            ▼
FastAPI Dashboard (Optional)
```

## 🔑 Key Design Decisions

### 1. Career Descriptions > Skill Keywords
The JD explicitly warns: *"The right answer is NOT finding candidates whose skills section contains the most AI keywords."* Our system prioritizes **semantic analysis of career descriptions** over keyword counting.

### 2. Trust-Weighted Skill Matching
Instead of counting skill matches, we validate skill claims:
- **High trust**: Advanced proficiency + 20+ endorsements + 24+ months duration + assessment score > 70
- **Keyword stuffing detected**: Expert proficiency + 0 endorsements + <6 months duration → **penalty applied**

### 3. Honeypot Detection (5 Patterns)
| Pattern | Detection Method |
|---------|-----------------|
| Title-Skills Paradox | Marketing Manager + 8 AI skills |
| Keyword Stuffing | Many AI skills + zero AI career history |
| Title-Description Mismatch | Tech title + non-tech description |
| Non-Tech Career Inflation | Accounting career + AI skill claims |
| Consulting Lifer | All-consulting career + no AI work |

### 4. Behavioral Signals as Availability Proxy
A perfect-on-paper candidate who hasn't logged in for 6 months is not hirable. We weigh:
- Recruiter response rate (22%)
- Platform recency (15%)
- Notice period (12%)
- Interview completion rate (10%)
- GitHub activity (8%)

### 5. Lightweight & Offline Execution
The ranking engine runs entirely offline using Python's standard library. FastAPI and Uvicorn are only used for the optional visualization dashboard.

## 📊 Scoring Breakdown

| Dimension | Weight | What It Measures |
|-----------|--------|------------------|
| Career Trajectory | 30% | Title relevance, description semantics, company quality, stability |
| Skills Match | 18% | Trust-weighted skill matching with anti-stuffing |
| Behavioral Signals | 22% | Response rate, recency, notice period, GitHub, etc. |
| Experience Band | 10% | 5-9 years preferred (JD specification) |
| Bonus Factors | 10% | Certifications, GitHub activity, product-company bonus |
| Location Fit | 5% | Pune/Noida preferred → India → International |
| Education Fit | 5% | CS/AI field + institution tier + degree level |
| **Honeypot** | **×** | **Multiplicative penalty (0.05 to 1.0)** |

## 🧪 Compute Constraints Met

| Constraint | Limit | Our System |
|-----------|-------|------------|
| Runtime | ≤ 6 minutes | ~351 seconds |
| Memory | ≤ 16 GB RAM | ~2 GB peak |
| Compute | CPU only | ✅ No GPU |
| Network | Offline | ✅ No API calls |
| Dependencies | Minimal | Standard library + FastAPI (dashboard only) |

## 📝 Reasoning Quality

Our reasoning generator produces candidate-specific, rank-appropriate text that:
- References **specific facts** (title, years, skills, companies)
- Connects to **JD requirements** (not generic praise)
- **Honestly acknowledges gaps** for lower-ranked candidates
- **Varies substantively** between candidates
- **Matches rank in tone** (top-10 enthusiastic, bottom measured)

## 🛡️ Anti-Gaming Measures

1. **Skill trust scoring** prevents gaming via keyword stuffing
2. **Career description analysis** catches title-description mismatches
3. **Consulting company detection** per explicit JD guidance
4. **Assessment score cross-reference** validates claimed proficiency
5. **Endorsement + duration validation** catches inflated claims

## 📄 Output

The ranking engine produces:

- submission.csv — Final ranked candidate list for submission.
- top_100.json — Enriched candidate profiles used by the dashboard.

