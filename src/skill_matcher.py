"""
Trust-Weighted Skill Matcher.

Matches candidate skills against JD requirements with trust scoring.
A key innovation: instead of just counting skill keyword matches,
we validate skill claims using endorsements, duration, and assessment data.

This catches the dataset's built-in trap: candidates with many AI keywords
listed as skills but whose actual work has nothing to do with AI.
"""

from typing import Dict, List, Any
from src.config import (
    categorize_skill,
    SKILL_CATEGORY_WEIGHTS,
    PROFICIENCY_WEIGHTS,
)


def _compute_skill_trust(skill: Dict[str, Any],
                         assessment_scores: Dict[str, float]) -> float:
    """Compute how much we trust a candidate's claimed skill.

    High trust: advanced proficiency + many endorsements + long duration + good assessment
    Low trust: advanced proficiency + 0 endorsements + short duration + no assessment
    → This catches keyword stuffing.

    Returns:
        Trust score between 0.0 and 1.0.
    """
    name = skill.get('name', '')
    proficiency = skill.get('proficiency', 'beginner')
    endorsements = skill.get('endorsements', 0)
    duration_months = skill.get('duration_months', 0)

    # Base trust from proficiency claim
    prof_weight = PROFICIENCY_WEIGHTS.get(proficiency, 0.20)

    # Endorsement trust signal
    if endorsements >= 20:
        endorsement_trust = 1.0
    elif endorsements >= 10:
        endorsement_trust = 0.80
    elif endorsements >= 5:
        endorsement_trust = 0.60
    elif endorsements >= 1:
        endorsement_trust = 0.40
    else:
        endorsement_trust = 0.15  # Zero endorsements = suspicious

    # Duration trust signal
    if duration_months >= 36:
        duration_trust = 1.0
    elif duration_months >= 24:
        duration_trust = 0.85
    elif duration_months >= 12:
        duration_trust = 0.65
    elif duration_months >= 6:
        duration_trust = 0.40
    else:
        duration_trust = 0.15  # Very short duration = suspicious

    # Assessment trust signal (strongest validation)
    assessment_score = assessment_scores.get(name, -1)
    if assessment_score >= 70:
        assessment_trust = 1.0
    elif assessment_score >= 50:
        assessment_trust = 0.75
    elif assessment_score >= 30:
        assessment_trust = 0.50
    elif assessment_score >= 0:
        assessment_trust = 0.30
    else:
        assessment_trust = 0.5  # No assessment taken — neutral

    # Keyword stuffing detection:
    # If proficiency is high but endorsements, duration, and assessment are all low
    if prof_weight >= 0.8 and endorsement_trust <= 0.15 and duration_trust <= 0.15:
        return 0.08  # Almost certainly keyword stuffed

    # Weighted trust combination
    trust = (
        0.15 * prof_weight +
        0.30 * endorsement_trust +
        0.30 * duration_trust +
        0.25 * assessment_trust
    )

    return min(1.0, max(0.0, trust))


def match_skills(candidate: Dict[str, Any]) -> Dict[str, Any]:
    """Match candidate skills against JD requirements with trust weighting.

    Args:
        candidate: Full candidate profile dict.

    Returns:
        Dict with skills_score (0-1) and detailed breakdown.
    """
    skills = candidate.get('skills', [])
    assessment_scores = candidate.get('redrob_signals', {}).get(
        'skill_assessment_scores', {}
    )

    if not skills:
        return {
            'skills_score': 0.0,
            'core_count': 0,
            'strong_count': 0,
            'relevant_count': 0,
            'total_trust': 0.0,
            'keyword_stuffing_score': 0.0,
            'trusted_core_skills': [],
            'all_categorized': {},
        }

    # Score each skill: category_weight * trust_score
    total_weighted_score = 0.0
    category_counts = {'core_required': 0, 'strong_signal': 0, 'relevant': 0, 'weak_noise': 0}
    trusted_core_skills = []
    total_trust = 0.0
    low_trust_high_claim = 0
    high_proficiency_count = 0
    categorized = {}

    for skill in skills:
        name = skill.get('name', '')
        category = categorize_skill(name)
        trust = _compute_skill_trust(skill, assessment_scores)
        category_weight = SKILL_CATEGORY_WEIGHTS.get(category, 0.05)

        weighted = category_weight * trust
        total_weighted_score += weighted
        category_counts[category] = category_counts.get(category, 0) + 1
        total_trust += trust
        categorized[name] = {'category': category, 'trust': trust, 'weighted': weighted}

        if category in ('core_required', 'strong_signal') and trust >= 0.4:
            trusted_core_skills.append(name)

        # Detect keyword stuffing pattern
        proficiency = skill.get('proficiency', 'beginner')
        if proficiency in ('advanced', 'expert'):
            high_proficiency_count += 1
            if trust < 0.25:
                low_trust_high_claim += 1

    # Normalize score
    # A great candidate might have 5-8 core/strong skills with high trust
    # Max realistic: 8 core skills * 3.0 weight * 1.0 trust = 24
    max_expected = 20.0
    normalized_score = min(1.0, total_weighted_score / max_expected)

    # Keyword stuffing ratio
    stuffing_score = 0.0
    if high_proficiency_count > 0:
        stuffing_score = low_trust_high_claim / high_proficiency_count

    return {
        'skills_score': normalized_score,
        'core_count': category_counts.get('core_required', 0),
        'strong_count': category_counts.get('strong_signal', 0),
        'relevant_count': category_counts.get('relevant', 0),
        'total_trust': total_trust / len(skills) if skills else 0,
        'keyword_stuffing_score': stuffing_score,
        'trusted_core_skills': trusted_core_skills,
        'all_categorized': categorized,
    }
