"""
Honeypot Detector.

Detects deliberately planted trap candidates in the dataset.

The JD explicitly states: "The right answer to this JD is not find candidates
whose skills section contains the most AI keywords. That's a trap we've
explicitly built into the dataset."

Honeypot patterns detected:
1. Title-Description Mismatch: Non-tech title but career description mentions
   completely unrelated work
2. Keyword Stuffing: Many AI/ML skills listed but no AI/ML career history
3. Title-Skills Paradox: Marketing Manager with 8+ advanced AI skills
4. AI Tourist: Recent AI skill claims (<12 months) with no career backing
5. Consulting Lifer: Entire career at consulting firms without AI work
"""

import re
from typing import Dict, Any, List, Tuple
from src.config import (
    get_title_tier,
    categorize_skill,
    CONSULTING_COMPANIES,
    POSITIVE_CAREER_CONCEPTS,
    NEGATIVE_CAREER_CONCEPTS,
)


# Non-technical titles that should not have extensive AI skills
NON_TECH_TITLES = {
    'marketing manager', 'hr manager', 'accountant', 'sales executive',
    'content writer', 'graphic designer', 'operations manager',
    'project manager', 'customer support', 'civil engineer',
    'mechanical engineer', 'business analyst', 'financial analyst',
    'office manager', 'admin', 'receptionist',
    'supply chain manager', 'procurement manager',
}


def _count_ai_skills(skills: List[Dict]) -> int:
    """Count the number of AI/ML-related skills."""
    count = 0
    for skill in skills:
        category = categorize_skill(skill.get('name', ''))
        if category in ('core_required', 'strong_signal'):
            count += 1
    return count


def _has_ai_career_history(career_history: List[Dict], summary: str) -> bool:
    """Check if career descriptions mention actual AI/ML work."""
    all_text = summary.lower() + ' '
    all_text += ' '.join(
        role.get('description', '').lower() for role in career_history
    )

    # Check for positive AI/ML career concepts
    ai_concepts = ['ranking_retrieval', 'embeddings_vectors', 'nlp_text',
                   'ml_production', 'evaluation_metrics', 'ml_training']

    ai_term_matches = 0
    for concept_name in ai_concepts:
        concept = POSITIVE_CAREER_CONCEPTS.get(concept_name, {})
        for term in concept.get('terms', []):
            if term.lower() in all_text:
                ai_term_matches += 1

    return ai_term_matches >= 3  # At least 3 distinct AI terms in career history


def _has_non_tech_career_history(career_history: List[Dict]) -> bool:
    """Check if career descriptions are about non-technical work."""
    all_text = ' '.join(
        role.get('description', '').lower() for role in career_history
    )

    non_tech_concepts = ['accounting_finance', 'mechanical_engineering',
                         'civil_engineering', 'marketing_content',
                         'customer_support', 'hr_operations',
                         'sales', 'operations_logistics']

    non_tech_matches = 0
    for concept_name in non_tech_concepts:
        concept = NEGATIVE_CAREER_CONCEPTS.get(concept_name, {})
        for term in concept.get('terms', []):
            if term.lower() in all_text:
                non_tech_matches += 1

    return non_tech_matches >= 3


def _detect_title_description_mismatch(candidate: Dict[str, Any]) -> float:
    """Detect if title and descriptions are inconsistent.

    Returns mismatch severity (0 = no mismatch, 1 = severe mismatch).
    """
    career_history = candidate.get('career_history', [])

    mismatch_count = 0
    total_roles = len(career_history)

    for role in career_history:
        title = role.get('title', '').lower()
        description = role.get('description', '').lower()

        # Check if title domain matches description domain
        title_is_tech = get_title_tier(title) <= 2
        title_is_nontech = title in NON_TECH_TITLES or get_title_tier(title) == 4

        # Description domain detection
        tech_keywords = ['machine learning', 'data pipeline', 'software',
                        'algorithm', 'model', 'api', 'database', 'code',
                        'engineering', 'deployment', 'python', 'neural']
        nontech_keywords = ['accounting', 'cad', 'solidworks', 'marketing',
                           'seo', 'customer support', 'warehouse',
                           'fulfillment', 'brand', 'sales']

        desc_has_tech = any(kw in description for kw in tech_keywords)
        desc_has_nontech = any(kw in description for kw in nontech_keywords)

        # Mismatch: tech title but non-tech description, or vice versa
        if title_is_tech and desc_has_nontech and not desc_has_tech:
            mismatch_count += 1
        elif title_is_nontech and desc_has_tech and not desc_has_nontech:
            mismatch_count += 0.5  # This could be a transitioning candidate

    if total_roles == 0:
        return 0.0

    return min(1.0, mismatch_count / total_roles)


def detect_honeypot(candidate: Dict[str, Any],
                    career_scores: Dict[str, float],
                    skill_scores: Dict[str, Any]) -> Dict[str, Any]:
    """Detect if a candidate is a honeypot/trap.

    Args:
        candidate: Full candidate profile.
        career_scores: Output from career_analyzer.
        skill_scores: Output from skill_matcher.

    Returns:
        Dict with honeypot_multiplier (0-1, lower = more likely honeypot)
        and detection details.
    """
    profile = candidate.get('profile', {})
    skills = candidate.get('skills', [])
    career_history = candidate.get('career_history', [])
    summary = profile.get('summary', '')

    penalties = []
    details = []

    current_title = profile.get('current_title', '').lower()
    title_tier = get_title_tier(current_title)
    ai_skill_count = _count_ai_skills(skills)
    has_ai_career = _has_ai_career_history(career_history, summary)
    has_nontech_career = _has_non_tech_career_history(career_history)

    # =========================================================================
    # Pattern 1: Title-Skills Paradox
    # Non-technical title + many AI skills = HONEYPOT
    # =========================================================================
    if title_tier == 4 and ai_skill_count >= 5:
        severity = min(1.0, ai_skill_count / 8.0)
        penalty = 0.15 + (0.55 * severity)  # 0.15 to 0.70 penalty
        penalties.append(penalty)
        details.append(f'Title-Skills Paradox: {current_title} with {ai_skill_count} AI skills')

    # =========================================================================
    # Pattern 2: Keyword Stuffing — many AI skills but no AI career history
    # =========================================================================
    if ai_skill_count >= 4 and not has_ai_career:
        stuffing_ratio = skill_scores.get('keyword_stuffing_score', 0)
        penalty = 0.25 + (0.35 * min(1.0, ai_skill_count / 10.0))
        if stuffing_ratio > 0.5:
            penalty += 0.15
        penalties.append(penalty)
        details.append(f'Keyword stuffing: {ai_skill_count} AI skills, no AI career history')

    # =========================================================================
    # Pattern 3: Title-Description Mismatch
    # =========================================================================
    mismatch = _detect_title_description_mismatch(candidate)
    if mismatch > 0.3:
        penalty = mismatch * 0.30
        penalties.append(penalty)
        details.append(f'Title-Description mismatch: {mismatch:.2f}')

    # =========================================================================
    # Pattern 4: Non-tech career with AI skill inflation
    # =========================================================================
    if has_nontech_career and ai_skill_count >= 3 and not has_ai_career:
        penalty = 0.35
        penalties.append(penalty)
        details.append('Non-tech career with AI skill inflation')

    # =========================================================================
    # Pattern 5: Consulting lifer with no AI work
    # =========================================================================
    all_consulting = all(
        role.get('company', '').lower().strip() in CONSULTING_COMPANIES
        for role in career_history
    ) if career_history else False

    if all_consulting and not has_ai_career:
        penalty = 0.30
        penalties.append(penalty)
        details.append('Consulting lifer with no demonstrable AI work')

    # Compute final honeypot multiplier
    if penalties:
        # Use the maximum penalty (most severe honeypot signal)
        max_penalty = max(penalties)
        # Also add smaller contribution from other signals
        additional = sum(sorted(penalties)[:-1]) * 0.15 if len(penalties) > 1 else 0
        total_penalty = min(0.90, max_penalty + additional)
        multiplier = 1.0 - total_penalty
    else:
        multiplier = 1.0

    return {
        'honeypot_multiplier': max(0.05, min(1.0, multiplier)),
        'is_honeypot': multiplier < 0.60,
        'penalties': penalties,
        'details': details,
        'ai_skill_count': ai_skill_count,
        'has_ai_career': has_ai_career,
        'has_nontech_career': has_nontech_career,
        'title_tier': title_tier,
    }
