"""
Career Trajectory Analyzer.

Analyzes career descriptions using concept-based semantic matching to determine
how well a candidate's actual work experience aligns with the Senior AI Engineer
role requirements. This is the most important scoring dimension.

Key insight from JD: "The right answer involves reasoning about the gap between
what the JD says and what the JD means. A candidate who has all the AI keywords
listed as skills but whose title is 'Marketing Manager' is not a fit."
"""

import re
from typing import Dict, List, Tuple, Any
from src.config import (
    POSITIVE_CAREER_CONCEPTS,
    NEGATIVE_CAREER_CONCEPTS,
    CONSULTING_COMPANIES,
    get_title_tier,
    TITLE_TIER_SCORES,
)


def _normalize_text(text: str) -> str:
    """Lowercase and normalize whitespace."""
    return re.sub(r'\s+', ' ', text.lower().strip())


def _compute_concept_scores(text: str) -> Tuple[float, float, Dict[str, float]]:
    """Score a text block against positive and negative career concepts.

    Returns:
        Tuple of (positive_score, negative_score, concept_breakdown)
    """
    text_lower = _normalize_text(text)
    positive_score = 0.0
    negative_score = 0.0
    breakdown = {}

    # Check positive concepts
    for concept_name, concept_data in POSITIVE_CAREER_CONCEPTS.items():
        matches = 0
        for term in concept_data['terms']:
            if term.lower() in text_lower:
                matches += 1
        if matches > 0:
            # Diminishing returns: first match is most valuable
            concept_score = concept_data['weight'] * min(matches, 5) / 5.0
            positive_score += concept_score
            breakdown[concept_name] = concept_score

    # Check negative concepts
    for concept_name, concept_data in NEGATIVE_CAREER_CONCEPTS.items():
        matches = 0
        for term in concept_data['terms']:
            if term.lower() in text_lower:
                matches += 1
        if matches > 0:
            penalty = concept_data['penalty'] * min(matches, 3) / 3.0
            negative_score += penalty
            breakdown[f'NEG_{concept_name}'] = penalty

    return positive_score, negative_score, breakdown


def _assess_career_stability(career_history: List[Dict]) -> float:
    """Assess career stability vs. job-hopping.

    JD explicitly warns against: "switching companies every 1.5 years"
    """
    if not career_history:
        return 0.0

    durations = [role.get('duration_months', 0) for role in career_history]
    avg_duration = sum(durations) / len(durations) if durations else 0

    # Score based on average tenure
    if avg_duration >= 30:    # 2.5+ years average
        return 1.0
    elif avg_duration >= 24:  # 2+ years
        return 0.85
    elif avg_duration >= 18:  # 1.5 years
        return 0.60
    elif avg_duration >= 12:  # 1 year
        return 0.35
    else:
        return 0.15


def _assess_company_quality(career_history: List[Dict]) -> float:
    """Assess product company vs. consulting/services company experience.

    JD explicitly warns: "People who have only worked at consulting firms
    (TCS, Infosys, Wipro, Accenture, Cognizant, Capgemini, etc.) in their
    entire career."
    """
    if not career_history:
        return 0.5

    total_months = 0
    consulting_months = 0
    product_months = 0

    for role in career_history:
        months = role.get('duration_months', 0)
        company = role.get('company', '').lower().strip()
        total_months += months

        if company in CONSULTING_COMPANIES:
            consulting_months += months
        else:
            product_months += months

    if total_months == 0:
        return 0.5

    consulting_ratio = consulting_months / total_months

    if consulting_ratio >= 1.0:
        # Entire career at consulting — JD explicitly says no
        return 0.10
    elif consulting_ratio >= 0.8:
        return 0.25
    elif consulting_ratio >= 0.5:
        return 0.50
    elif consulting_ratio >= 0.3:
        return 0.75
    else:
        # Mostly product companies — ideal
        return 1.0


def _assess_title_progression(career_history: List[Dict]) -> float:
    """Assess whether career shows progression toward AI/ML roles."""
    if not career_history:
        return 0.0

    # Sort by start_date (most recent first)
    sorted_roles = sorted(
        career_history,
        key=lambda r: r.get('start_date', ''),
        reverse=True
    )

    # Check if recent roles are more relevant than older ones
    recent_tiers = []
    older_tiers = []
    for i, role in enumerate(sorted_roles):
        tier = get_title_tier(role.get('title', ''))
        if i < len(sorted_roles) // 2 + 1:
            recent_tiers.append(tier)
        else:
            older_tiers.append(tier)

    # Best recent tier matters most
    best_recent = min(recent_tiers) if recent_tiers else 4
    best_overall = min(recent_tiers + older_tiers)

    tier_score = TITLE_TIER_SCORES.get(best_recent, 0.05)

    # Bonus if showing upward trajectory toward AI
    if older_tiers and recent_tiers:
        avg_recent = sum(recent_tiers) / len(recent_tiers)
        avg_older = sum(older_tiers) / len(older_tiers)
        if avg_recent < avg_older:  # Lower tier number = more relevant
            tier_score = min(1.0, tier_score * 1.15)

    return tier_score


def analyze_career(candidate: Dict[str, Any]) -> Dict[str, float]:
    """Perform comprehensive career trajectory analysis.

    Args:
        candidate: Full candidate profile dict.

    Returns:
        Dict with sub-scores and final career_score (0-1).
    """
    career_history = candidate.get('career_history', [])
    profile = candidate.get('profile', {})

    # 1. Current title relevance
    current_title = profile.get('current_title', '')
    current_tier = get_title_tier(current_title)
    title_score = TITLE_TIER_SCORES.get(current_tier, 0.05)

    # 2. Career description semantic analysis
    all_descriptions = ' '.join(
        role.get('description', '') for role in career_history
    )
    # Also include the profile summary
    full_text = profile.get('summary', '') + ' ' + all_descriptions

    positive_score, negative_score, concept_breakdown = _compute_concept_scores(full_text)

    # Normalize positive score (max possible ~35, normalize to 0-1)
    max_positive = sum(c['weight'] for c in POSITIVE_CAREER_CONCEPTS.values())
    normalized_positive = min(1.0, positive_score / (max_positive * 0.35))

    # Apply negative penalty (clamp to reasonable range)
    description_score = max(0.0, normalized_positive + negative_score / 10.0)

    # 3. Title progression
    progression_score = _assess_title_progression(career_history)

    # 4. Career stability
    stability_score = _assess_career_stability(career_history)

    # 5. Company quality (product vs. consulting)
    company_score = _assess_company_quality(career_history)

    # Weighted combination
    career_score = (
        0.25 * title_score +
        0.35 * description_score +
        0.15 * progression_score +
        0.10 * stability_score +
        0.15 * company_score
    )

    return {
        'career_score': min(1.0, max(0.0, career_score)),
        'title_score': title_score,
        'title_tier': current_tier,
        'description_score': description_score,
        'progression_score': progression_score,
        'stability_score': stability_score,
        'company_score': company_score,
        'positive_concepts': positive_score,
        'negative_concepts': negative_score,
    }
